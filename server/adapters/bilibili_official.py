"""Bilibili Open Live Platform adapter using vendored MIT blivedm_pinned."""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Any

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


class BilibiliOfficialAdapter(LiveEventAdapter):
    """Official Bilibili Open Live adapter. Credentials stay strictly in data/secrets.json."""

    def __init__(self, on_event, on_status, store: LocalStore) -> None:
        super().__init__(on_event, on_status)
        self._store = store
        self._client: Any = None
        self._tasks: set[asyncio.Task[Any]] = set()
        self._manual_disconnect: bool = False
        self._last_status_emit_mono: float = 0.0
        self._status = ConnectionStatus(
            source="bilibili_official",
            capabilities=AdapterCapabilities(
                has_stable_uid=True,
                has_gift_id=True,
                has_exact_price=True,
                has_medal=True,
                has_guard=True,
                has_super_chat=True,
                requires_login=False,
                note="官方开放平台适配器：需自行申请开发者 access_key / access_secret / app_id 与主播身份码，凭证仅保存在本机 data/secrets.json。",
            ),
        )

    @property
    def status(self) -> ConnectionStatus:
        return self._status

    async def connect(self, config: dict) -> None:
        await self.disconnect()
        self._manual_disconnect = False
        s = self._store.get_secrets()
        ak = str(s.get("official_access_key") or "").strip()
        sk = str(s.get("official_access_secret") or "").strip()
        app_id_raw = str(s.get("official_app_id") or "").strip()
        auth_code = str(s.get("official_auth_code") or "").strip()

        if not (ak and sk and app_id_raw.isdigit() and auth_code):
            self._status.state = "error"
            self._status.last_error = "请先在「设置 → 官方开放平台」填写 access_key、access_secret、数字 app_id 与主播身份码。"
            self._emit_status()
            return

        self._status.state = "connecting"
        self._status.last_error = None
        self._emit_status()
        try:
            from server.vendor.blivedm_pinned import blivedm  # noqa: PLC0415

            self._client = blivedm.OpenLiveClient(
                access_key_id=ak,
                access_key_secret=sk,
                app_id=int(app_id_raw),
                room_owner_auth_code=auth_code,
            )
            self._client.set_handler(_OfficialBridgeHandler(self))
            self._client.set_reconnect_policy(blivedm.utils.make_linear_retry_policy(2, 2, 10))
            ok = await self._client.init_room()
            if not ok:
                await self.disconnect()
                self._status.state = "error"
                self._status.last_error = "官方开放平台鉴权失败，请检查 access_key / access_secret / app_id / 主播身份码是否正确或已过期。"
                self._emit_status()
                return
            self._client._need_init_room = False
            self._client.start()
            self._status.room_id = str(self._client.room_id or "official")
            self._status.state = "connected"
            self._emit_status()
        except Exception as exc:
            logger.exception("BilibiliOfficialAdapter connect failed")
            await self.disconnect()
            self._status.state = "error"
            self._status.last_error = f"官方开放平台连接失败：{exc}"
            self._emit_status()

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
                    logger.warning("BilibiliOfficialAdapter background task failed: %s", exc)

        task.add_done_callback(_done)

    def on_unexpected_stop(self, exc: Exception | None) -> None:
        if self._manual_disconnect:
            return
        self._status.state = "error"
        self._status.last_error = f"官方开放平台连接意外中断：{exc or '连接已关闭'}"
        self._emit_status()

    async def emit_from_handler(self, event: LiveEvent) -> None:
        self._status.event_count += 1
        self._status.last_event_at = event.occurred_at
        now_m = time.monotonic()
        if now_m - self._last_status_emit_mono >= 1.5:
            self._last_status_emit_mono = now_m
            self._emit_status()
        await self._on_event(event)


def _make_official_handler_class():
    try:
        from server.vendor.blivedm_pinned.blivedm import handlers
    except Exception:
        return object

    class _Handler(handlers.BaseHandler):
        def __init__(self, adapter: BilibiliOfficialAdapter) -> None:
            self._adapter = adapter

        def on_client_stopped(self, client, exception) -> None:
            self._adapter.on_unexpected_stop(exception)

        def _on_open_live_danmaku(self, client, message) -> None:
            ev = LiveEvent(
                type="danmaku",
                room_id=str(message.room_id),
                user=LiveUser(
                    platform_user_id=None,
                    open_id=str(message.open_id or "") or None,
                    display_name=str(message.uname or "观众"),
                    avatar_url=str(message.uface or "") or None,
                    medal_name=str(message.fans_medal_name or "") or None,
                    medal_level=int(message.fans_medal_level or 0) or None,
                    guard_level=int(message.guard_level or 0) or None,
                ),
                payload=LivePayload(text=str(message.msg or ""), raw_type="LIVE_OPEN_PLATFORM_DM"),
                source="bilibili_official",
                event_id=str(message.msg_id or f"ol-dm-{time.monotonic_ns()}"),
                occurred_at=int(message.timestamp * 1000) if message.timestamp else int(time.time() * 1000),
            )
            self._adapter.spawn_task(self._adapter.emit_from_handler(ev))

        def _on_open_live_enter_room(self, client, message) -> None:
            ev = LiveEvent(
                type="enter",
                room_id=str(message.room_id),
                user=LiveUser(
                    open_id=str(getattr(message, "open_id", "") or "") or None,
                    display_name=str(message.uname or "观众"),
                    avatar_url=str(message.uface or "") or None,
                ),
                payload=LivePayload(raw_type="LIVE_OPEN_PLATFORM_LIVE_ROOM_ENTER"),
                source="bilibili_official",
                event_id=str(message.msg_id or f"ol-enter-{time.monotonic_ns()}"),
                occurred_at=int(message.timestamp * 1000) if message.timestamp else int(time.time() * 1000),
            )
            self._adapter.spawn_task(self._adapter.emit_from_handler(ev))

        def _on_open_live_start_live(self, client, message) -> None:
            ev = LiveEvent(
                type="live_start",
                room_id=str(message.room_id),
                user=LiveUser(display_name="system"),
                payload=LivePayload(room_title=str(getattr(message, "title", "") or "") or None, raw_type="LIVE_OPEN_PLATFORM_LIVE_START"),
                source="bilibili_official",
                event_id=str(message.msg_id or f"ol-start-{time.monotonic_ns()}"),
                occurred_at=int(message.timestamp * 1000) if message.timestamp else int(time.time() * 1000),
            )
            self._adapter.spawn_task(self._adapter.emit_from_handler(ev))

        def _on_open_live_end_live(self, client, message) -> None:
            ev = LiveEvent(
                type="live_end",
                room_id=str(message.room_id),
                user=LiveUser(display_name="system"),
                payload=LivePayload(room_title=str(getattr(message, "title", "") or "") or None, raw_type="LIVE_OPEN_PLATFORM_LIVE_END"),
                source="bilibili_official",
                event_id=str(message.msg_id or f"ol-end-{time.monotonic_ns()}"),
                occurred_at=int(message.timestamp * 1000) if message.timestamp else int(time.time() * 1000),
            )
            self._adapter.spawn_task(self._adapter.emit_from_handler(ev))

        def _on_open_live_gift(self, client, message) -> None:
            paid = bool(getattr(message, "paid", False))
            raw_price = getattr(message, "r_price", 0) or getattr(message, "price", 0) or 0
            price_milli = int(raw_price) * int(message.gift_num or 1) if paid else 0
            ev = LiveEvent(
                type="gift",
                room_id=str(message.room_id),
                user=LiveUser(
                    open_id=str(message.open_id or "") or None,
                    display_name=str(message.uname or "观众"),
                    avatar_url=str(message.uface or "") or None,
                    medal_name=str(message.fans_medal_name or "") or None,
                    medal_level=int(message.fans_medal_level or 0) or None,
                    guard_level=int(message.guard_level or 0) or None,
                ),
                payload=LivePayload(
                    gift_id=int(message.gift_id) if message.gift_id else None,
                    gift_name=str(message.gift_name or "礼物"),
                    gift_count=int(message.gift_num or 1),
                    paid=paid,
                    price_cny=price_milli / 1000.0 if paid else 0.0,
                    price_milli_yuan=price_milli,
                    raw_type="LIVE_OPEN_PLATFORM_SEND_GIFT",
                ),
                source="bilibili_official",
                event_id=str(message.msg_id or f"ol-gift-{time.monotonic_ns()}"),
                occurred_at=int(message.timestamp * 1000) if message.timestamp else int(time.time() * 1000),
            )
            self._adapter.spawn_task(self._adapter.emit_from_handler(ev))

        def _on_open_live_enter_room(self, client, message) -> None:
            ev = LiveEvent(
                type="enter",
                room_id=str(message.room_id),
                user=LiveUser(
                    open_id=str(getattr(message, "open_id", "") or "") or None,
                    display_name=str(message.uname or "观众"),
                    avatar_url=str(message.uface or "") or None,
                ),
                payload=LivePayload(raw_type="LIVE_OPEN_PLATFORM_LIVE_ROOM_ENTER"),
                source="bilibili_official",
                event_id=str(message.msg_id or f"ol-enter-{time.monotonic_ns()}"),
                occurred_at=int(message.timestamp * 1000) if message.timestamp else int(time.time() * 1000),
            )
            self._adapter.spawn_task(self._adapter.emit_from_handler(ev))

        def _on_open_live_start_live(self, client, message) -> None:
            ev = LiveEvent(
                type="live_start",
                room_id=str(message.room_id),
                user=LiveUser(display_name="system"),
                payload=LivePayload(room_title=str(getattr(message, "title", "") or "") or None, raw_type="LIVE_OPEN_PLATFORM_LIVE_START"),
                source="bilibili_official",
                event_id=str(message.msg_id or f"ol-start-{time.monotonic_ns()}"),
                occurred_at=int(message.timestamp * 1000) if message.timestamp else int(time.time() * 1000),
            )
            self._adapter.spawn_task(self._adapter.emit_from_handler(ev))

        def _on_open_live_end_live(self, client, message) -> None:
            ev = LiveEvent(
                type="live_end",
                room_id=str(message.room_id),
                user=LiveUser(display_name="system"),
                payload=LivePayload(room_title=str(getattr(message, "title", "") or "") or None, raw_type="LIVE_OPEN_PLATFORM_LIVE_END"),
                source="bilibili_official",
                event_id=str(message.msg_id or f"ol-end-{time.monotonic_ns()}"),
                occurred_at=int(message.timestamp * 1000) if message.timestamp else int(time.time() * 1000),
            )
            self._adapter.spawn_task(self._adapter.emit_from_handler(ev))


    return _Handler


_OfficialBridgeHandler = _make_official_handler_class()
