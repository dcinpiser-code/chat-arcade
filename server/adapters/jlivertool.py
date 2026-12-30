"""JLiverTool WebSocket adapter (compatible with JLiverTool 3.0+ plugin WS server)."""

from __future__ import annotations

import asyncio
import hashlib
import logging
import time
from typing import Any

import aiohttp

from ..core.models import (
    AdapterCapabilities,
    ConnectionStatus,
    LiveEvent,
    LivePayload,
    LiveUser,
)
from .base import LiveEventAdapter

logger = logging.getLogger(__name__)


def _fallback_event_id(evt_type: str, data: dict[str, Any]) -> str:
    ts = data.get("timestamp")
    nonce = "" if ts not in (None, "", 0) else f"|{time.monotonic_ns()}"
    raw = f"{evt_type}|{data.get('uid','')}|{ts or ''}|{data.get('msg','')}|{data.get('gift_name','')}|{data.get('num','')}|{data.get('message','')}{nonce}"
    return hashlib.sha1(raw.encode("utf-8", errors="ignore")).hexdigest()[:24]


def map_jlivertool_event(envelope: dict[str, Any], room_id: str) -> LiveEvent | None:
    """Pure mapping function for easy unit testing."""
    evt_type = envelope.get("type")
    if not evt_type:
        return None
    data = envelope.get("data") or {}
    ts_sec = data.get("timestamp")
    occurred_at = int(ts_sec * 1000) if isinstance(ts_sec, (int, float)) else int(time.time() * 1000)
    uid = str(data["uid"]) if data.get("uid") not in (None, "", 0, "0") else None
    uname = str(data.get("uname") or "未知观众")

    user = LiveUser(
        platform_user_id=uid,
        display_name=uname,
        medal_name=data.get("medal_name"),
        medal_level=data.get("medal_level"),
        medal_room_id=str(data["medal_room_id"]) if data.get("medal_room_id") else None,
        guard_level=data.get("guard_level"),
    )

    if evt_type == "NewDanmu":
        return LiveEvent(
            type="danmaku",
            room_id=room_id,
            user=user,
            payload=LivePayload(text=str(data.get("msg") or ""), raw_type=evt_type),
            source="jlivertool",
            event_id=_fallback_event_id(evt_type, data),
            occurred_at=occurred_at,
        )
    if evt_type == "NewGift":
        coin_type = data.get("coin_type")
        paid = True if coin_type == "gold" else (False if coin_type == "silver" else None)
        price_milli = data.get("price_milli_yuan")
        price_cny = data.get("price_cny")
        if price_cny is None and isinstance(price_milli, (int, float)):
            price_cny = price_milli / 1000.0
        elif price_cny is None and paid is True and data.get("price") is not None:
            price_cny = float(data["price"])
        if price_milli is None and price_cny is not None:
            price_milli = int(round(float(price_cny) * 1000))
        return LiveEvent(
            type="gift",
            room_id=room_id,
            user=user,
            payload=LivePayload(
                gift_id=None,  # JLiverTool does not expose gift_id in current API
                gift_name=str(data.get("gift_name") or "礼物"),
                gift_count=int(data.get("num") or 1),
                paid=paid,
                price_cny=float(price_cny) if price_cny is not None else None,
                price_milli_yuan=int(price_milli) if isinstance(price_milli, int) else None,
                raw_type=evt_type,
            ),
            source="jlivertool",
            event_id=_fallback_event_id(evt_type, data),
            occurred_at=occurred_at,
        )
    if evt_type == "NewGuard":
        price_milli = data.get("price_milli_yuan")
        price_cny = data.get("price_cny")
        if price_cny is None and isinstance(price_milli, (int, float)):
            price_cny = price_milli / 1000.0
        if price_milli is None and price_cny is not None:
            price_milli = int(round(float(price_cny) * 1000))
        return LiveEvent(
            type="guard",
            room_id=room_id,
            user=user,
            payload=LivePayload(
                guard_level=data.get("guard_level"),
                gift_count=int(data.get("num") or 1),
                paid=True,
                price_cny=float(price_cny) if price_cny is not None else None,
                price_milli_yuan=int(price_milli) if isinstance(price_milli, int) else None,
                raw_type=evt_type,
            ),
            source="jlivertool",
            event_id=_fallback_event_id(evt_type, data),
            occurred_at=occurred_at,
        )
    if evt_type == "NewSuperChat":
        msg = str(data.get("message") or "")
        price = float(data["price"]) if data.get("price") is not None else None
        return LiveEvent(
            type="super_chat",
            room_id=room_id,
            user=user,
            payload=LivePayload(
                text=msg,
                super_chat_text=msg,
                paid=True if price is not None else None,
                price_cny=price,
                price_milli_yuan=int(round(price * 1000)) if price is not None else None,
                raw_type=evt_type,
            ),
            source="jlivertool",
            event_id=_fallback_event_id(evt_type, data),
            occurred_at=occurred_at,
        )
    if evt_type == "NewInteract":
        mtype = data.get("msg_type")
        mapped = {1: "enter", 2: "follow", 3: "share"}.get(mtype)
        if not mapped:
            return None
        return LiveEvent(
            type=mapped,  # type: ignore[arg-type]
            room_id=room_id,
            user=user,
            payload=LivePayload(raw_type=evt_type),
            source="jlivertool",
            event_id=_fallback_event_id(evt_type, data),
            occurred_at=occurred_at,
        )
    if evt_type == "UpdateRoom":
        rid = str(data.get("room_id") or room_id)
        return LiveEvent(
            type="room_update",
            room_id=rid,
            user=LiveUser(display_name="system"),
            payload=LivePayload(
                room_title=data.get("title"),
                live_status=data.get("live_status"),
                raw_type=evt_type,
            ),
            source="jlivertool",
            event_id=_fallback_event_id(evt_type, data),
            occurred_at=occurred_at,
        )
    if evt_type == "UpdateOnline":
        return LiveEvent(
            type="online_update",
            room_id=room_id,
            user=LiveUser(display_name="system"),
            payload=LivePayload(online_count=data.get("count"), raw_type=evt_type),
            source="jlivertool",
            event_id=_fallback_event_id(evt_type, data),
            occurred_at=occurred_at,
        )
    if evt_type == "LiveStart":
        return LiveEvent(
            type="live_start",
            room_id=room_id,
            user=LiveUser(display_name="system"),
            payload=LivePayload(raw_type=evt_type),
            source="jlivertool",
            event_id=_fallback_event_id(evt_type, data),
            occurred_at=occurred_at,
        )
    if evt_type == "LiveEnd":
        return LiveEvent(
            type="live_end",
            room_id=room_id,
            user=LiveUser(display_name="system"),
            payload=LivePayload(raw_type=evt_type),
            source="jlivertool",
            event_id=_fallback_event_id(evt_type, data),
            occurred_at=occurred_at,
        )
    return None


class JLiverToolAdapter(LiveEventAdapter):
    def __init__(self, on_event, on_status) -> None:
        super().__init__(on_event, on_status)
        self._status = ConnectionStatus(
            source="jlivertool",
            capabilities=AdapterCapabilities(
                has_stable_uid=True,
                has_gift_id=False,
                has_exact_price=True,
                has_medal=True,
                has_guard=True,
                has_super_chat=True,
                note="复用 JLiverTool（ws://127.0.0.1:8081）。注意：该协议不含 gift_id，按礼物名称匹配。",
            ),
        )
        self._task: asyncio.Task[None] | None = None
        self._stop_event = asyncio.Event()
        self._ws_url = "ws://127.0.0.1:8081"
        self._last_status_emit_mono: float = 0.0

    @property
    def status(self) -> ConnectionStatus:
        return self._status

    async def connect(self, config: dict) -> None:
        await self.disconnect()
        self._ws_url = str(config.get("jlivertool_ws_url") or "ws://127.0.0.1:8081").strip()
        from urllib.parse import urlparse
        parsed = urlparse(self._ws_url)
        if parsed.scheme not in ("ws", "wss") or parsed.hostname not in ("127.0.0.1", "localhost", "::1"):
            self._status.state = "error"
            self._status.last_error = "为保证安全，仅允许连接本机 127.0.0.1 / localhost 的 JLiverTool WebSocket。"
            self._emit_status()
            return
        self._stop_event.clear()
        self._status.state = "connecting"
        self._status.last_error = None
        self._emit_status()
        self._task = asyncio.create_task(self._run_loop())

    async def disconnect(self) -> None:
        self._stop_event.set()
        if self._task and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        self._task = None
        self._status.state = "disconnected"
        self._emit_status()

    async def _run_loop(self) -> None:
        backoff = 0.5
        while not self._stop_event.is_set():
            try:
                async with aiohttp.ClientSession() as session:
                    async with session.ws_connect(self._ws_url, heartbeat=25, timeout=8) as ws:
                        self._status.state = "connected"
                        self._status.last_error = None
                        self._emit_status()
                        backoff = 0.5
                        async for msg in ws:
                            if self._stop_event.is_set():
                                break
                            if msg.type != aiohttp.WSMsgType.TEXT:
                                continue
                            try:
                                payload = msg.json()
                            except Exception:
                                continue
                            if payload.get("type") != "Event":
                                continue
                            inner = payload.get("Event")
                            if not isinstance(inner, dict):
                                continue
                            event = map_jlivertool_event(inner, self._status.room_id or "jlivertool")
                            if event is None:
                                continue
                            if event.type == "room_update":
                                self._status.room_id = event.room_id
                                if event.payload.room_title is not None:
                                    self._status.room_title = event.payload.room_title
                                if event.payload.live_status is not None:
                                    self._status.live_status = event.payload.live_status
                            elif event.type == "online_update":
                                self._status.online_count = event.payload.online_count
                            self._status.event_count += 1
                            self._status.last_event_at = event.occurred_at
                            now_m = time.monotonic()
                            if event.type == "room_update" or now_m - self._last_status_emit_mono >= 1.5:
                                self._last_status_emit_mono = now_m
                                self._emit_status()
                            await self._on_event(event)
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                self._status.state = "error"
                self._status.last_error = f"无法连接 JLiverTool ({self._ws_url})：{exc}"
                self._emit_status()
                try:
                    await asyncio.wait_for(self._stop_event.wait(), timeout=backoff)
                except asyncio.TimeoutError:
                    pass
                backoff = min(backoff * 1.8, 5.0)
