"""aiohttp application server for Chat Arcade (loopback-only)."""

from __future__ import annotations

import asyncio
from collections import deque
import json
import logging
import mimetypes
from pathlib import Path
import re
import time
from typing import Any
import uuid

from aiohttp import WSMsgType, web

from . import __version__
from .adapters.bilibili_official import BilibiliOfficialAdapter
from .adapters.blivedm_web import BlivedmWebAdapter
from .adapters.jlivertool import JLiverToolAdapter
from .adapters.simulator import SimulatorAdapter
from .core.bilibili_qr import BilibiliQRLoginManager
from .core.event_router import EventRouter
from .core.games_manager import GamesManager
from .core.models import ConnectionStatus, LiveEvent, LivePayload, LiveUser
from .core.storage import LocalStore, default_pet_state
from .core.themes import ThemePackManager
from .integrations.obs_ws import ObsWsController
from .integrations.vts_ws import VtsController
from .modules.celebration import CelebrationModule
from .modules.checkin import CheckInAnnouncerModule
from .modules.floral import FloralFrameModule
from .modules.gift_rules import GiftRulesEngine
from .modules.impression import ImpressionAnalyticsModule
from .modules.marshmallow import MarshmallowModule
from .modules.poll import PollModule
from .modules.queue import QueueModule
from .modules.quiz import QuizModule
from .modules.raffle import RaffleModule
from .modules.random_draw import RandomDrawModule
from .modules.scratch_card import ScratchCardModule
from .modules.session_report import SessionReportModule
from .modules.songs import SongRequestModule
from .modules.swipe_review import SwipeReviewModule
from .modules.widgets import WidgetsModule
from .modules.fleet_lounge import FleetLoungeModule

logger = logging.getLogger(__name__)

_ALLOWED_MEDIA_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".webm", ".mp3", ".wav", ".ogg", ".json", ".vrm"}
_MAX_MEDIA_BYTES = 45 * 1024 * 1024  # 45 MB
_SAFE_FILENAME_RE = re.compile(r"^[a-zA-Z0-9._-]+$")

_EMOTE_KEYWORD_MAP: tuple[tuple[tuple[str, ...], str], ...] = (
    (("可爱", "喜欢", "爱了", "老婆", "好甜"), "love"),
    (("鼓掌", "好听", "绝了", "神", "nb"), "clap"),
    (("贴贴", "抱抱", "摸摸", "rua"), "hug"),
    (("害羞", "呜呜", "脸红"), "shy"),
    (("天才", "懂了", "灵光", "妙啊"), "spark"),
    (("震惊", "卧槽", "哇", "离谱"), "shock"),
    (("点赞", "牛", "666", "强"), "like"),
    (("奶茶", "喝茶", "歇会"), "milktea"),
    (("启动", "冲", "开播"), "launch"),
)


class ArcadeRuntime:
    def __init__(self, root_dir: Path, data_dir: Path | None = None) -> None:
        self.root_dir = root_dir
        self.data_dir = data_dir or (root_dir / "data")
        self.games_dir = root_dir / "games"
        self.themes_dir = root_dir / "themes"
        self.web_dist_dir = root_dir / "web" / "dist"

        self.store = LocalStore(self.data_dir)
        self.themes = ThemePackManager(self.themes_dir)
        self.router = EventRouter(max_recent=160)
        self.games_manager = GamesManager(self.games_dir)
        self.qr_login = BilibiliQRLoginManager(self.store)

        self.raffle = RaffleModule(self.store)
        self.draw = RandomDrawModule(self.store)
        self.scratch = ScratchCardModule()
        self.review = SwipeReviewModule()
        self.poll = PollModule()
        self.queue = QueueModule()
        self.songs = SongRequestModule(self.store)
        self.impression = ImpressionAnalyticsModule()
        self.checkin = CheckInAnnouncerModule(self.store)
        self.gift_rules = GiftRulesEngine(self.store)
        self.quiz = QuizModule(self.store)
        self.marshmallow = MarshmallowModule(self.store)
        self.widgets = WidgetsModule(self.store)
        self.fleet = FleetLoungeModule(self.store.data_dir)
        self.celebration = CelebrationModule(self.store)
        self.floral = FloralFrameModule(self.store)
        self.session_report = SessionReportModule()
        self.obs = ObsWsController(self.store)
        self.vts = VtsController(self.store)
        self.panic_active: bool = False

        self.ws_clients: set[web.WebSocketResponse] = set()
        self.game_ws_clients: set[web.WebSocketResponse] = set()
        self._tick_task: asyncio.Task[None] | None = None
        self._impression_dirty: bool = False
        self._state_dirty: bool = False
        self._last_help_ms: int = 0
        self._hype_events: deque[tuple[float, float]] = deque(maxlen=400)
        self._last_emote_pop_ms: int = 0
        self._last_prop_ms: int = 0

        self.adapters = {
            "simulator": SimulatorAdapter(self._on_adapter_event, self._on_adapter_status),
            "jlivertool": JLiverToolAdapter(self._on_adapter_event, self._on_adapter_status),
            "blivedm_web": BlivedmWebAdapter(self._on_adapter_event, self._on_adapter_status, self.store),
            "bilibili_official": BilibiliOfficialAdapter(self._on_adapter_event, self._on_adapter_status, self.store),
        }
        self.active_adapter_name: str = str(self.store.get_settings().get("adapter") or "simulator")
        if self.active_adapter_name not in self.adapters:
            self.active_adapter_name = "simulator"

        self.router.subscribe(self._handle_routed_event)

    @property
    def active_adapter(self):
        return self.adapters[self.active_adapter_name]

    async def startup(self) -> None:
        if self.active_adapter_name == "simulator":
            await self.adapters["simulator"].connect(self.store.get_settings())
        self._tick_task = asyncio.create_task(self._tick_loop())

    async def shutdown(self) -> None:
        if self._tick_task and not self._tick_task.done():
            self._tick_task.cancel()
            try:
                await self._tick_task
            except asyncio.CancelledError:
                pass
        for adapter in self.adapters.values():
            try:
                await adapter.disconnect()
            except Exception:
                pass
        self.floral.flush_if_dirty()
        self.celebration.flush_if_dirty()
        for ws in list(self.ws_clients | self.game_ws_clients):
            try:
                await ws.close()
            except Exception:
                pass

    async def _tick_loop(self) -> None:
        ticks = 0
        while True:
            await asyncio.sleep(0.25)
            ticks += 1
            try:
                self.floral.flush_if_dirty()
                self.celebration.flush_if_dirty()
                changed = self._state_dirty
                if ticks % 2 == 0:
                    if self.raffle.tick():
                        changed = True
                    if self.poll.tick():
                        changed = True
                    if self.quiz.tick():
                        changed = True
                        await self._broadcast_json(self.game_ws_clients, {"type": "quiz_state", "data": self.quiz.get_state()})
                if ticks % 4 == 0:
                    if self.widgets.tick():
                        changed = True
                # Throttle impression word-cloud state broadcasts to ~1.5s under heavy chat
                if self._impression_dirty and ticks % 6 == 0:
                    self._impression_dirty = False
                    changed = True
                if changed:
                    self._state_dirty = False
                    await self.broadcast_state()
            except asyncio.CancelledError:
                raise
            except Exception:
                logger.exception("tick loop iteration failed")

    async def _on_adapter_event(self, event: LiveEvent) -> None:
        if event.room_id != "preview":
            self.router.reset_room(event.room_id)
        await self.router.publish(event)

    def _on_adapter_status(self, status: ConnectionStatus) -> None:
        try:
            loop = asyncio.get_running_loop()
            loop.create_task(self._broadcast_json(self.ws_clients, {"type": "status", "data": status.to_dict()}))
        except RuntimeError:
            pass

    def build_active_commands_help(self) -> str:
        """Summarizes currently active danmaku commands for on-screen viewer guidance."""
        tips: list[str] = []
        if self.raffle.state == "collecting":
            tips.append(f"抽奖：发「{self.raffle.config.get('keyword', '抽奖')}」")
        if self.poll.state == "active" and self.poll.options:
            tips.append(f"投票：发数字 1~{len(self.poll.options)}")
        if self.songs.get_config().get("enabled"):
            tips.append(f"点歌：发「{self.songs.get_config().get('keyword', '点歌')} 歌名」")
        if self.queue.enabled:
            tips.append(f"排队：发「{self.queue.keyword}」")
        if self.quiz.state == "active":
            tips.append("猜词：直接发答案抢前三")
        active_view = str(self.store.get_settings().get("active_view") or "auto")
        if active_view.startswith("game:"):
            gid = active_view[5:]
            g = self.games_manager.get_game(gid)
            if g and g.get("commands"):
                tips.append(f"{g['name']}：发「{' / '.join(g['commands'][:5])}」")
        if self.checkin.get_config().get("checkin_enabled"):
            tips.append(f"打卡：发「{self.checkin.get_config().get('checkin_keyword', '签到')}」")
        tips.append("贴印象：发「印象 词」")
        return "📌 弹幕互动指令｜" + " · ".join(tips[:4])

    def record_hype(self, weight: float) -> None:
        now = time.monotonic()
        self._hype_events.append((now, float(weight)))
        cutoff = now - 45.0
        while self._hype_events and self._hype_events[0][0] < cutoff:
            self._hype_events.popleft()

    def get_hype_state(self) -> dict[str, Any]:
        now = time.monotonic()
        cutoff = now - 45.0
        while self._hype_events and self._hype_events[0][0] < cutoff:
            self._hype_events.popleft()
        raw = sum(w for _, w in self._hype_events)
        score = min(100, int(round(raw)))
        level = "fever" if score >= 80 else "hot" if score >= 50 else "warm" if score >= 20 else "calm"
        return {"score": score, "fever": score >= 80, "level": level}

    def _match_emote_key(self, text: str) -> str | None:
        low = (text or "").strip().casefold()
        if not low:
            return None
        for kws, key in _EMOTE_KEYWORD_MAP:
            if any(kw in low for kw in kws):
                return key
        return None

    async def _handle_routed_event(self, event: LiveEvent) -> None:
        settings = self.store.get_settings()
        blocked_words = [str(w) for w in (settings.get("blocked_words") or []) if str(w).strip()]
        if event.type == "danmaku" and blocked_words:
            txt_cf = (event.payload.text or "").casefold()
            if any(bw.casefold() in txt_cf for bw in blocked_words):
                return

        hype_w = {"danmaku": 3.0, "like": 1.0, "gift": 12.0, "super_chat": 24.0, "guard": 40.0}.get(event.type, 0.0)
        if hype_w > 0:
            self.record_hype(hype_w)
            self._state_dirty = True

        raffle_dirty = self.raffle.handle_event(event)
        poll_dirty = self.poll.handle_event(event)
        queue_dirty = self.queue.handle_event(event)
        songs_dirty = self.songs.handle_event(event)
        quiz_dirty = self.quiz.handle_event(event)
        scratch_dirty = self.scratch.handle_event(event)
        review_dirty = self.review.handle_event(event)
        fleet_dirty, fleet_fx = self.fleet.handle_event(event)
        if fleet_fx and not self.panic_active:
            await self._broadcast_json(self.ws_clients, fleet_fx)
        marshmallow_dirty = self.marshmallow.handle_event(event, blocked_words=blocked_words)
        if self.impression.handle_event(event, blocked_words=blocked_words):
            self._impression_dirty = True
        notice = self.checkin.handle_event(event)
        triggers = self.gift_rules.evaluate(event)
        widgets_dirty = self.widgets.on_event(event)
        if event.type == "danmaku" and self.widgets.on_danmaku_asmr(event.user.display_name, event.payload.text or "", int(event.user.guard_level or 0)):
            widgets_dirty = True
        celeb_dirty, celeb_notice = self.celebration.on_event(event)
        floral_dirty, planted_cells, floral_done = self.floral.on_event(event)
        self.session_report.on_event(event)
        if planted_cells and not self.panic_active:
            f_msg = {
                "type": "floral_plant",
                "data": {
                    "cells": planted_cells,
                    "planted_count": self.floral.state["planted_count"],
                    "total_cells": self.floral.state["total_cells"],
                    "sealed": self.floral.state["sealed"],
                },
            }
            await self._broadcast_json(self.game_ws_clients, f_msg)
            await self._broadcast_json(self.ws_clients, f_msg)
        if floral_done:
            asyncio.create_task(self.vts.trigger_for_event("game_highlight"))
            if notice is None:
                notice = {"id": uuid.uuid4().hex[:10], "kind": "welcome", "user_name": event.user.display_name, "text": "🌸 全员永生花相框 100% 封框完成！", "at": event.occurred_at}
        if celeb_notice and celeb_notice.get("highlight"):
            asyncio.create_task(self.vts.trigger_for_event("game_highlight"))
            if notice is None:
                notice = {"id": uuid.uuid4().hex[:10], "kind": "welcome", "user_name": event.user.display_name, "text": celeb_notice["text"], "at": event.occurred_at}

        # Viewer danmaku help trigger ("帮助" / "规则" / "指令" / "怎么玩") with 12s cooldown
        if event.type == "danmaku" and notice is None:
            txt = (event.payload.text or "").strip().casefold()
            if txt in ("帮助", "规则", "指令", "玩法", "怎么玩", "help"):
                now_ms = event.occurred_at
                if now_ms - self._last_help_ms >= 12_000:
                    self._last_help_ms = now_ms
                    notice = {
                        "id": uuid.uuid4().hex[:10],
                        "kind": "welcome",
                        "user_name": event.user.display_name,
                        "text": self.build_active_commands_help(),
                        "at": now_ms,
                    }

        # Lightweight on-stream feedback when a viewer successfully joins an activity
        feedback: dict[str, str] | None = None
        if raffle_dirty:
            feedback = {"module": "raffle", "text": f"✓ {event.user.display_name} 已参与抽奖"}
        elif poll_dirty:
            feedback = {"module": "poll", "text": f"✓ {event.user.display_name} 投票成功"}
        elif songs_dirty and self.songs.last_notice:
            feedback = {"module": "songs", "text": self.songs.last_notice}
        elif queue_dirty:
            feedback = {"module": "queue", "text": f"✓ {event.user.display_name} 已加入排队"}
        elif marshmallow_dirty:
            feedback = {"module": "marshmallow", "text": f"✉️ 已收到 {event.user.display_name} 的棉花糖"}

        if not self.panic_active:
            msg = {"type": "event", "data": event.to_dict()}
            await self._broadcast_json(self.ws_clients, msg)
            await self._broadcast_json(self.game_ws_clients, msg)

            if feedback:
                await self._broadcast_json(self.ws_clients, {"type": "action_feedback", "data": feedback})

            if notice:
                await self._broadcast_json(self.ws_clients, {"type": "announcer_notice", "data": notice})

            for trig in triggers:
                await self._broadcast_json(self.ws_clients, {"type": "gift_trigger", "data": trig})
                await self._broadcast_json(self.game_ws_clients, {"type": "gift_trigger", "data": trig})
                ev_kind = trig.get("event_type")
                if ev_kind in ("gift", "super_chat", "guard"):
                    asyncio.create_task(self.vts.trigger_for_event(ev_kind))

            if event.type == "danmaku" and settings.get("overlay_emote_pops", True):
                txt_raw = event.payload.text or ""
                ekey = self._match_emote_key(txt_raw)
                pack = self.get_active_theme_pack()
                if not ekey:
                    kw_map = pack.get("emote_keywords") or {}
                    txt_l = txt_raw.strip().casefold()
                    for kw, target_key in kw_map.items():
                        if kw and str(kw).casefold() in txt_l:
                            ekey = str(target_key)
                            break
                now_ms = int(time.time() * 1000)
                if ekey and now_ms - self._last_emote_pop_ms >= 1200:
                    self._last_emote_pop_ms = now_ms
                    efname = (pack.get("emote_map") or {}).get(ekey)
                    eurl = f"{pack.get('emotes_base_url', '')}/{efname}" if efname and pack.get("emotes_base_url") else ""
                    await self._broadcast_json(
                        self.ws_clients,
                        {
                            "type": "emote_pop",
                            "data": {
                                "id": uuid.uuid4().hex[:10],
                                "key": ekey,
                                "user_name": event.user.display_name,
                                "text": (event.payload.text or "")[:32],
                                "emote_url": eurl,
                            },
                        },
                    )
            if event.type == "danmaku" and settings.get("overlay_mascot_enabled", True):
                txt_l = (event.payload.text or "").strip().casefold()
                prop_kind = None
                if any(k in txt_l for k in ("奶茶", "喝茶")):
                    prop_kind = "milktea"
                elif any(k in txt_l for k in ("零食", "薯片", "投喂")):
                    prop_kind = "snack"
                elif any(k in txt_l for k in ("猫薄荷", "摸摸", "贴贴")):
                    prop_kind = "heart"
                elif any(k in txt_l for k in ("打call", "应援", "好听")):
                    prop_kind = "call"
                now_p = int(time.time() * 1000)
                if prop_kind and now_p - self._last_prop_ms >= 1500:
                    self._last_prop_ms = now_p
                    await self._broadcast_json(
                        self.ws_clients,
                        {
                            "type": "mascot_prop",
                            "data": {
                                "id": uuid.uuid4().hex[:10],
                                "kind": prop_kind,
                                "user_name": event.user.display_name,
                                "text": f"{event.user.display_name} 投喂了 {prop_kind}！",
                            },
                        },
                    )

        if raffle_dirty or poll_dirty or queue_dirty or songs_dirty or quiz_dirty or scratch_dirty or review_dirty or marshmallow_dirty or widgets_dirty or celeb_dirty or floral_dirty or notice:
            self._state_dirty = True
        if quiz_dirty:
            await self._broadcast_json(self.game_ws_clients, {"type": "quiz_state", "data": self.quiz.get_state()})

    async def _broadcast_json(self, clients: set[web.WebSocketResponse], payload: dict[str, Any]) -> None:
        if not clients:
            return
        text = json.dumps(payload, ensure_ascii=False)
        dead: list[web.WebSocketResponse] = []
        for ws in list(clients):
            try:
                await ws.send_str(text)
            except Exception:
                dead.append(ws)
        for ws in dead:
            clients.discard(ws)

    def get_active_theme_pack(self) -> dict[str, Any]:
        req_id = str(self.store.get_settings().get("theme") or "auto")
        return self.themes.get_pack(req_id)

    def get_snapshot(self, include_history: bool = False) -> dict[str, Any]:
        settings = self.store.get_settings()
        pack = self.themes.get_pack(str(settings.get("theme") or "auto"))
        if settings.get("theme") in ("auto", ""):
            settings["theme"] = pack["id"]
        return {
            "version": __version__,
            "settings": settings,
            "theme_pack": pack,
            "theme_packs": self.themes.list_packs(),
            "panic_active": self.panic_active,
            "secret_flags": self.store.get_secret_flags(),
            "connection": self.active_adapter.status.to_dict(),
            "adapters": {name: ad.status.to_dict() for name, ad in self.adapters.items()},
            "stats": {
                "total_events": self.router.total_events,
                "dropped_duplicates": self.router.dropped_duplicates,
                "last_event_at": self.router.last_event_at,
                "ws_clients": len(self.ws_clients),
                "game_ws_clients": len(self.game_ws_clients),
            },
            "raffle": self.raffle.get_state(include_history=include_history),
            "draw": self.draw.get_state(),
            "scratch": self.scratch.get_state(),
            "review": self.review.get_state(),
            "poll": self.poll.get_state(),
            "queue": self.queue.get_state(),
            "songs": self.songs.get_state(),
            "impression": self.impression.get_state(),
            "checkin": self.checkin.get_state(),
            "quiz": self.quiz.get_state(),
            "marshmallow": self.marshmallow.get_state(),
            "widgets": self.widgets.get_state(),
            "fleet": self.fleet.get_state(),
            "celebration": self.celebration.get_state(),
            "floral": self.floral.get_summary(),
            "session_report": self.session_report.get_state(),
            "gift_rules": self.gift_rules.get_rules(),
            "recent_gift_triggers": self.gift_rules.get_recent(),
            "games": self.games_manager.list_games(),
            "recent_events": self.router.get_recent(50),
            "stickers": pack.get("stickers", []),
            "hype": self.get_hype_state(),
            "fishing_dex": self.store.get_fishing_dex(),
            "pet": self.store.get_pet_state(),
        }

    async def broadcast_state(self) -> None:
        await self._broadcast_json(self.ws_clients, {"type": "state", "data": self.get_snapshot()})

    async def switch_and_connect(self, adapter_name: str, config: dict[str, Any]) -> ConnectionStatus:
        if adapter_name not in self.adapters:
            raise ValueError(f"不支持的事件源：{adapter_name}")
        if adapter_name != self.active_adapter_name:
            await self.active_adapter.disconnect()
            self.active_adapter_name = adapter_name
        patch: dict[str, Any] = {"adapter": adapter_name}
        if "room_id" in config:
            patch["room_id"] = str(config["room_id"]).strip()
        if "jlivertool_ws_url" in config:
            patch["jlivertool_ws_url"] = str(config["jlivertool_ws_url"]).strip()
        settings = self.store.update_settings(patch)
        await self.active_adapter.connect(settings)
        await self.broadcast_state()
        return self.active_adapter.status

    def apply_scene_preset(self, preset: str) -> dict[str, Any]:
        if preset == "radio":
            self.checkin.update_config({"checkin_enabled": True})
            return self.store.update_settings({"scene_preset": "radio", "active_view": "game:pet", "active_game_id": "pet"})
        if preset == "duel":
            return self.store.update_settings({"scene_preset": "duel", "active_view": "game:teatrick", "active_game_id": "teatrick"})
        if preset == "christmas":
            self.celebration.set_stage_mode("tree")
            self.celebration.set_atmosphere("snow", "medium")
            return self.store.update_settings({"scene_preset": "christmas", "active_view": "celebration"})
        if preset == "birthday":
            self.celebration.set_stage_mode("cake")
            self.celebration.set_atmosphere("birthday_confetti", "medium")
            return self.store.update_settings({"scene_preset": "birthday", "active_view": "celebration"})
        if preset == "singing":
            self.songs.update_config({"enabled": True})
            return self.store.update_settings({"scene_preset": "singing", "active_view": "songs"})
        if preset == "arcade":
            gid = self.store.get_settings().get("active_game_id") or "claw"
            return self.store.update_settings({"scene_preset": "arcade", "active_view": f"game:{gid}"})
        if preset == "chat":
            return self.store.update_settings({"scene_preset": "chat", "active_view": "wordcloud"})
        if preset == "raffle":
            return self.store.update_settings({"scene_preset": "raffle", "active_view": "auto"})
        if preset == "fleet":
            self.fleet.update_config({"enabled": True})
            return self.store.update_settings({"scene_preset": "fleet", "active_view": "fleet"})
        if preset == "asmr":
            pack = self.get_active_theme_pack()
            defs = pack.get("asmr_defaults") if isinstance(pack.get("asmr_defaults"), dict) else {}
            cfg: dict[str, Any] = {"enabled": True}
            for k in ("mic_label", "current_trigger", "mood_note", "presets"):
                if k in defs:
                    cfg[k] = defs[k]
            self.widgets.update_asmr("configure", cfg)
            return self.store.update_settings({"scene_preset": "asmr", "active_view": "asmr", "asmr_quiet_mode": True})
        raise ValueError(f"未知场景预设：{preset}")


def _json_error(message: str, status: int = 400) -> web.Response:
    return web.json_response({"ok": False, "error": message}, status=status)


async def _read_json_obj(req: web.Request, *, allow_empty: bool = False) -> dict[str, Any]:
    if allow_empty and not req.can_read_body:
        return {}
    try:
        raw = await req.text()
        if allow_empty and not raw.strip():
            return {}
        data = json.loads(raw)
    except Exception as exc:
        raise web.HTTPBadRequest(
            text=json.dumps({"ok": False, "error": "请求体 JSON 格式错误"}, ensure_ascii=False),
            content_type="application/json",
        ) from exc
    if not isinstance(data, dict):
        raise web.HTTPBadRequest(
            text=json.dumps({"ok": False, "error": "请求体必须为 JSON 对象"}, ensure_ascii=False),
            content_type="application/json",
        )
    return data


_RUNTIME_KEY = web.AppKey("runtime", ArcadeRuntime)


def create_app(root_dir: Path, data_dir: Path | None = None) -> web.Application:
    from urllib.parse import urlparse

    @web.middleware
    async def loopback_origin_guard(req: web.Request, handler: Any) -> web.StreamResponse:
        if req.method in ("POST", "PUT", "DELETE", "PATCH") and req.path.startswith("/api/"):
            origin = req.headers.get("Origin")
            if origin is not None:
                parsed = urlparse(origin)
                if parsed.hostname not in ("127.0.0.1", "localhost", "::1"):
                    return web.json_response(
                        {"ok": False, "error": "安全拦截：拒绝非本机来源的跨站请求"},
                        status=403,
                    )
        return await handler(req)

    runtime = ArcadeRuntime(root_dir, data_dir=data_dir)
    app = web.Application(client_max_size=50 * 1024 * 1024, middlewares=[loopback_origin_guard])
    app[_RUNTIME_KEY] = runtime

    async def on_startup(_: web.Application) -> None:
        await runtime.startup()

    async def on_cleanup(_: web.Application) -> None:
        await runtime.shutdown()

    app.on_startup.append(on_startup)
    app.on_cleanup.append(on_cleanup)

    # ---- Health & State ----
    async def api_health(_: web.Request) -> web.Response:
        from server.desktop import is_desktop_active
        return web.json_response(
            {
                "ok": True,
                "name": "Chat Arcade",
                "version": __version__,
                "connection": runtime.active_adapter.status.state,
                "desktop_mode": is_desktop_active(),
            }
        )

    async def api_desktop_activate(_: web.Request) -> web.Response:
        from server.desktop import activate_window
        return web.json_response({"ok": True, "activated": activate_window()})

    async def api_desktop_quit(_: web.Request) -> web.Response:
        from server.desktop import quit_app
        asyncio.get_running_loop().call_later(0.15, quit_app)
        return web.json_response({"ok": True})

    async def api_state(req: web.Request) -> web.Response:
        include_hist = req.query.get("history") == "1"
        return web.json_response({"ok": True, "data": runtime.get_snapshot(include_history=include_hist)})

    async def api_settings_get(_: web.Request) -> web.Response:
        return web.json_response({"ok": True, "data": runtime.store.get_settings()})

    async def api_settings_put(req: web.Request) -> web.Response:
        body = await _read_json_obj(req)
        clean = dict(body)
        if "overlay_scale" in clean:
            clean["overlay_scale"] = max(0.5, min(float(clean["overlay_scale"]), 2.0))
        if "overlay_card_width" in clean:
            clean["overlay_card_width"] = max(480, min(int(clean["overlay_card_width"]), 1600))
        if "overlay_list_limit" in clean:
            clean["overlay_list_limit"] = max(3, min(int(clean["overlay_list_limit"]), 20))
        if "overlay_position" in clean:
            valid_pos = {
                "top-left", "top-center", "top-right",
                "center-left", "center", "center-right",
                "bottom-left", "bottom-center", "bottom-right",
            }
            if str(clean["overlay_position"]) not in valid_pos:
                clean["overlay_position"] = "center"
        if "overlay_game_fill" in clean:
            if str(clean["overlay_game_fill"]) not in {"standard", "wide", "full"}:
                clean["overlay_game_fill"] = "standard"
        if "render_tier" in clean:
            if str(clean["render_tier"]) not in {"eco", "balanced", "cinema"}:
                clean["render_tier"] = "balanced"
        if "mascot_camera" in clean:
            if str(clean["mascot_camera"]) not in {"full", "bust", "peek"}:
                clean["mascot_camera"] = "full"
        if "mascot_vrm_id" in clean:
            clean["mascot_vrm_id"] = str(clean["mascot_vrm_id"] or "")[:40]
        if "theme_realm" in clean:
            clean["theme_realm"] = str(clean["theme_realm"] or "")[:40]
        if "close_to_tray" in clean:
            clean["close_to_tray"] = bool(clean["close_to_tray"])
        if "chat_font_size" in clean:
            clean["chat_font_size"] = max(12, min(int(clean["chat_font_size"]), 28))
        if "sound_volume" in clean:
            clean["sound_volume"] = max(0.0, min(float(clean["sound_volume"]), 1.0))
        if "chat_fade_sec" in clean:
            clean["chat_fade_sec"] = max(0, min(int(clean["chat_fade_sec"]), 120))
        prev_theme = runtime.store.get_settings().get("theme")
        updated = runtime.store.update_settings(clean)
        await runtime.broadcast_state()
        if (
            any(k in clean for k in ("theme", "overlay_style", "asmr_quiet_mode", "sound_enabled", "sound_volume"))
            or updated.get("theme") != prev_theme
        ):
            pack = runtime.themes.get_pack(str(updated.get("theme") or "auto"))
            await runtime._broadcast_json(
                runtime.game_ws_clients,
                {
                    "type": "theme",
                    "theme": pack["id"],
                    "theme_pack": pack,
                    "overlay_style": updated.get("overlay_style", "celestial_dark"),
                    "quiet_mode": bool(updated.get("asmr_quiet_mode", False)),
                    "sound_enabled": bool(updated.get("sound_enabled", True)),
                    "sound_volume": float(updated.get("sound_volume", 0.6)),
                    "panic_active": runtime.panic_active,
                    "stickers": pack.get("stickers", []),
                },
            )
        return web.json_response({"ok": True, "data": updated})

    async def api_preset_apply(req: web.Request) -> web.Response:
        body = await _read_json_obj(req)
        preset = str(body.get("preset") or "")
        try:
            updated = runtime.apply_scene_preset(preset)
        except ValueError as exc:
            return _json_error(str(exc))
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": updated})

    # ---- Connection ----
    async def api_connect(req: web.Request) -> web.Response:
        body = await _read_json_obj(req)
        adapter_name = str(body.get("adapter") or runtime.active_adapter_name)
        try:
            st = await runtime.switch_and_connect(adapter_name, body)
        except ValueError as exc:
            return _json_error(str(exc))
        return web.json_response({"ok": True, "data": st.to_dict()})

    async def api_disconnect(_: web.Request) -> web.Response:
        await runtime.active_adapter.disconnect()
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": runtime.active_adapter.status.to_dict()})

    # ---- Optional QR Login & Official Creds ----
    async def api_qr_generate(_: web.Request) -> web.Response:
        try:
            data = await runtime.qr_login.generate()
            return web.json_response({"ok": True, "data": data})
        except Exception as exc:
            return _json_error(str(exc), status=502)

    async def api_qr_poll(_: web.Request) -> web.Response:
        data = await runtime.qr_login.poll()
        if data.get("status") == "confirmed":
            await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": data})

    async def api_auth_logout(_: web.Request) -> web.Response:
        runtime.store.clear_bilibili_cookie()
        await runtime.broadcast_state()
        return web.json_response({"ok": True})

    async def api_official_save(req: web.Request) -> web.Response:
        body = await req.json()
        patch: dict[str, str] = {}
        for k in ("official_access_key", "official_access_secret", "official_app_id", "official_auth_code"):
            if k in body and str(body[k]).strip():
                patch[k] = str(body[k]).strip()
        if patch:
            runtime.store.update_secrets(patch)
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": runtime.store.get_secret_flags()})

    async def api_official_clear(_: web.Request) -> web.Response:
        runtime.store.clear_official_credentials()
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": runtime.store.get_secret_flags()})

    # ---- Simulator ----
    async def api_sim_emit(req: web.Request) -> web.Response:
        body = await req.json()
        kind = str(body.get("kind") or "danmaku")
        sim: SimulatorAdapter = runtime.adapters["simulator"]  # type: ignore[assignment]
        ev = await sim.emit_custom(kind, body.get("data") or body)
        return web.json_response({"ok": True, "data": ev.to_dict()})

    async def api_sim_scenario(req: web.Request) -> web.Response:
        body = await req.json()
        scenario = str(body.get("scenario") or "danmaku")
        count = int(body.get("count") or 12)
        sim: SimulatorAdapter = runtime.adapters["simulator"]  # type: ignore[assignment]
        await sim.run_scenario(scenario, count)
        return web.json_response({"ok": True})

    async def api_sim_playtest(req: web.Request) -> web.Response:
        body = await _read_json_obj(req)
        persona = str(body.get("persona") or "tactical_party")
        target = str(body.get("target") or runtime.store.get_settings().get("active_game_id") or "teatrick")
        sim: SimulatorAdapter = runtime.adapters["simulator"]  # type: ignore[assignment]
        count_map = {"cold_start": 6, "tactical_party": 18, "peak_crowd": 40}
        count = count_map.get(persona, 18)
        await sim.run_scenario(target, count)
        hints = {
            "cold_start": "冷启动小房（6人）节奏舒缓，适合验证基础参与门槛。",
            "tactical_party": "熟手策略团（18人）已触发协同指令与机制博弈。",
            "peak_crowd": "百人高能峰值（40条并发）已压测 60fps 与防刷屏稳定性。",
        }
        return web.json_response({
            "ok": True,
            "data": {"emitted": count, "persona": persona, "target": target, "pacing_hint": hints.get(persona, "")},
        })

    # ---- Raffle ----
    async def api_raffle_start(req: web.Request) -> web.Response:
        body = await req.json() if req.can_read_body else {}
        runtime.store.update_settings({"active_view": "auto"})
        st = runtime.raffle.start(body)
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_raffle_stop(_: web.Request) -> web.Response:
        st = runtime.raffle.stop_collecting()
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_raffle_draw(req: web.Request) -> web.Response:
        body = await req.json() if req.can_read_body else {}
        try:
            st = runtime.raffle.draw(reroll_reason=body.get("reason"))
        except ValueError as exc:
            return _json_error(str(exc))
        await runtime.broadcast_state()
        asyncio.create_task(runtime.vts.trigger_for_event("raffle_win"))
        return web.json_response({"ok": True, "data": st})

    async def api_raffle_cancel(_: web.Request) -> web.Response:
        st = runtime.raffle.cancel()
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_raffle_reset(_: web.Request) -> web.Response:
        st = runtime.raffle.reset()
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_raffle_clear_past(_: web.Request) -> web.Response:
        runtime.raffle.clear_past_winners()
        await runtime.broadcast_state()
        return web.json_response({"ok": True})

    async def api_raffle_export(_: web.Request) -> web.Response:
        csv_text = runtime.raffle.export_history_csv()
        return web.Response(
            text=csv_text,
            content_type="text/csv",
            charset="utf-8",
            headers={"Content-Disposition": 'attachment; filename="chat_arcade_raffle_history.csv"'},
        )

    async def api_raffle_history(_: web.Request) -> web.Response:
        return web.json_response({"ok": True, "data": runtime.store.get_raffle_history()})

    async def api_raffle_history_clear(_: web.Request) -> web.Response:
        runtime.store.clear_raffle_history()
        await runtime.broadcast_state()
        return web.json_response({"ok": True})

    # ---- Random Draw ----
    async def api_draw_pick(req: web.Request) -> web.Response:
        body = await req.json()
        try:
            st = runtime.draw.pick(
                title=str(body.get("title") or "随机抽签"),
                items=body.get("items") or [],
                count=int(body.get("count") or 1),
                allow_duplicate=bool(body.get("allow_duplicate", False)),
            )
        except ValueError as exc:
            return _json_error(str(exc))
        runtime.store.update_settings({"active_view": "draw"})
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_draw_group(req: web.Request) -> web.Response:
        body = await req.json()
        try:
            st = runtime.draw.split_groups(
                title=str(body.get("title") or "随机分组"),
                items=body.get("items") or [],
                group_count=int(body.get("group_count") or 2),
            )
        except ValueError as exc:
            return _json_error(str(exc))
        runtime.store.update_settings({"active_view": "draw"})
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_draw_clear(_: web.Request) -> web.Response:
        st = runtime.draw.clear()
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_draw_preset_save(req: web.Request) -> web.Response:
        body = await req.json()
        try:
            presets = runtime.draw.save_preset(
                name=str(body.get("name") or ""),
                items=body.get("items") or [],
                preset_id=body.get("id"),
            )
        except ValueError as exc:
            return _json_error(str(exc))
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": presets})

    async def api_draw_preset_delete(req: web.Request) -> web.Response:
        pid = req.match_info["preset_id"]
        presets = runtime.draw.delete_preset(pid)
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": presets})

    # ---- Poll ----
    async def api_poll_start(req: web.Request) -> web.Response:
        body = await req.json()
        try:
            st = runtime.poll.start(
                question=str(body.get("question") or "弹幕投票"),
                options=body.get("options") or [],
                duration_sec=int(body.get("duration_sec") or 60),
                allow_change_vote=bool(body.get("allow_change_vote", True)),
            )
        except ValueError as exc:
            return _json_error(str(exc))
        runtime.store.update_settings({"active_view": "auto"})
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_poll_stop(_: web.Request) -> web.Response:
        st = runtime.poll.stop()
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_poll_reset(_: web.Request) -> web.Response:
        st = runtime.poll.reset()
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    # ---- Queue ----
    async def api_queue_config(req: web.Request) -> web.Response:
        body = await req.json()
        st = runtime.queue.configure(
            enabled=body.get("enabled"),
            keyword=body.get("keyword"),
            max_size=body.get("max_size"),
        )
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_queue_add(req: web.Request) -> web.Response:
        body = await req.json()
        try:
            st = runtime.queue.add_manual(str(body.get("display_name") or ""), str(body.get("note") or ""))
        except ValueError as exc:
            return _json_error(str(exc))
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_queue_next(_: web.Request) -> web.Response:
        st = runtime.queue.pop_next()
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_queue_promote(req: web.Request) -> web.Response:
        idx = int((await req.json()).get("index", -1))
        st = runtime.queue.move_to_front(idx)
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_queue_remove(req: web.Request) -> web.Response:
        idx = int((await req.json()).get("index", -1))
        st = runtime.queue.remove_at(idx)
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_queue_clear(_: web.Request) -> web.Response:
        st = runtime.queue.clear()
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    # ---- Song Request (歌回点歌姬) ----
    async def api_songs_config(req: web.Request) -> web.Response:
        body = await req.json()
        st = runtime.songs.update_config(body)
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_songs_repertoire_get(_: web.Request) -> web.Response:
        return web.json_response({"ok": True, "data": runtime.songs.get_repertoire()})

    async def api_songs_repertoire_put(req: web.Request) -> web.Response:
        body = await req.json()
        if not isinstance(body, list):
            return _json_error("歌单格式错误")
        items = runtime.songs.save_repertoire(body)
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": items})

    async def api_songs_add(req: web.Request) -> web.Response:
        body = await req.json()
        try:
            st = runtime.songs.add_manual(
                str(body.get("title") or ""),
                str(body.get("requester") or "主播自选"),
                str(body.get("artist") or ""),
            )
        except ValueError as exc:
            return _json_error(str(exc))
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_songs_next(_: web.Request) -> web.Response:
        st = runtime.songs.play_next()
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_songs_promote(req: web.Request) -> web.Response:
        sid = str((await req.json()).get("id") or "")
        st = runtime.songs.promote(sid)
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_songs_remove(req: web.Request) -> web.Response:
        sid = str((await req.json()).get("id") or "")
        st = runtime.songs.remove(sid)
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_songs_clear(_: web.Request) -> web.Response:
        st = runtime.songs.clear_queue()
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    # ---- Impression Word Cloud & Session Analytics ----
    async def api_impression_reset(_: web.Request) -> web.Response:
        st = runtime.impression.reset_session()
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_impression_tag(req: web.Request) -> web.Response:
        body = await req.json()
        st = runtime.impression.add_manual_tag(str(body.get("tag") or ""), int(body.get("weight") or 5))
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_impression_remove_tag(req: web.Request) -> web.Response:
        body = await req.json()
        st = runtime.impression.remove_tag(str(body.get("tag") or ""))
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    # ---- Check-in & Announcer ----
    async def api_checkin_config(req: web.Request) -> web.Response:
        body = await req.json()
        st = runtime.checkin.update_config(body)
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_checkin_clear(_: web.Request) -> web.Response:
        st = runtime.checkin.clear_records()
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    # ---- Gift Rules & Media ----
    async def api_gifts_get(_: web.Request) -> web.Response:
        return web.json_response({"ok": True, "data": runtime.gift_rules.get_rules()})

    async def api_gifts_put(req: web.Request) -> web.Response:
        body = await req.json()
        if not isinstance(body, list):
            return _json_error("规则列表格式错误")
        rules = runtime.gift_rules.save_rules(body)
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": rules})

    async def api_gifts_presets_bilibili(_: web.Request) -> web.Response:
        from server.core.storage import default_gift_rules
        rules = runtime.gift_rules.save_rules(default_gift_rules())
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": rules})

    async def api_gifts_preview(req: web.Request) -> web.Response:
        rid = req.match_info["rule_id"]
        target_rule = next((r for r in runtime.gift_rules.get_rules() if r["id"] == rid), None)
        if not target_rule:
            return _json_error("未找到该规则", status=404)
        body = {}
        try:
            body = await _read_json_obj(req)
        except Exception:
            body = {}
        mtype = target_rule.get("match_type")
        if mtype == "guard":
            lvl = int(target_rule.get("guard_level") or 3)
            ev_type = "guard"
            price = float(body.get("override_price") or {1: 19998.0, 2: 1998.0, 3: 168.0}.get(lvl, 168.0))
            cnt = 1
        elif mtype == "super_chat":
            lvl = None
            ev_type = "super_chat"
            price = float(body.get("override_price") or max(520.0, float(target_rule.get("min_price_cny") or 0.0)))
            cnt = 1
        else:
            lvl = None
            ev_type = "gift"
            is_combo = target_rule.get("display_mode") == "corner_combo" or target_rule.get("effect") == "combo_toast"
            cnt = int(body.get("override_count") or (12 if is_combo else 1))
            price = float(body.get("override_price") or max(99.0, float(target_rule.get("min_price_cny") or 1.0)))

        sample_ev = LiveEvent(
            type=ev_type,
            room_id="preview",
            user=LiveUser(
                platform_user_id="0",
                display_name="星芒测试君",
                avatar_url=body.get("avatar_url") or None,
                medal_name="星芒勋章",
                medal_level=24,
            ),
            payload=LivePayload(
                gift_name=target_rule.get("gift_name") or "小心心",
                gift_count=cnt,
                paid=True,
                price_cny=price,
                super_chat_text=str(body.get("super_chat_text") or "今晚的直播间特效也太华丽了吧！愿星河长明，岁岁常相见！"),
                guard_level=lvl,
            ),
            source="simulator",
        )
        prev_rules = runtime.gift_rules._rules
        runtime.gift_rules._rules = [target_rule]
        try:
            triggers = runtime.gift_rules.evaluate(sample_ev, force_preview=True)
        finally:
            runtime.gift_rules._rules = prev_rules
        for trig in triggers:
            await runtime._broadcast_json(runtime.ws_clients, {"type": "gift_trigger", "data": trig})
            await runtime._broadcast_json(runtime.game_ws_clients, {"type": "gift_trigger", "data": trig})
        return web.json_response({"ok": True, "data": triggers})

    async def api_media_upload(req: web.Request) -> web.Response:
        reader = await req.multipart()
        field = await reader.next()
        if field is None or field.name != "file":
            return _json_error("请上传 file 字段")
        raw_name = field.filename or "asset"
        ext = Path(raw_name).suffix.lower()
        if ext not in _ALLOWED_MEDIA_EXTS:
            return _json_error(f"不支持的文件格式：{ext}")
        data = await field.read(decode=False)
        if len(data) > _MAX_MEDIA_BYTES:
            return _json_error("素材文件超过 15 MB 限制")
        safe_name = f"{uuid.uuid4().hex[:12]}{ext}"
        dest = runtime.store.media_dir / safe_name
        dest.write_bytes(data)
        return web.json_response({"ok": True, "data": {"filename": safe_name, "url": f"/media/{safe_name}"}})

    async def serve_media(req: web.Request) -> web.Response:
        fname = req.match_info["filename"]
        if not _SAFE_FILENAME_RE.match(fname):
            return _json_error("非法文件名", status=400)
        p = (runtime.store.media_dir / fname).resolve()
        try:
            p.relative_to(runtime.store.media_dir.resolve())
        except ValueError:
            return _json_error("越界访问", status=403)
        if not p.is_file():
            return web.Response(status=404)
        return web.FileResponse(p)

    # ---- Quiz ----
    async def api_quiz_bank_get(_: web.Request) -> web.Response:
        return web.json_response({"ok": True, "data": runtime.quiz.get_bank()})

    async def api_quiz_bank_put(req: web.Request) -> web.Response:
        body = await req.json()
        if not isinstance(body, list):
            return _json_error("题库格式错误")
        items = runtime.quiz.save_bank(body)
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": items})

    async def api_quiz_action(req: web.Request) -> web.Response:
        action = req.match_info["action"]
        body = await req.json() if req.can_read_body else {}
        try:
            if action == "start":
                st = runtime.quiz.start(int(body.get("index") or 0))
                runtime.store.update_settings({"active_view": "game:quiz", "active_game_id": "quiz"})
            elif action == "hint":
                st = runtime.quiz.hint()
            elif action == "reveal":
                st = runtime.quiz.reveal()
            elif action == "next":
                st = runtime.quiz.next_question()
            elif action == "stop":
                st = runtime.quiz.stop()
            elif action == "clear-scores":
                st = runtime.quiz.clear_scores()
            else:
                return _json_error("未知操作", status=404)
        except ValueError as exc:
            return _json_error(str(exc))
        await runtime.broadcast_state()
        await runtime._broadcast_json(runtime.game_ws_clients, {"type": "quiz_state", "data": st})
        return web.json_response({"ok": True, "data": st})

    # ---- Fishing Dex & Cyber Pet State ----
    async def api_fishing_dex_get(_: web.Request) -> web.Response:
        return web.json_response({"ok": True, "data": runtime.store.get_fishing_dex()})

    async def api_fishing_dex_put(req: web.Request) -> web.Response:
        body = await req.json()
        if isinstance(body, dict):
            runtime.store.save_fishing_dex(body)
        return web.json_response({"ok": True})

    async def api_pet_get(_: web.Request) -> web.Response:
        return web.json_response({"ok": True, "data": runtime.store.get_pet_state()})

    async def api_pet_put(req: web.Request) -> web.Response:
        body = await req.json()
        if not isinstance(body, dict):
            return _json_error("宠物状态格式错误")
        saved = runtime.store.save_pet_state(body)
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": saved})

    async def api_pet_reset(_: web.Request) -> web.Response:
        saved = runtime.store.save_pet_state(default_pet_state())
        await runtime._broadcast_json(runtime.game_ws_clients, {"type": "pet_state", "data": saved})
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": saved})

    # ---- Marshmallow (观众棉花糖提问箱) ----
    async def api_marshmallow_config(req: web.Request) -> web.Response:
        body = await _read_json_obj(req)
        st = runtime.marshmallow.update_config(body)
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_marshmallow_pin(req: web.Request) -> web.Response:
        body = await _read_json_obj(req)
        try:
            st = runtime.marshmallow.pin(str(body.get("id") or ""))
        except ValueError as exc:
            return _json_error(str(exc), status=404)
        runtime.store.update_settings({"active_view": "marshmallow"})
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_marshmallow_dismiss(_: web.Request) -> web.Response:
        st = runtime.marshmallow.dismiss_active()
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_marshmallow_add(req: web.Request) -> web.Response:
        body = await _read_json_obj(req)
        try:
            st = runtime.marshmallow.add_manual(str(body.get("user_name") or ""), str(body.get("text") or ""))
        except ValueError as exc:
            return _json_error(str(exc))
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_marshmallow_edit(req: web.Request) -> web.Response:
        body = await _read_json_obj(req)
        try:
            st = runtime.marshmallow.edit_item(
                str(body.get("id") or ""),
                str(body.get("text") or ""),
                str(body.get("user_name") or ""),
            )
        except ValueError as exc:
            return _json_error(str(exc))
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_marshmallow_display(req: web.Request) -> web.Response:
        body = await _read_json_obj(req)
        st = runtime.marshmallow.update_display(body)
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_marshmallow_remove(req: web.Request) -> web.Response:
        body = await _read_json_obj(req)
        st = runtime.marshmallow.remove(str(body.get("id") or ""))
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_marshmallow_clear(_: web.Request) -> web.Response:
        st = runtime.marshmallow.clear()
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_marshmallow_stamp(req: web.Request) -> web.Response:
        body = await _read_json_obj(req)
        st = runtime.marshmallow.set_stamp(
            stamp_id=str(body.get("id") or "good"),
            label=str(body.get("label") or "好问题"),
            style=str(body.get("style") or "pink"),
            emote_url=str(body.get("emote_url") or ""),
        )
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_marshmallow_stamp_clear(_: web.Request) -> web.Response:
        st = runtime.marshmallow.clear_stamp()
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_preflight(_: web.Request) -> web.Response:
        pack = runtime.get_active_theme_pack()
        settings = runtime.store.get_settings()
        return web.json_response(
            {
                "ok": True,
                "data": {
                    "version": __version__,
                    "server_ok": True,
                    "ws_clients": len(runtime.ws_clients),
                    "adapter": runtime.active_adapter_name,
                    "connection_state": runtime.active_adapter.status.state,
                    "room_id": runtime.active_adapter.status.room_id,
                    "theme_pack_id": pack.get("id"),
                    "has_vrm": bool(pack.get("vrm_url") or settings.get("custom_vrm_file")),
                    "render_tier": settings.get("render_tier", "balanced"),
                    "games_count": len(runtime.games_manager.list_games()),
                    "gift_rules_enabled": sum(1 for r in runtime.gift_rules.get_rules() if r.get("enabled")),
                },
            }
        )

    async def api_scratch_start(req: web.Request) -> web.Response:
        body = await _read_json_obj(req, allow_empty=True)
        st = runtime.scratch.start(
            title=str(body.get("title") or ""),
            prize_text=str(body.get("prize_text") or ""),
            prize_sub=str(body.get("prize_sub") or ""),
        )
        runtime.store.update_settings({"active_view": "scratch"})
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_scratch_scratch(req: web.Request) -> web.Response:
        body = await _read_json_obj(req, allow_empty=True)
        zone = body.get("zone")
        st = runtime.scratch.scratch(
            user_name=str(body.get("user_name") or "主播"),
            zone=int(zone) if zone is not None else None,
        )
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_scratch_reveal(_: web.Request) -> web.Response:
        st = runtime.scratch.reveal()
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_scratch_reset(_: web.Request) -> web.Response:
        st = runtime.scratch.reset()
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_review_config(req: web.Request) -> web.Response:
        body = await _read_json_obj(req)
        st = runtime.review.configure(body)
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_review_add(req: web.Request) -> web.Response:
        body = await _read_json_obj(req)
        st = runtime.review.add_card(
            title=str(body.get("title") or "粉丝投稿"),
            author=str(body.get("author") or "匿名投稿"),
            text=str(body.get("text") or ""),
            image_url=str(body.get("image_url") or ""),
        )
        if body.get("push_obs", True):
            runtime.store.update_settings({"active_view": "review"})
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_review_swipe(req: web.Request) -> web.Response:
        body = await _read_json_obj(req)
        st = runtime.review.swipe(str(body.get("direction") or "right"))
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_review_clear(_: web.Request) -> web.Response:
        st = runtime.review.clear()
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_mascot_prop(req: web.Request) -> web.Response:
        body = await _read_json_obj(req, allow_empty=True)
        payload = {
            "id": uuid.uuid4().hex[:10],
            "kind": str(body.get("kind") or "milktea"),
            "user_name": str(body.get("user_name") or "星芒观众"),
            "text": str(body.get("text") or "干杯！今天也要元气满满 ✨"),
        }
        await runtime._broadcast_json(runtime.ws_clients, {"type": "mascot_prop", "data": payload})
        return web.json_response({"ok": True, "data": payload})

    async def api_hype_pulse(req: web.Request) -> web.Response:
        body = await _read_json_obj(req, allow_empty=True)
        weight = float(body.get("weight") or 25.0)
        runtime.record_hype(weight)
        ekey = str(body.get("emote_key") or "").strip()
        if ekey and not runtime.panic_active:
            pack = runtime.get_active_theme_pack()
            efname = (pack.get("emote_map") or {}).get(ekey)
            eurl = f"{pack.get('emotes_base_url', '')}/{efname}" if efname and pack.get("emotes_base_url") else ""
            await runtime._broadcast_json(
                runtime.ws_clients,
                {
                    "type": "emote_pop",
                    "data": {
                        "id": uuid.uuid4().hex[:10],
                        "key": ekey,
                        "user_name": str(body.get("user_name") or "星芒观众"),
                        "text": str(body.get("text") or "好耶！太可爱了！"),
                        "emote_url": eurl,
                    },
                },
            )
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": runtime.get_hype_state()})

    # ---- Integrations: OBS WebSocket v5 & VTube Studio ----
    async def api_obs_config(req: web.Request) -> web.Response:
        body = await _read_json_obj(req)
        if "obs_ws_url" in body:
            runtime.store.update_settings({"obs_ws_url": str(body["obs_ws_url"]).strip()})
        if "obs_ws_password" in body and str(body["obs_ws_password"]).strip():
            runtime.store.update_secrets({"obs_ws_password": str(body["obs_ws_password"]).strip()})
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": runtime.store.get_secret_flags()})

    async def api_obs_scenes(_: web.Request) -> web.Response:
        try:
            data = await runtime.obs.get_status_and_scenes()
            return web.json_response({"ok": True, "data": data})
        except Exception as exc:
            return _json_error(str(exc), status=502)

    async def api_obs_install_sources(req: web.Request) -> web.Response:
        body = await _read_json_obj(req)
        scene = str(body.get("scene_name") or "").strip()
        keys = body.get("keys") or ["overlay", "chat"]
        base_url = str(body.get("base_url") or f"http://{req.host}").strip()
        if not scene:
            return _json_error("请先选择目标 OBS 场景")
        try:
            res = await runtime.obs.install_browser_sources(scene, base_url, [str(k) for k in keys])
            return web.json_response({"ok": True, "data": res})
        except Exception as exc:
            return _json_error(str(exc), status=502)

    async def api_obs_switch_scene(req: web.Request) -> web.Response:
        body = await _read_json_obj(req)
        scene = str(body.get("scene_name") or "").strip()
        if not scene:
            return _json_error("请指定场景名称")
        try:
            res = await runtime.obs.set_scene(scene)
            return web.json_response({"ok": True, "data": res})
        except Exception as exc:
            return _json_error(str(exc), status=502)

    async def api_vts_config(req: web.Request) -> web.Response:
        body = await _read_json_obj(req)
        patch: dict[str, Any] = {}
        if "vts_ws_url" in body:
            patch["vts_ws_url"] = str(body["vts_ws_url"]).strip()
        if "vts_bindings" in body and isinstance(body["vts_bindings"], dict):
            patch["vts_bindings"] = body["vts_bindings"]
        if patch:
            runtime.store.update_settings(patch)
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": runtime.store.get_settings()})

    async def api_vts_auth(_: web.Request) -> web.Response:
        try:
            hotkeys = await runtime.vts.request_auth()
            await runtime.broadcast_state()
            return web.json_response({"ok": True, "data": {"hotkeys": hotkeys}})
        except Exception as exc:
            return _json_error(str(exc), status=502)

    async def api_vts_hotkeys(_: web.Request) -> web.Response:
        try:
            hotkeys = await runtime.vts.fetch_hotkeys()
            return web.json_response({"ok": True, "data": {"hotkeys": hotkeys}})
        except Exception as exc:
            return _json_error(str(exc), status=502)

    async def api_vts_trigger(req: web.Request) -> web.Response:
        body = await _read_json_obj(req)
        hid = str(body.get("hotkey_id") or "").strip()
        if not hid:
            return _json_error("请先选择要测试的热键")
        try:
            await runtime.vts.trigger_hotkey(hid)
            return web.json_response({"ok": True})
        except Exception as exc:
            return _json_error(str(exc), status=502)

    # ---- Games Plugin System ----
    async def api_games_list(_: web.Request) -> web.Response:
        return web.json_response({"ok": True, "data": runtime.games_manager.list_games()})

    async def api_games_install(req: web.Request) -> web.Response:
        reader = await req.multipart()
        field = await reader.next()
        if field is None or field.name != "file":
            return _json_error("请上传游戏 ZIP 包（字段名 file）")
        raw = await field.read(decode=False)
        try:
            installed = runtime.games_manager.install_zip_bytes(raw)
        except ValueError as exc:
            return _json_error(str(exc))
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": installed})

    async def api_games_delete(req: web.Request) -> web.Response:
        gid = req.match_info["game_id"]
        try:
            removed = runtime.games_manager.uninstall(gid)
        except ValueError as exc:
            return _json_error(str(exc))
        if not removed:
            return _json_error("未找到游戏", status=404)
        await runtime.broadcast_state()
        return web.json_response({"ok": True})

    async def api_game_command(req: web.Request) -> web.Response:
        gid = req.match_info["game_id"]
        body = await _read_json_obj(req, allow_empty=True)
        await runtime._broadcast_json(
            runtime.game_ws_clients,
            {"type": "game_cmd", "game_id": gid, "cmd": str(body.get("cmd") or ""), "payload": body},
        )
        return web.json_response({"ok": True})

    async def serve_game_asset(req: web.Request) -> web.Response:
        gid = req.match_info["game_id"]
        rel = req.match_info["path"]
        target = runtime.games_manager.resolve_asset(gid, rel)
        if not target:
            return web.Response(status=404)
        ctype, _ = mimetypes.guess_type(target.name)
        return web.FileResponse(target, headers={"Content-Type": ctype or "application/octet-stream", "Cache-Control": "no-cache"})

    # ---- Theme Stickers, VRM & Emotes ----
    async def serve_theme_sticker(req: web.Request) -> web.Response:
        pack_id = req.match_info.get("pack_id", "default")
        fname = req.match_info["filename"]
        p = runtime.themes.resolve_sticker(pack_id, fname)
        if not p:
            return web.Response(status=404)
        return web.FileResponse(p)

    async def serve_theme_vrm(req: web.Request) -> web.Response:
        pack_id = req.match_info.get("pack_id", "default")
        fname = req.match_info["filename"]
        p = runtime.themes.resolve_vrm(pack_id, fname)
        if not p:
            return web.Response(status=404)
        return web.FileResponse(p, headers={"Content-Type": "model/gltf-binary", "Cache-Control": "no-cache"})

    async def serve_theme_emote(req: web.Request) -> web.Response:
        pack_id = req.match_info.get("pack_id", "default")
        fname = req.match_info["filename"]
        p = runtime.themes.resolve_emote(pack_id, fname)
        if not p:
            return web.Response(status=404)
        return web.FileResponse(p)

    async def serve_theme_card(req: web.Request) -> web.Response:
        pack_id = req.match_info.get("pack_id", "default")
        fname = req.match_info["filename"]
        p = runtime.themes.resolve_card(pack_id, fname)
        if not p:
            return web.Response(status=404)
        return web.FileResponse(p)

    async def serve_theme_video(req: web.Request) -> web.Response:
        pack_id = req.match_info.get("pack_id", "default")
        fname = req.match_info["filename"]
        p = runtime.themes.resolve_video(pack_id, fname)
        if not p:
            return web.Response(status=404)
        return web.FileResponse(p)

    # ---- Safety, Privacy, Config Backup, Themes, Widgets, Session Report, Triggers ----
    async def api_safety_panic(_: web.Request) -> web.Response:
        runtime.panic_active = True
        runtime.marshmallow.active_card = None
        await runtime._broadcast_json(runtime.ws_clients, {"type": "panic_clear"})
        await runtime._broadcast_json(runtime.game_ws_clients, {"type": "panic_clear", "panic_active": True})
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": {"panic_active": True}})

    async def api_safety_resume(_: web.Request) -> web.Response:
        runtime.panic_active = False
        await runtime._broadcast_json(runtime.game_ws_clients, {"type": "panic_clear", "panic_active": False})
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": {"panic_active": False}})

    async def api_safety_quiet(req: web.Request) -> web.Response:
        body = await _read_json_obj(req)
        cur = bool(runtime.store.get_settings().get("asmr_quiet_mode", False))
        nxt = bool(body["enabled"]) if "enabled" in body else (not cur)
        updated = runtime.store.update_settings({"asmr_quiet_mode": nxt})
        pack = runtime.get_active_theme_pack()
        await runtime._broadcast_json(
            runtime.game_ws_clients,
            {
                "type": "theme",
                "theme": pack["id"],
                "theme_pack": pack,
                "overlay_style": updated.get("overlay_style", "celestial_dark"),
                "quiet_mode": nxt,
                "sound_enabled": bool(updated.get("sound_enabled", True)),
                "sound_volume": float(updated.get("sound_volume", 0.6)),
                "panic_active": runtime.panic_active,
                "stickers": pack.get("stickers", []),
            },
        )
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": {"asmr_quiet_mode": nxt}})

    async def api_privacy_purge(_: web.Request) -> web.Response:
        runtime.store.purge_viewer_data()
        runtime.impression.reset_session()
        runtime.marshmallow.clear()
        runtime.celebration.clear_viewer_wishes()
        runtime.router._recent.clear()
        runtime.checkin._records.clear()
        runtime.session_report.reset_session()
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": {"purged": True}})

    async def api_config_export(_: web.Request) -> web.Response:
        data = runtime.store.export_sanitized_config()
        return web.Response(
            text=json.dumps(data, ensure_ascii=False, indent=2),
            content_type="application/json",
            headers={"Content-Disposition": 'attachment; filename="chat-arcade-config-backup.json"'},
        )

    async def api_config_import(req: web.Request) -> web.Response:
        body = await _read_json_obj(req)
        try:
            restored = runtime.store.import_sanitized_config(body)
        except ValueError as exc:
            return _json_error(str(exc))
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": {"restored": restored}})

    async def api_themes_list(_: web.Request) -> web.Response:
        return web.json_response({"ok": True, "data": runtime.themes.list_packs()})

    async def api_themes_install(req: web.Request) -> web.Response:
        reader = await req.multipart()
        field = await reader.next()
        if not field or field.name != "file":
            return _json_error("请上传主题包 .zip 文件")
        raw = await field.read(decode=False)
        try:
            pack = runtime.themes.install_zip(raw)
        except ValueError as exc:
            return _json_error(str(exc))
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": pack})

    async def api_widgets_goal(req: web.Request) -> web.Response:
        body = await _read_json_obj(req)
        action = str(body.get("action") or "update")
        st = runtime.widgets.update_goal(action=action, payload=body)
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_widgets_timer(req: web.Request) -> web.Response:
        body = await _read_json_obj(req)
        action = str(body.get("action") or "configure")
        st = runtime.widgets.update_timer(action=action, payload=body)
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_widgets_asmr(req: web.Request) -> web.Response:
        body = await _read_json_obj(req)
        action = str(body.get("action") or "configure")
        st = runtime.widgets.update_asmr(action=action, payload=body)
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_fleet_config(req: web.Request) -> web.Response:
        body = await _read_json_obj(req)
        st = runtime.fleet.update_config(body)
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_fleet_profile(req: web.Request) -> web.Response:
        body = await _read_json_obj(req)
        ukey = str(body.get("uid_key") or "").strip()
        try:
            st = runtime.fleet.update_profile(ukey, body)
        except ValueError as exc:
            return _json_error(str(exc))
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_fleet_action(req: web.Request) -> web.Response:
        body = await _read_json_obj(req)
        ukey = str(body.get("uid_key") or "").strip()
        st = runtime.fleet.trigger_action(ukey, str(body.get("action") or ""), str(body.get("bubble") or ""))
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_fleet_demo(_: web.Request) -> web.Response:
        st = runtime.fleet.demo_spawn()
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_fleet_clear(_: web.Request) -> web.Response:
        st = runtime.fleet.clear_present()
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_session_reset(_: web.Request) -> web.Response:
        st = runtime.session_report.reset_session()
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_session_highlight(req: web.Request) -> web.Response:
        body = await _read_json_obj(req)
        item = runtime.session_report.add_manual_highlight(str(body.get("label") or ""))
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": item})

    async def api_session_highlight_delete(req: web.Request) -> web.Response:
        hid = req.match_info["hid"]
        ok = runtime.session_report.delete_highlight(hid)
        await runtime.broadcast_state()
        return web.json_response({"ok": ok})

    async def api_session_report_md(_: web.Request) -> web.Response:
        md = runtime.session_report.export_markdown(
            runtime.impression.get_state(),
            runtime.songs.get_state(),
            runtime.raffle.get_state(include_history=True),
        )
        return web.Response(
            text=md,
            content_type="text/markdown",
            charset="utf-8",
            headers={"Content-Disposition": 'attachment; filename="chat-arcade-stream-report.md"'},
        )

    async def api_session_highlights_srt(_: web.Request) -> web.Response:
        srt = runtime.session_report.export_srt()
        return web.Response(
            text=srt,
            content_type="text/plain",
            charset="utf-8",
            headers={"Content-Disposition": 'attachment; filename="chat-arcade-highlights.srt"'},
        )

    async def api_marshmallow_import(req: web.Request) -> web.Response:
        body = await _read_json_obj(req)
        text = str(body.get("text") or "")
        source_label = str(body.get("source_label") or "外站导入")
        mode = str(body.get("mode") or "paragraph")
        if not text.strip():
            return _json_error("请粘贴至少一条棉花糖内容")
        res = runtime.marshmallow.import_batch(text, source_label=source_label, mode=mode)
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": res})

    async def api_celeb_atmosphere(req: web.Request) -> web.Response:
        body = await _read_json_obj(req)
        st = runtime.celebration.set_atmosphere(body.get("effect"), body.get("intensity"))
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_celeb_mode(req: web.Request) -> web.Response:
        body = await _read_json_obj(req)
        st = runtime.celebration.set_stage_mode(str(body.get("mode") or "tree"))
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_celeb_tree(req: web.Request) -> web.Response:
        body = await _read_json_obj(req)
        st = runtime.celebration.tree_action(req.match_info["action"], body)
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_celeb_giftbox(req: web.Request) -> web.Response:
        body = await _read_json_obj(req)
        st = runtime.celebration.giftbox_action(req.match_info["action"], body)
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_celeb_snowman(req: web.Request) -> web.Response:
        body = await _read_json_obj(req)
        st = runtime.celebration.snowman_action(req.match_info["action"], body)
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_celeb_cake(req: web.Request) -> web.Response:
        body = await _read_json_obj(req)
        st = runtime.celebration.cake_action(req.match_info["action"], body)
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_celeb_cert(req: web.Request) -> web.Response:
        body = await _read_json_obj(req)
        st = runtime.celebration.set_certificate(body)
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_floral_state(_: web.Request) -> web.Response:
        return web.json_response({"ok": True, "data": runtime.floral.get_state()})

    async def api_floral_template(req: web.Request) -> web.Response:
        body = await _read_json_obj(req)
        st = runtime.floral.select_template(
            str(body.get("template_id") or "wreath"),
            str(body.get("scale") or "single"),
            str(body.get("frame_style") or "wood"),
            str(body.get("title") or ""),
        )
        await runtime._broadcast_json(runtime.game_ws_clients, {"type": "floral_reset", "data": st})
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_floral_style(req: web.Request) -> web.Response:
        body = await _read_json_obj(req)
        st = runtime.floral.set_frame_style(body.get("frame_style"), body.get("title"))
        await runtime._broadcast_json(runtime.game_ws_clients, {"type": "floral_reset", "data": st})
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_floral_upload(req: web.Request) -> web.Response:
        reader = await req.multipart()
        img_bytes = b""
        scale = "single"
        title = "专属定制永生花相框"
        while True:
            field = await reader.next()
            if field is None:
                break
            if field.name == "file":
                img_bytes = await field.read(decode=False)
            elif field.name == "scale":
                scale = (await field.text()).strip() or "single"
            elif field.name == "title":
                title = (await field.text()).strip() or title
        if not img_bytes:
            return _json_error("请上传图片文件")
        try:
            st = runtime.floral.load_custom_image(img_bytes, title=title, scale=scale)
        except ValueError as exc:
            return _json_error(str(exc))
        await runtime._broadcast_json(runtime.game_ws_clients, {"type": "floral_reset", "data": st})
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_floral_plant(req: web.Request) -> web.Response:
        body = await _read_json_obj(req)
        planted, _ = runtime.floral.plant_burst(
            str(body.get("user") or "主播"),
            int(body.get("count") or 5),
            str(body.get("note") or ""),
        )
        await runtime._broadcast_json(runtime.game_ws_clients, {"type": "floral_plant", "data": {"cells": planted, "planted_count": runtime.floral.state["planted_count"], "total_cells": runtime.floral.state["total_cells"], "sealed": runtime.floral.state["sealed"]}})
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": {"planted": len(planted)}})

    async def api_floral_seal(req: web.Request) -> web.Response:
        body = await _read_json_obj(req)
        st = runtime.floral.set_sealed(bool(body.get("sealed", True)))
        await runtime._broadcast_json(runtime.game_ws_clients, {"type": "floral_reset", "data": st})
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_floral_reset(_: web.Request) -> web.Response:
        st = runtime.floral.reset_progress()
        await runtime._broadcast_json(runtime.game_ws_clients, {"type": "floral_reset", "data": st})
        await runtime.broadcast_state()
        return web.json_response({"ok": True, "data": st})

    async def api_celeb_keepsake(_: web.Request) -> web.Response:
        doc = runtime.celebration.export_keepsake_html(runtime.get_active_theme_pack())
        return web.Response(
            text=doc,
            content_type="text/html",
            charset="utf-8",
            headers={"Content-Disposition": 'attachment; filename="chat-arcade-keepsake-book.html"'},
        )

    async def api_local_trigger(req: web.Request) -> web.Response:
        action = req.match_info["action"]
        if action == "panic":
            return await api_safety_panic(req)
        if action == "resume":
            return await api_safety_resume(req)
        if action == "quiet_toggle":
            return await api_safety_quiet(req)
        if action == "highlight":
            item = runtime.session_report.add_manual_highlight("快捷键/外部触发打点")
            await runtime.broadcast_state()
            return web.json_response({"ok": True, "data": item})
        if action == "next_song":
            st = runtime.songs.play_next()
            runtime.widgets.on_song_done()
            await runtime.broadcast_state()
            return web.json_response({"ok": True, "data": st})
        if action == "goal_plus":
            st = runtime.widgets.update_goal(action="delta", payload={"delta": 1})
            await runtime.broadcast_state()
            return web.json_response({"ok": True, "data": st})
        if action == "blow_candles":
            st = runtime.celebration.cake_action("blow", {})
            await runtime.broadcast_state()
            return web.json_response({"ok": True, "data": st})
        if action == "open_giftbox":
            st = runtime.celebration.giftbox_action("open", {})
            await runtime.broadcast_state()
            return web.json_response({"ok": True, "data": st})
        if action == "snow_toggle":
            cur = runtime.celebration.state["atmosphere"]["effect"]
            st = runtime.celebration.set_atmosphere("off" if cur == "snow" else "snow")
            await runtime.broadcast_state()
            return web.json_response({"ok": True, "data": st})
        if action == "floral_seal":
            st = runtime.floral.set_sealed(True)
            await runtime._broadcast_json(runtime.game_ws_clients, {"type": "floral_reset", "data": st})
            await runtime.broadcast_state()
            return web.json_response({"ok": True, "data": st})
        if action == "floral_burst":
            planted, _ = runtime.floral.plant_burst("主播", 5, "花束连插")
            await runtime._broadcast_json(runtime.game_ws_clients, {"type": "floral_plant", "data": {"cells": planted, "planted_count": runtime.floral.state["planted_count"], "total_cells": runtime.floral.state["total_cells"], "sealed": runtime.floral.state["sealed"]}})
            await runtime.broadcast_state()
            return web.json_response({"ok": True, "data": {"planted": len(planted)}})
        if action.startswith("preset_"):
            preset = action.removeprefix("preset_")
            try:
                updated = runtime.apply_scene_preset(preset)
            except ValueError as exc:
                return _json_error(str(exc))
            await runtime.broadcast_state()
            return web.json_response({"ok": True, "data": updated})
        return _json_error(f"未知触发动作：{action}", status=404)

    # ---- WebSockets ----
    async def ws_handler(req: web.Request) -> web.WebSocketResponse:
        ws = web.WebSocketResponse(heartbeat=25)
        await ws.prepare(req)
        runtime.ws_clients.add(ws)
        try:
            await ws.send_json({"type": "state", "data": runtime.get_snapshot()})
            async for msg in ws:
                if msg.type == WSMsgType.TEXT and msg.data == "ping":
                    await ws.send_str("pong")
        finally:
            runtime.ws_clients.discard(ws)
        return ws

    async def ws_game_handler(req: web.Request) -> web.WebSocketResponse:
        ws = web.WebSocketResponse(heartbeat=25)
        await ws.prepare(req)
        runtime.game_ws_clients.add(ws)
        try:
            pack = runtime.get_active_theme_pack()
            settings = runtime.store.get_settings()
            await ws.send_json(
                {
                    "type": "welcome",
                    "version": __version__,
                    "theme": pack["id"],
                    "theme_pack": pack,
                    "overlay_style": settings.get("overlay_style", "celestial_dark"),
                    "quiet_mode": bool(settings.get("asmr_quiet_mode", False)),
                    "sound_enabled": bool(settings.get("sound_enabled", True)),
                    "sound_volume": float(settings.get("sound_volume", 0.6)),
                    "panic_active": runtime.panic_active,
                    "stickers": pack.get("stickers", []),
                    "quiz": runtime.quiz.get_state(),
                }
            )
            async for msg in ws:
                if msg.type == WSMsgType.TEXT:
                    try:
                        data = json.loads(msg.data)
                    except Exception:
                        continue
                    if data.get("type") == "game_event":
                        await runtime._broadcast_json(
                            runtime.ws_clients,
                            {"type": "game_event", "data": data.get("data"), "game_id": data.get("game_id")},
                        )
                        if isinstance(data.get("data"), dict) and data["data"].get("kind") == "highlight":
                            asyncio.create_task(runtime.vts.trigger_for_event("game_highlight"))
        finally:
            runtime.game_ws_clients.discard(ws)
        return ws

    # ---- Frontend SPA fallback ----
    async def serve_spa(req: web.Request) -> web.Response:
        dist = runtime.web_dist_dir.resolve()
        req_path = req.path.lstrip("/")
        if req_path.startswith(("api/", "server/", "data/", "tests/", "scripts/", "bridges/")) or req_path.endswith((".py", ".env", ".toml", ".lock", ".gd")):
            return web.Response(status=404)
        if req_path and dist.is_dir():
            candidate = (dist / req_path).resolve()
            try:
                candidate.relative_to(dist)
                if candidate.is_file():
                    return web.FileResponse(candidate)
            except ValueError:
                return web.Response(status=403)
        index_html = dist / "index.html"
        if index_html.is_file():
            return web.FileResponse(index_html, headers={"Cache-Control": "no-cache"})
        return web.Response(
            text="<h1>Chat Arcade Backend Running</h1><p>Frontend build not found at web/dist. Run <code>npm run build</code> inside <code>web/</code>.</p>",
            content_type="text/html",
        )

    # Register routes
    app.router.add_get("/api/health", api_health)
    app.router.add_post("/api/desktop/activate", api_desktop_activate)
    app.router.add_post("/api/desktop/quit", api_desktop_quit)
    app.router.add_get("/api/state", api_state)
    app.router.add_get("/api/settings", api_settings_get)
    app.router.add_put("/api/settings", api_settings_put)
    app.router.add_post("/api/presets/apply", api_preset_apply)
    app.router.add_post("/api/connection/connect", api_connect)
    app.router.add_post("/api/connection/disconnect", api_disconnect)

    app.router.add_post("/api/auth/qr/generate", api_qr_generate)
    app.router.add_get("/api/auth/qr/poll", api_qr_poll)
    app.router.add_post("/api/auth/logout", api_auth_logout)
    app.router.add_post("/api/auth/official", api_official_save)
    app.router.add_delete("/api/auth/official", api_official_clear)

    app.router.add_post("/api/simulator/emit", api_sim_emit)
    app.router.add_post("/api/simulator/scenario", api_sim_scenario)
    app.router.add_post("/api/simulator/playtest", api_sim_playtest)

    app.router.add_post("/api/raffle/start", api_raffle_start)
    app.router.add_post("/api/raffle/stop", api_raffle_stop)
    app.router.add_post("/api/raffle/draw", api_raffle_draw)
    app.router.add_post("/api/raffle/cancel", api_raffle_cancel)
    app.router.add_post("/api/raffle/reset", api_raffle_reset)
    app.router.add_post("/api/raffle/clear-past", api_raffle_clear_past)
    app.router.add_get("/api/raffle/export", api_raffle_export)
    app.router.add_get("/api/raffle/history", api_raffle_history)
    app.router.add_delete("/api/raffle/history", api_raffle_history_clear)

    app.router.add_post("/api/draw/pick", api_draw_pick)
    app.router.add_post("/api/draw/group", api_draw_group)
    app.router.add_post("/api/draw/clear", api_draw_clear)
    app.router.add_post("/api/draw/preset", api_draw_preset_save)
    app.router.add_delete("/api/draw/preset/{preset_id}", api_draw_preset_delete)

    app.router.add_post("/api/poll/start", api_poll_start)
    app.router.add_post("/api/poll/stop", api_poll_stop)
    app.router.add_post("/api/poll/reset", api_poll_reset)

    app.router.add_post("/api/queue/configure", api_queue_config)
    app.router.add_post("/api/queue/add", api_queue_add)
    app.router.add_post("/api/queue/next", api_queue_next)
    app.router.add_post("/api/queue/promote", api_queue_promote)
    app.router.add_post("/api/queue/remove", api_queue_remove)
    app.router.add_post("/api/queue/clear", api_queue_clear)

    app.router.add_post("/api/songs/config", api_songs_config)
    app.router.add_get("/api/songs/repertoire", api_songs_repertoire_get)
    app.router.add_put("/api/songs/repertoire", api_songs_repertoire_put)
    app.router.add_post("/api/songs/add", api_songs_add)
    app.router.add_post("/api/songs/next", api_songs_next)
    app.router.add_post("/api/songs/promote", api_songs_promote)
    app.router.add_post("/api/songs/remove", api_songs_remove)
    app.router.add_post("/api/songs/clear", api_songs_clear)

    app.router.add_post("/api/impression/reset", api_impression_reset)
    app.router.add_post("/api/impression/tag", api_impression_tag)
    app.router.add_post("/api/impression/remove-tag", api_impression_remove_tag)

    app.router.add_post("/api/checkin/config", api_checkin_config)
    app.router.add_post("/api/checkin/clear", api_checkin_clear)

    app.router.add_get("/api/gifts/rules", api_gifts_get)
    app.router.add_put("/api/gifts/rules", api_gifts_put)
    app.router.add_post("/api/gifts/presets/bilibili", api_gifts_presets_bilibili)
    app.router.add_post("/api/gifts/preview/{rule_id}", api_gifts_preview)
    app.router.add_post("/api/media/upload", api_media_upload)
    app.router.add_get("/media/{filename}", serve_media)

    app.router.add_get("/api/quiz/bank", api_quiz_bank_get)
    app.router.add_put("/api/quiz/bank", api_quiz_bank_put)
    app.router.add_post("/api/quiz/{action}", api_quiz_action)

    app.router.add_get("/api/fishing/dex", api_fishing_dex_get)
    app.router.add_put("/api/fishing/dex", api_fishing_dex_put)
    app.router.add_get("/api/pet/state", api_pet_get)
    app.router.add_put("/api/pet/state", api_pet_put)
    app.router.add_post("/api/pet/reset", api_pet_reset)

    app.router.add_post("/api/marshmallow/config", api_marshmallow_config)
    app.router.add_post("/api/marshmallow/pin", api_marshmallow_pin)
    app.router.add_post("/api/marshmallow/dismiss", api_marshmallow_dismiss)
    app.router.add_post("/api/marshmallow/add", api_marshmallow_add)
    app.router.add_post("/api/marshmallow/edit", api_marshmallow_edit)
    app.router.add_post("/api/marshmallow/display", api_marshmallow_display)
    app.router.add_post("/api/marshmallow/remove", api_marshmallow_remove)
    app.router.add_post("/api/marshmallow/clear", api_marshmallow_clear)
    app.router.add_post("/api/marshmallow/stamp", api_marshmallow_stamp)
    app.router.add_post("/api/marshmallow/stamp/clear", api_marshmallow_stamp_clear)
    app.router.add_get("/api/preflight", api_preflight)
    app.router.add_post("/api/scratch/start", api_scratch_start)
    app.router.add_post("/api/scratch/scratch", api_scratch_scratch)
    app.router.add_post("/api/scratch/reveal", api_scratch_reveal)
    app.router.add_post("/api/scratch/reset", api_scratch_reset)
    app.router.add_post("/api/review/config", api_review_config)
    app.router.add_post("/api/review/add", api_review_add)
    app.router.add_post("/api/review/swipe", api_review_swipe)
    app.router.add_post("/api/review/clear", api_review_clear)
    app.router.add_post("/api/mascot/prop", api_mascot_prop)
    app.router.add_post("/api/hype/pulse", api_hype_pulse)

    app.router.add_post("/api/integrations/obs/config", api_obs_config)
    app.router.add_get("/api/integrations/obs/scenes", api_obs_scenes)
    app.router.add_post("/api/integrations/obs/install-sources", api_obs_install_sources)
    app.router.add_post("/api/integrations/obs/switch-scene", api_obs_switch_scene)

    app.router.add_post("/api/integrations/vts/config", api_vts_config)
    app.router.add_post("/api/integrations/vts/auth", api_vts_auth)
    app.router.add_get("/api/integrations/vts/hotkeys", api_vts_hotkeys)
    app.router.add_post("/api/integrations/vts/trigger", api_vts_trigger)

    app.router.add_get("/api/games", api_games_list)
    app.router.add_post("/api/games/install", api_games_install)
    app.router.add_post("/api/games/{game_id}/command", api_game_command)
    app.router.add_delete("/api/games/{game_id}", api_games_delete)
    app.router.add_get("/games/{game_id}/{path:.+}", serve_game_asset)

    app.router.add_get("/themes/{pack_id}/stickers/{filename}", serve_theme_sticker)
    app.router.add_get("/themes/{pack_id}/vrm/{filename}", serve_theme_vrm)
    app.router.add_get("/themes/{pack_id}/emotes/{filename}", serve_theme_emote)
    app.router.add_get("/themes/{pack_id}/cards/{filename}", serve_theme_card)
    app.router.add_get("/themes/{pack_id}/videos/{filename}", serve_theme_video)

    app.router.add_post("/api/safety/panic", api_safety_panic)
    app.router.add_post("/api/safety/resume", api_safety_resume)
    app.router.add_post("/api/safety/quiet", api_safety_quiet)
    app.router.add_post("/api/privacy/purge", api_privacy_purge)
    app.router.add_get("/api/config/export", api_config_export)
    app.router.add_post("/api/config/import", api_config_import)

    app.router.add_get("/api/themes", api_themes_list)
    app.router.add_post("/api/themes/install", api_themes_install)

    app.router.add_post("/api/widgets/goal", api_widgets_goal)
    app.router.add_post("/api/widgets/timer", api_widgets_timer)
    app.router.add_post("/api/widgets/asmr", api_widgets_asmr)
    app.router.add_post("/api/fleet/config", api_fleet_config)
    app.router.add_post("/api/fleet/profile", api_fleet_profile)
    app.router.add_post("/api/fleet/action", api_fleet_action)
    app.router.add_post("/api/fleet/demo", api_fleet_demo)
    app.router.add_post("/api/fleet/clear", api_fleet_clear)

    app.router.add_post("/api/celebration/atmosphere", api_celeb_atmosphere)
    app.router.add_post("/api/celebration/mode", api_celeb_mode)
    app.router.add_post("/api/celebration/tree/{action}", api_celeb_tree)
    app.router.add_post("/api/celebration/giftbox/{action}", api_celeb_giftbox)
    app.router.add_post("/api/celebration/snowman/{action}", api_celeb_snowman)
    app.router.add_post("/api/celebration/cake/{action}", api_celeb_cake)
    app.router.add_post("/api/celebration/certificate", api_celeb_cert)
    app.router.add_get("/api/celebration/keepsake/html", api_celeb_keepsake)

    app.router.add_get("/api/floral/state", api_floral_state)
    app.router.add_post("/api/floral/template", api_floral_template)
    app.router.add_post("/api/floral/style", api_floral_style)
    app.router.add_post("/api/floral/upload-image", api_floral_upload)
    app.router.add_post("/api/floral/plant", api_floral_plant)
    app.router.add_post("/api/floral/seal", api_floral_seal)
    app.router.add_post("/api/floral/reset", api_floral_reset)

    app.router.add_post("/api/session/reset", api_session_reset)
    app.router.add_post("/api/session/highlight", api_session_highlight)
    app.router.add_delete("/api/session/highlight/{hid}", api_session_highlight_delete)
    app.router.add_get("/api/session/report/markdown", api_session_report_md)
    app.router.add_get("/api/session/highlights/srt", api_session_highlights_srt)

    app.router.add_post("/api/marshmallow/import", api_marshmallow_import)
    app.router.add_post("/api/trigger/{action}", api_local_trigger)

    app.router.add_get("/ws", ws_handler)
    app.router.add_get("/ws/game", ws_game_handler)

    app.router.add_get("/", serve_spa)
    app.router.add_get("/{tail:.*}", serve_spa)
    return app
