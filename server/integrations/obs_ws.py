"""OBS Studio WebSocket v5 native client (loopback-only)."""

from __future__ import annotations

import asyncio
import base64
import hashlib
import json
from typing import Any
import uuid

import aiohttp

from ..core.storage import LocalStore

SOURCE_PRESETS: dict[str, dict[str, Any]] = {
    "overlay": {"name": "ChatArcade-总控画面", "path": "/overlay", "width": 1920, "height": 1080, "reroute_audio": True},
    "chat": {"name": "ChatArcade-弹幕浮层", "path": "/overlay/chat", "width": 440, "height": 840, "reroute_audio": False},
    "songs": {"name": "ChatArcade-歌回点歌", "path": "/overlay/songs", "width": 560, "height": 440, "reroute_audio": False},
    "marshmallow": {"name": "ChatArcade-棉花糖朗读", "path": "/overlay/marshmallow", "width": 640, "height": 380, "reroute_audio": False},
    "gifts": {"name": "ChatArcade-礼物特效", "path": "/overlay/gifts", "width": 780, "height": 220, "reroute_audio": True},
    "avatars": {"name": "ChatArcade-底部小人乐园", "path": "/overlay/game/avatars", "width": 1920, "height": 240, "reroute_audio": False},
    "floral": {"name": "ChatArcade-永生花相框", "path": "/overlay/floral", "width": 1080, "height": 760, "reroute_audio": False},
    "celebration": {"name": "ChatArcade-节日庆典舞台", "path": "/overlay/celebration", "width": 720, "height": 560, "reroute_audio": False},
    "atmosphere": {"name": "ChatArcade-全屏雪花氛围", "path": "/overlay/atmosphere", "width": 1920, "height": 1080, "reroute_audio": False},
    "goal": {"name": "ChatArcade-直播目标进度条", "path": "/overlay/goal", "width": 560, "height": 180, "reroute_audio": False},
    "timer": {"name": "ChatArcade-倒计时与挂机", "path": "/overlay/timer", "width": 460, "height": 240, "reroute_audio": False},
}


def compute_obs_auth(password: str, salt: str, challenge: str) -> str:
    """Standard OBS WebSocket v5 SHA-256 challenge-response authentication."""
    secret = base64.b64encode(hashlib.sha256((password + salt).encode("utf-8")).digest()).decode("ascii")
    return base64.b64encode(hashlib.sha256((secret + challenge).encode("utf-8")).digest()).decode("ascii")


def _validate_loopback(url: str) -> str:
    from urllib.parse import urlparse
    clean = (url or "ws://127.0.0.1:4455").strip()
    parsed = urlparse(clean)
    if parsed.scheme not in ("ws", "wss") or parsed.hostname not in ("127.0.0.1", "localhost", "::1"):
        raise ValueError("安全限制：仅允许连接本机 127.0.0.1 / localhost 的 OBS WebSocket")
    return clean


class ObsWsController:
    def __init__(self, store: LocalStore) -> None:
        self._store = store

    async def _request(self, req_type: str, req_data: dict[str, Any] | None = None) -> dict[str, Any]:
        settings = self._store.get_settings()
        secrets = self._store.get_secrets()
        url = _validate_loopback(str(settings.get("obs_ws_url") or "ws://127.0.0.1:4455"))
        password = str(secrets.get("obs_ws_password") or "")

        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=5)) as session:
                async with session.ws_connect(url) as ws:
                    hello = await asyncio.wait_for(ws.receive_json(), timeout=5.0)
                    if hello.get("op") != 0:
                        raise RuntimeError("OBS WebSocket 握手协议异常")
                    auth_info = (hello.get("d") or {}).get("authentication")
                    identify_d: dict[str, Any] = {"rpcVersion": 1}
                    if auth_info:
                        if not password:
                            raise ValueError("OBS 已开启密码验证，请先填写 OBS WebSocket 密码")
                        identify_d["authentication"] = compute_obs_auth(
                            password, auth_info["salt"], auth_info["challenge"]
                        )
                    await ws.send_json({"op": 1, "d": identify_d})
                    identified = await asyncio.wait_for(ws.receive_json(), timeout=5.0)
                    if identified.get("op") != 2:
                        raise ValueError("OBS WebSocket 鉴权失败，请检查密码")

                    req_id = uuid.uuid4().hex[:12]
                    await ws.send_json(
                        {
                            "op": 6,
                            "d": {
                                "requestType": req_type,
                                "requestId": req_id,
                                "requestData": req_data or {},
                            },
                        }
                    )
                    while True:
                        msg = await asyncio.wait_for(ws.receive_json(), timeout=5.0)
                        if msg.get("op") == 7 and (msg.get("d") or {}).get("requestId") == req_id:
                            d = msg["d"]
                            status = d.get("requestStatus") or {}
                            if not status.get("result"):
                                raise RuntimeError(status.get("comment") or f"OBS 请求失败 ({status.get('code')})")
                            return d.get("responseData") or {}
        except ValueError:
            raise
        except Exception as exc:
            raise RuntimeError(f"无法连接 OBS WebSocket ({url})：{exc}") from exc

    async def get_status_and_scenes(self) -> dict[str, Any]:
        ver = await self._request("GetVersion")
        sc = await self._request("GetSceneList")
        scenes = [s.get("sceneName") for s in (sc.get("scenes") or []) if s.get("sceneName")]
        return {
            "connected": True,
            "obs_version": ver.get("obsVersion", ""),
            "ws_version": ver.get("obsWebSocketVersion", ""),
            "current_scene": sc.get("currentProgramSceneName", ""),
            "scenes": scenes,
        }

    async def set_scene(self, scene_name: str) -> dict[str, Any]:
        await self._request("SetCurrentProgramScene", {"sceneName": scene_name})
        return {"current_scene": scene_name}

    async def install_browser_sources(
        self, scene_name: str, base_url: str, preset_keys: list[str]
    ) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []
        base = base_url.rstrip("/")
        for key in preset_keys:
            spec = SOURCE_PRESETS.get(key)
            if not spec:
                continue
            input_name = spec["name"]
            input_settings = {
                "url": f"{base}{spec['path']}",
                "width": spec["width"],
                "height": spec["height"],
                "css": "",
                "reroute_audio": bool(spec.get("reroute_audio", False)),
                "shutdown": False,
            }
            try:
                await self._request(
                    "CreateInput",
                    {
                        "sceneName": scene_name,
                        "inputName": input_name,
                        "inputKind": "browser_source",
                        "inputSettings": input_settings,
                        "sceneItemEnabled": True,
                    },
                )
                results.append({"key": key, "name": input_name, "action": "created"})
            except RuntimeError:
                # If source already exists, update its URL/dimensions and ensure it is in the target scene
                await self._request(
                    "SetInputSettings",
                    {"inputName": input_name, "inputSettings": input_settings, "overlay": True},
                )
                try:
                    await self._request(
                        "CreateSceneItem",
                        {"sceneName": scene_name, "sourceName": input_name, "sceneItemEnabled": True},
                    )
                except RuntimeError:
                    pass
                results.append({"key": key, "name": input_name, "action": "updated"})
        return results
