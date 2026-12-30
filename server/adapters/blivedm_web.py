"""Direct Bilibili WebSocket adapter backed by vendored MIT blivedm_pinned."""

from __future__ import annotations

import asyncio
import hashlib
import logging
import re
import time
from typing import Any

import aiohttp
import yarl

from ..core.models import (
    AdapterCapabilities,
    ConnectionStatus,
    LiveEvent,
    LivePayload,
    LiveUser,
)
from ..core.storage import LocalStore
from .base import LiveEventAdapter

logger = logging.getLogger(__name__)

_BILI_COOKIE_ORIGINS = (
    yarl.URL("https://www.bilibili.com/"),
    yarl.URL("https://api.bilibili.com/"),
    yarl.URL("https://api.live.bilibili.com/"),
    yarl.URL("https://live.bilibili.com/"),
)


def _safe_uid(uid: Any) -> str | None:
    if uid in (None, "", 0, "0"):
        return None
    return str(uid)


def _ev_id(prefix: str, *parts: Any) -> str:
    raw = "|".join([prefix, *(str(p) for p in parts)])
    return hashlib.sha1(raw.encode("utf-8", errors="ignore")).hexdigest()[:24]


class BlivedmWebAdapter(LiveEventAdapter):
    """Connects directly to Bilibili live room (anonymous WBI/buvid or optional QR cookie)."""

    def __init__(self, on_event, on_status, store: LocalStore) -> None:
        super().__init__(on_event, on_status)
        self._store = store
        self._client: Any = None
        self._session: aiohttp.ClientSession | None = None
        self._tasks: set[asyncio.Task[Any]] = set()
        self._manual_disconnect: bool = False
        self._connected_event: asyncio.Event | None = None
        self._last_status_emit_mono: float = 0.0
        self._user_cache: dict[str, dict[str, Any]] = {}
        self._status = ConnectionStatus(
            source="blivedm_web",
            capabilities=AdapterCapabilities(
                has_stable_uid=True,
                has_gift_id=True,
                has_exact_price=True,
                has_medal=True,
                has_guard=True,
                has_super_chat=True,
                supports_qr_login=True,
                note="免装其他软件，输入 B 站房间号即可直连（匿名下 B 站可能脱敏部分昵称/UID，可按需扫码获取完整身份）。",
            ),
        )

    @property
    def status(self) -> ConnectionStatus:
        flags = self._store.get_secret_flags()
        self._status.logged_in = flags["has_bilibili_login"]
        self._status.account_name = flags["account_name"]
        return self._status

    async def connect(self, config: dict) -> None:
        await self.disconnect()
        self._manual_disconnect = False
        self._status.masked_identity_detected = False
        raw_room = str(config.get("room_id") or "").strip()
        m_url = re.search(r"live\.bilibili\.com/(?:blanc/)?(\d+)", raw_room)
        if m_url:
            raw_room = m_url.group(1)
        if not raw_room.isdigit() or int(raw_room) <= 0:
            self._status.state = "error"
            self._status.last_error = "请输入有效的 B 站直播间数字房间号（支持短号与长号）。"
            self._emit_status()
            return

        room_id = int(raw_room)
        self._status.room_id = str(room_id)
        self._status.state = "connecting"
        self._status.last_error = None
        self._emit_status()

        try:
            from server.vendor.blivedm_pinned import blivedm  # noqa: PLC0415

            secrets = self._store.get_secrets()
            cookies: dict[str, str] = {}
            if secrets.get("sessdata"):
                cookies["SESSDATA"] = str(secrets["sessdata"])
            if secrets.get("bili_jct"):
                cookies["bili_jct"] = str(secrets["bili_jct"])
            if secrets.get("dedeuserid"):
                cookies["DedeUserID"] = str(secrets["dedeuserid"])
            if secrets.get("dedeuserid_ckmd5"):
                cookies["DedeUserID__ckMd5"] = str(secrets["dedeuserid_ckmd5"])

            headers = {
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
                ),
                "Referer": f"https://live.bilibili.com/{room_id}",
            }
            jar = aiohttp.CookieJar()
            if cookies:
                for origin in _BILI_COOKIE_ORIGINS:
                    jar.update_cookies(cookies, response_url=origin)

            self._session = aiohttp.ClientSession(
                headers=headers,
                cookie_jar=jar,
                timeout=aiohttp.ClientTimeout(total=10),
            )

            room_exists = await self._fetch_room_info(room_id)
            if not room_exists:
                await self.disconnect()
                self._status.state = "error"
                self._status.last_error = f"未找到直播间 {room_id}，请检查房间号是否正确。"
                self._emit_status()
                return

            resolved_room_id = int(self._status.room_id) if str(self._status.room_id).isdigit() else room_id
            uid_int = int(secrets["dedeuserid"]) if str(secrets.get("dedeuserid", "")).isdigit() else (None if cookies else 0)
            adapter_ref = self

            class _ObservableBLiveClient(blivedm.BLiveClient):
                async def _on_ws_connect(self):
                    await super()._on_ws_connect()
                    adapter_ref.on_ws_connected()

                async def _on_ws_close(self):
                    await super()._on_ws_close()
                    adapter_ref.on_ws_disconnected()

            self._connected_event = asyncio.Event()
            self._client = _ObservableBLiveClient(resolved_room_id, uid=uid_int, session=self._session)
            self._client.set_handler(_BlivedmBridgeHandler(self))
            self._client.set_reconnect_policy(blivedm.utils.make_linear_retry_policy(2, 2, 10))

            self._client.start()
            if self._client.room_id:
                self._status.room_id = str(self._client.room_id)
            self._status.capabilities.has_stable_uid = bool(cookies)
            self._status.capabilities.note = (
                "已使用本机扫码登录态直连，可获取完整 UID / 昵称 / 粉丝牌。"
                if cookies
                else "当前为匿名直连（免登录）：可接收弹幕与礼物，但 B 站风控可能脱敏部分 UID/昵称；如需严格 UID 去重可点击扫码登录。"
            )
            try:
                await asyncio.wait_for(self._connected_event.wait(), timeout=6.0)
            except asyncio.TimeoutError:
                if self._status.state == "connecting":
                    self._status.last_error = "正在等待 B 站弹幕服务器握手响应，后台持续重连中…"
                    self._emit_status()
        except Exception as exc:
            logger.exception("BlivedmWebAdapter connect failed")
            await self.disconnect()
            self._status.state = "error"
            self._status.last_error = f"连接直播间失败：{exc}"
            self._emit_status()

    async def _fetch_room_info(self, room_id: int) -> bool:
        if not self._session:
            return True
        try:
            url = f"https://api.live.bilibili.com/room/v1/Room/get_info?room_id={room_id}"
            async with self._session.get(url, timeout=aiohttp.ClientTimeout(total=6)) as resp:
                if resp.status == 200:
                    j = await resp.json()
                    if j.get("code") not in (0, None):
                        return False
                    data = j.get("data") or {}
                    if data.get("room_id"):
                        self._status.room_id = str(data["room_id"])
                    if data.get("title"):
                        self._status.room_title = str(data["title"])
                    if data.get("live_status") is not None:
                        self._status.live_status = int(data["live_status"])
                    if data.get("online") is not None:
                        self._status.online_count = int(data["online"])
        except Exception:
            # Network hiccup during metadata probe shouldn't block blivedm's own retry loop
            return True
        return True

    async def disconnect(self) -> None:
        self._manual_disconnect = True
        for t in list(self._tasks):
            if not t.done():
                t.cancel()
        self._tasks.clear()
        if self._client is not None:
            try:
                await self._client.stop_and_close()
            except Exception:
                pass
            self._client = None
        if self._session is not None and not self._session.closed:
            try:
                await self._session.close()
            except Exception:
                pass
        self._session = None
        self._status.state = "disconnected"
        self._emit_status()

    def spawn_task(self, coro) -> None:
        task = asyncio.create_task(coro)
        self._tasks.add(task)

        def _done(t: asyncio.Task[Any]) -> None:
            self._tasks.discard(t)
            if not t.cancelled():
                exc = t.exception()
                if exc is not None:
                    logger.warning("BlivedmWebAdapter background task failed: %s", exc)

        task.add_done_callback(_done)

    def on_ws_connected(self) -> None:
        if self._manual_disconnect:
            return
        changed = self._status.state != "connected" or self._status.last_error is not None
        self._status.state = "connected"
        self._status.last_error = None
        if self._connected_event is not None and not self._connected_event.is_set():
            self._connected_event.set()
        if changed:
            self._emit_status()

    def on_ws_disconnected(self) -> None:
        if self._manual_disconnect:
            return
        if self._status.state != "error":
            self._status.state = "connecting"
            self._status.last_error = "弹幕连接断开，正在自动重连…"
            self._emit_status()

    def on_unexpected_stop(self, exc: Exception | None) -> None:
        if self._manual_disconnect:
            return
        self._status.state = "error"
        self._status.last_error = f"直播间连接意外中断：{exc or '连接已关闭'}"
        if self._connected_event is not None and not self._connected_event.is_set():
            self._connected_event.set()
        self._emit_status()

    def remember_user(self, uid: str | None, face: str | None, medal_name: str | None, medal_level: int | None) -> None:
        if not uid:
            return
        if len(self._user_cache) >= 2000:
            self._user_cache.clear()
        cur = self._user_cache.get(uid, {})
        if face:
            cur["avatar_url"] = face
        if medal_name:
            cur["medal_name"] = medal_name
        if medal_level:
            cur["medal_level"] = medal_level
        if cur:
            self._user_cache[uid] = cur

    def lookup_user(self, uid: str | None) -> dict[str, Any]:
        if not uid:
            return {}
        return self._user_cache.get(uid, {})

    async def emit_from_handler(self, event: LiveEvent) -> None:
        self._status.event_count += 1
        self._status.last_event_at = event.occurred_at
        if "***" in (event.user.display_name or ""):
            self._status.masked_identity_detected = True
        now_m = time.monotonic()
        if now_m - self._last_status_emit_mono >= 1.5:
            self._last_status_emit_mono = now_m
            self._emit_status()
        await self._on_event(event)


def _make_blivedm_handler_class():
    try:
        from server.vendor.blivedm_pinned.blivedm import handlers
    except Exception:
        return object

    class _Handler(handlers.BaseHandler):
        _CMD_CALLBACK_DICT = {
            **handlers.BaseHandler._CMD_CALLBACK_DICT,
        }

        def __init__(self, adapter: BlivedmWebAdapter) -> None:
            self._adapter = adapter

        def on_client_stopped(self, client, exception) -> None:
            self._adapter.on_unexpected_stop(exception)

        def _on_danmaku(self, client, message) -> None:
            extra = getattr(message, "extra_dict", {}) or {}
            stable_dm_id = extra.get("id_str") or getattr(message, "rnd", "") or ""
            uid_s = _safe_uid(message.uid)
            face = getattr(message, "face", None) or None
            m_name = getattr(message, "medal_name", None) or None
            m_lvl = getattr(message, "medal_level", None) or None
            self._adapter.remember_user(uid_s, face, m_name, m_lvl)
            ev = LiveEvent(
                type="danmaku",
                room_id=str(client.room_id or self._adapter.status.room_id),
                user=LiveUser(
                    platform_user_id=uid_s,
                    display_name=str(message.uname or "观众"),
                    avatar_url=face,
                    medal_name=m_name,
                    medal_level=m_lvl,
                    medal_room_id=str(getattr(message, "medal_room_id", "") or "") or None,
                    guard_level=getattr(message, "privilege_type", None) or None,
                ),
                payload=LivePayload(text=str(message.msg or ""), raw_type="DANMU_MSG"),
                source="blivedm_web",
                event_id=_ev_id("dm", stable_dm_id, message.uid, message.timestamp, message.msg),
                occurred_at=int(message.timestamp) if getattr(message, "timestamp", 0) else int(time.time() * 1000),
            )
            self._adapter.spawn_task(self._adapter.emit_from_handler(ev))

        def _on_gift(self, client, message) -> None:
            paid = getattr(message, "coin_type", None) == "gold"
            total_coin = getattr(message, "total_coin", 0) or 0
            price_milli = int(total_coin) if paid else 0
            price_cny = price_milli / 1000.0 if paid else 0.0
            uid_s = _safe_uid(message.uid)
            face = getattr(message, "face", None) or None
            m_name = getattr(message, "medal_name", None) or None
            m_lvl = getattr(message, "medal_level", None) or None
            self._adapter.remember_user(uid_s, face, m_name, m_lvl)
            ev = LiveEvent(
                type="gift",
                room_id=str(client.room_id or self._adapter.status.room_id),
                user=LiveUser(
                    platform_user_id=uid_s,
                    display_name=str(message.uname or "观众"),
                    avatar_url=face,
                    medal_name=m_name,
                    medal_level=m_lvl,
                    medal_room_id=str(getattr(message, "medal_room_id", "") or "") or None,
                    guard_level=getattr(message, "guard_level", None) or None,
                ),
                payload=LivePayload(
                    gift_id=int(message.gift_id) if getattr(message, "gift_id", None) else None,
                    gift_name=str(message.gift_name or "礼物"),
                    gift_count=int(message.num or 1),
                    paid=paid,
                    price_cny=price_cny,
                    price_milli_yuan=price_milli,
                    combo_id=str(getattr(message, "batch_combo_id", "") or "") or None,
                    raw_type="SEND_GIFT",
                ),
                source="blivedm_web",
                event_id=_ev_id("gift", message.tid or message.rnd or "", message.uid, message.gift_id, message.num, message.timestamp),
                occurred_at=int(message.timestamp * 1000) if getattr(message, "timestamp", 0) else int(time.time() * 1000),
            )
            self._adapter.spawn_task(self._adapter.emit_from_handler(ev))

        def _on_buy_guard(self, client, message) -> None:
            raw_price = getattr(message, "price", None)
            price_milli = int(raw_price) if isinstance(raw_price, (int, float)) else None
            price_cny = price_milli / 1000.0 if price_milli is not None else None
            uid_s = _safe_uid(message.uid)
            cached = self._adapter.lookup_user(uid_s)
            ev = LiveEvent(
                type="guard",
                room_id=str(client.room_id or self._adapter.status.room_id),
                user=LiveUser(
                    platform_user_id=uid_s,
                    display_name=str(message.username or "舰长"),
                    avatar_url=getattr(message, "face", None) or cached.get("avatar_url"),
                    medal_name=cached.get("medal_name"),
                    medal_level=cached.get("medal_level"),
                    guard_level=int(message.guard_level or 3),
                ),
                payload=LivePayload(
                    guard_level=int(message.guard_level or 3),
                    gift_count=int(message.num or 1),
                    paid=True,
                    price_cny=price_cny,
                    price_milli_yuan=price_milli,
                    raw_type="GUARD_BUY",
                ),
                source="blivedm_web",
                event_id=_ev_id("guard", message.uid, message.guard_level, message.start_time, message.num),
                occurred_at=int(message.start_time * 1000) if getattr(message, "start_time", 0) else int(time.time() * 1000),
            )
            self._adapter.spawn_task(self._adapter.emit_from_handler(ev))

        def _on_user_toast_v2(self, client, message) -> None:
            raw_price = getattr(message, "price", None)
            price_milli = int(raw_price) if isinstance(raw_price, (int, float)) else None
            price_cny = price_milli / 1000.0 if price_milli is not None else None
            uid_s = _safe_uid(message.uid)
            cached = self._adapter.lookup_user(uid_s)
            ev = LiveEvent(
                type="guard",
                room_id=str(client.room_id or self._adapter.status.room_id),
                user=LiveUser(
                    platform_user_id=uid_s,
                    display_name=str(message.username or "舰长"),
                    avatar_url=getattr(message, "face", None) or cached.get("avatar_url"),
                    medal_name=cached.get("medal_name"),
                    medal_level=cached.get("medal_level"),
                    guard_level=int(message.guard_level or 3),
                ),
                payload=LivePayload(
                    guard_level=int(message.guard_level or 3),
                    gift_count=int(message.num or 1),
                    paid=True,
                    price_cny=price_cny,
                    price_milli_yuan=price_milli,
                    guard_unit=str(getattr(message, "unit", "") or "") or None,
                    raw_type="USER_TOAST_MSG_V2",
                ),
                source="blivedm_web",
                event_id=_ev_id("guard", message.uid, message.guard_level, message.start_time, message.num),
                occurred_at=int(message.start_time * 1000) if getattr(message, "start_time", 0) else int(time.time() * 1000),
            )
            self._adapter.spawn_task(self._adapter.emit_from_handler(ev))

        def _on_super_chat(self, client, message) -> None:
            price = float(message.price) if getattr(message, "price", None) is not None else None
            uid_s = _safe_uid(message.uid)
            face = getattr(message, "face", None) or None
            m_name = getattr(message, "medal_name", None) or None
            m_lvl = getattr(message, "medal_level", None) or None
            self._adapter.remember_user(uid_s, face, m_name, m_lvl)
            ev = LiveEvent(
                type="super_chat",
                room_id=str(client.room_id or self._adapter.status.room_id),
                user=LiveUser(
                    platform_user_id=uid_s,
                    display_name=str(message.uname or "观众"),
                    avatar_url=face,
                    medal_name=m_name,
                    medal_level=m_lvl,
                    medal_room_id=str(getattr(message, "medal_room_id", "") or "") or None,
                    guard_level=getattr(message, "guard_level", None) or None,
                ),
                payload=LivePayload(
                    text=str(message.message or ""),
                    super_chat_text=str(message.message or ""),
                    paid=True if price is not None else None,
                    price_cny=price,
                    price_milli_yuan=int(round(price * 1000)) if price is not None else None,
                    raw_type="SUPER_CHAT_MESSAGE",
                ),
                source="blivedm_web",
                event_id=_ev_id("sc", message.id or "", message.uid, message.start_time),
                occurred_at=int(message.start_time * 1000) if getattr(message, "start_time", 0) else int(time.time() * 1000),
            )
            self._adapter.spawn_task(self._adapter.emit_from_handler(ev))

        def _on_interact_word_v2(self, client, message) -> None:
            msg_type = getattr(message, "msg_type", None)
            mapped = {1: "enter", 2: "follow", 3: "share"}.get(msg_type)
            if not mapped:
                return
            ev = LiveEvent(
                type=mapped,  # type: ignore[arg-type]
                room_id=str(client.room_id or self._adapter.status.room_id),
                user=LiveUser(
                    platform_user_id=_safe_uid(getattr(message, "uid", None)),
                    display_name=str(getattr(message, "username", "") or "观众"),
                ),
                payload=LivePayload(raw_type="INTERACT_WORD_V2"),
                source="blivedm_web",
                event_id=_ev_id(
                    "iw",
                    mapped,
                    getattr(message, "uid", ""),
                    getattr(message, "timestamp", "") or time.monotonic_ns(),
                    msg_type,
                ),
                occurred_at=int(time.time() * 1000),
            )
            self._adapter.spawn_task(self._adapter.emit_from_handler(ev))

        def _on_like_click(self, client, command: dict) -> None:
            data = command.get("data") or {}
            ev = LiveEvent(
                type="like",
                room_id=str(client.room_id or self._adapter.status.room_id),
                user=LiveUser(
                    platform_user_id=_safe_uid(data.get("uid")),
                    display_name=str(data.get("uname") or "观众"),
                ),
                payload=LivePayload(raw_type="LIKE_INFO_V3_CLICK"),
                source="blivedm_web",
                event_id=_ev_id("like", data.get("uid", ""), time.monotonic_ns()),
                occurred_at=int(time.time() * 1000),
            )
            self._adapter.spawn_task(self._adapter.emit_from_handler(ev))

        def _on_heartbeat(self, client, message) -> None:
            self._adapter.on_ws_connected()
            pop = getattr(message, "popularity", None)
            if isinstance(pop, int):
                self._adapter.status.online_count = pop

        def _on_live_status_change(self, client, command: dict) -> None:
            cmd = command.get("cmd", "")
            self._adapter.status.live_status = 1 if cmd == "LIVE" else 0
            self._adapter._emit_status()

        def _on_combo_send(self, client, command: dict) -> None:
            # SEND_GIFT already carries individual gift counts; ignore COMBO_SEND to avoid duplicate triggers.
            return

        def _on_entry_effect(self, client, command: dict) -> None:
            data = command.get("data") or {}
            uid = _safe_uid(data.get("uid"))
            priv = int(data.get("privilege_type") or 0) or None
            cw = str(data.get("copy_writing") or "")
            uname = "大航海成员"
            if "<%" in cw and "%>" in cw:
                uname = cw.split("<%", 1)[1].split("%>", 1)[0].strip() or uname
            cached = self._adapter.lookup_user(uid)
            ev = LiveEvent(
                type="enter",
                room_id=str(client.room_id or self._adapter.status.room_id),
                user=LiveUser(
                    platform_user_id=uid,
                    display_name=uname,
                    avatar_url=data.get("face") or cached.get("avatar_url"),
                    medal_name=cached.get("medal_name"),
                    medal_level=cached.get("medal_level"),
                    guard_level=priv,
                ),
                payload=LivePayload(raw_type="ENTRY_EFFECT"),
                source="blivedm_web",
                event_id=_ev_id("ee", uid, priv, time.monotonic_ns()),
                occurred_at=int(time.time() * 1000),
            )
            self._adapter.spawn_task(self._adapter.emit_from_handler(ev))

    _Handler._CMD_CALLBACK_DICT["ENTRY_EFFECT"] = _Handler._on_entry_effect  # type: ignore[assignment]
    _Handler._CMD_CALLBACK_DICT["LIKE_INFO_V3_CLICK"] = _Handler._on_like_click  # type: ignore[assignment]
    _Handler._CMD_CALLBACK_DICT["LIVE"] = _Handler._on_live_status_change  # type: ignore[assignment]
    _Handler._CMD_CALLBACK_DICT["PREPARING"] = _Handler._on_live_status_change  # type: ignore[assignment]
    _Handler._CMD_CALLBACK_DICT["COMBO_SEND"] = _Handler._on_combo_send  # type: ignore[assignment]
    return _Handler


async def fetch_active_guard_roster(room_id: int, ruid: int | None = None) -> list[dict[str, Any]]:
    """Fetch active Bilibili guard roster (best-effort, non-blocking fallback to [])."""
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=6)) as session:
            if not ruid:
                async with session.get(f"https://api.live.bilibili.com/room/v1/Room/room_init?id={room_id}") as r:
                    j = await r.json()
                    ruid = int((j.get("data") or {}).get("uid") or 0)
            if not ruid:
                return []
            url = f"https://api.live.bilibili.com/xlive/app-room/v2/guardTab/topList?roomid={room_id}&ruid={ruid}&page=1&page_size=29"
            async with session.get(url) as r:
                j = await r.json()
                data = j.get("data") or {}
                out: list[dict[str, Any]] = []
                for item in (data.get("top3") or []) + (data.get("list") or []):
                    uid = str(item.get("uid") or "").strip()
                    if uid:
                        out.append({
                            "uid": uid,
                            "display_name": str(item.get("username") or "舰长"),
                            "guard_level": int(item.get("guard_level") or 3),
                            "medal_level": int((item.get("medal_info") or {}).get("medal_level") or 0),
                            "face": str(item.get("face") or ""),
                        })
                return out
    except Exception:
        return []


_BlivedmBridgeHandler = _make_blivedm_handler_class()
