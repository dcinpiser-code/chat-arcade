"""VTube Studio Public API WebSocket client (loopback-only)."""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Any
import uuid

import aiohttp

from ..core.storage import LocalStore

logger = logging.getLogger(__name__)


def _validate_loopback(url: str) -> str:
    from urllib.parse import urlparse
    clean = (url or "ws://127.0.0.1:8001").strip()
    parsed = urlparse(clean)
    if parsed.scheme not in ("ws", "wss") or parsed.hostname not in ("127.0.0.1", "localhost", "::1"):
        raise ValueError("安全限制：仅允许连接本机 127.0.0.1 / localhost 的 VTube Studio API")
    return clean


class VtsController:
    def __init__(self, store: LocalStore) -> None:
        self._store = store
        self._last_trigger_at: dict[str, float] = {}

    async def _rpc(self, ws: aiohttp.ClientWebSocketResponse, msg_type: str, data: dict[str, Any] | None = None) -> dict[str, Any]:
        req_id = uuid.uuid4().hex[:12]
        await ws.send_json(
            {
                "apiName": "VTubeStudioPublicAPI",
                "apiVersion": "1.0",
                "requestID": req_id,
                "messageType": msg_type,
                "data": data or {},
            }
        )
        while True:
            resp = await asyncio.wait_for(ws.receive_json(), timeout=5.0)
            if resp.get("requestID") == req_id:
                if resp.get("messageType") == "APIError":
                    err = (resp.get("data") or {}).get("message") or "VTube Studio API 错误"
                    raise RuntimeError(err)
                return resp.get("data") or {}

    async def _authenticate(self, ws: aiohttp.ClientWebSocketResponse) -> None:
        token = str(self._store.get_secrets().get("vts_auth_token") or "")
        if not token:
            raise ValueError("尚未授权 VTube Studio，请先点击「请求 VTS 授权」并在 VTS 弹窗中点击允许")
        res = await self._rpc(
            ws,
            "AuthenticationRequest",
            {"pluginName": "Chat Arcade", "pluginDeveloper": "Chat Arcade", "authenticationToken": token},
        )
        if not res.get("authenticated"):
            raise ValueError("VTube Studio 授权令牌已失效，请重新授权")

    async def request_auth(self) -> list[dict[str, Any]]:
        url = _validate_loopback(str(self._store.get_settings().get("vts_ws_url") or "ws://127.0.0.1:8001"))
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=20)) as session:
                async with session.ws_connect(url) as ws:
                    tok_res = await self._rpc(
                        ws,
                        "AuthenticationTokenRequest",
                        {"pluginName": "Chat Arcade", "pluginDeveloper": "Chat Arcade"},
                    )
                    token = str(tok_res.get("authenticationToken") or "")
                    if not token:
                        raise RuntimeError("未获取到 VTS 授权令牌")
                    self._store.update_secrets({"vts_auth_token": token})
                    await self._authenticate(ws)
                    hk = await self._rpc(ws, "HotkeysInCurrentModelRequest")
                    return hk.get("availableHotkeys") or []
        except ValueError:
            raise
        except Exception as exc:
            raise RuntimeError(f"无法连接 VTube Studio ({url})：{exc}") from exc

    async def fetch_hotkeys(self) -> list[dict[str, Any]]:
        url = _validate_loopback(str(self._store.get_settings().get("vts_ws_url") or "ws://127.0.0.1:8001"))
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=5)) as session:
                async with session.ws_connect(url) as ws:
                    await self._authenticate(ws)
                    hk = await self._rpc(ws, "HotkeysInCurrentModelRequest")
                    return hk.get("availableHotkeys") or []
        except ValueError:
            raise
        except Exception as exc:
            raise RuntimeError(f"无法连接 VTube Studio ({url})：{exc}") from exc

    async def trigger_hotkey(self, hotkey_id: str) -> None:
        if not hotkey_id:
            return
        now = time.monotonic()
        if now - self._last_trigger_at.get(hotkey_id, 0.0) < 1.5:
            return
        self._last_trigger_at[hotkey_id] = now

        url = _validate_loopback(str(self._store.get_settings().get("vts_ws_url") or "ws://127.0.0.1:8001"))
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=4)) as session:
            async with session.ws_connect(url) as ws:
                await self._authenticate(ws)
                await self._rpc(ws, "HotkeyTriggerRequest", {"hotkeyID": hotkey_id})

    async def trigger_for_event(self, event_kind: str) -> None:
        if not self._store.get_secrets().get("vts_auth_token"):
            return
        bindings = self._store.get_settings().get("vts_bindings") or {}
        hotkey_id = str(bindings.get(event_kind) or "").strip()
        if not hotkey_id:
            return
        try:
            await self.trigger_hotkey(hotkey_id)
        except Exception as exc:
            logger.debug("VTS hotkey trigger skipped (%s): %s", event_kind, exc)
