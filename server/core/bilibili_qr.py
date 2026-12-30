"""Optional official Bilibili web QR-code login helper (cookies stay strictly local)."""

from __future__ import annotations

import base64
import io
import time
from typing import Any
from urllib.parse import parse_qs, urlparse

import aiohttp

from .storage import LocalStore

QR_GENERATE_URL = "https://passport.bilibili.com/x/passport-login/web/qrcode/generate"
QR_POLL_URL = "https://passport.bilibili.com/x/passport-login/web/qrcode/poll"
NAV_URL = "https://api.bilibili.com/x/web-interface/nav"

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Referer": "https://live.bilibili.com/",
}


def _render_qr_data_url(text: str) -> str:
    import qrcode  # noqa: PLC0415

    img = qrcode.make(text)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/png;base64,{b64}"


class BilibiliQRLoginManager:
    def __init__(self, store: LocalStore) -> None:
        self._store = store
        self._qrcode_key: str | None = None
        self._created_at: float = 0.0

    async def generate(self) -> dict[str, Any]:
        async with aiohttp.ClientSession(headers=_HEADERS) as session:
            async with session.get(QR_GENERATE_URL, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                data = await resp.json()
        if data.get("code") != 0 or not data.get("data", {}).get("qrcode_key"):
            raise RuntimeError(data.get("message") or "获取 B 站登录二维码失败")
        url = data["data"]["url"]
        key = data["data"]["qrcode_key"]
        self._qrcode_key = key
        self._created_at = time.time()
        return {
            "qrcode_key": key,
            "image_data_url": _render_qr_data_url(url),
            "expires_in": 180,
        }

    async def poll(self) -> dict[str, Any]:
        if not self._qrcode_key:
            return {"status": "idle", "message": "请先生成二维码"}
        if time.time() - self._created_at > 180:
            self._qrcode_key = None
            return {"status": "expired", "message": "二维码已过期，请重新生成"}

        async with aiohttp.ClientSession(headers=_HEADERS) as session:
            async with session.get(
                QR_POLL_URL,
                params={"qrcode_key": self._qrcode_key},
                timeout=aiohttp.ClientTimeout(total=10),
            ) as resp:
                payload = await resp.json()
                cookies = {k: v.value for k, v in resp.cookies.items()}

        if payload.get("code") != 0:
            return {"status": "error", "message": payload.get("message") or "查询扫码状态失败"}

        inner = payload.get("data") or {}
        code = inner.get("code")
        if code == 86101:
            return {"status": "pending", "message": "等待手机 B 站扫码…"}
        if code == 86090:
            return {"status": "scanned", "message": "已扫码，请在手机上点击确认登录"}
        if code == 86038:
            self._qrcode_key = None
            return {"status": "expired", "message": "二维码已失效，请重新生成"}
        if code != 0:
            return {"status": "error", "message": inner.get("message") or f"未知状态 ({code})"}

        # Extract cookie parameters from redirect url as fallback
        redirect_url = inner.get("url") or ""
        if redirect_url:
            qs = parse_qs(urlparse(redirect_url).query)
            for name in ("SESSDATA", "bili_jct", "DedeUserID", "DedeUserID__ckMd5"):
                if name not in cookies and name in qs and qs[name]:
                    cookies[name] = qs[name][0]

        sessdata = cookies.get("SESSDATA")
        if not sessdata:
            return {"status": "error", "message": "登录响应中未包含会话凭据，请重试"}

        account_name = await self._fetch_account_name(cookies)
        self._store.update_secrets(
            {
                "sessdata": sessdata,
                "bili_jct": cookies.get("bili_jct", ""),
                "dedeuserid": cookies.get("DedeUserID", ""),
                "dedeuserid_ckmd5": cookies.get("DedeUserID__ckMd5", ""),
                "account_name": account_name or "已登录账号",
            }
        )
        self._qrcode_key = None
        return {"status": "confirmed", "account_name": account_name or "已登录账号", "message": "登录成功！"}

    async def _fetch_account_name(self, cookies: dict[str, str]) -> str | None:
        try:
            async with aiohttp.ClientSession(headers=_HEADERS, cookies=cookies) as session:
                async with session.get(NAV_URL, timeout=aiohttp.ClientTimeout(total=8)) as resp:
                    j = await resp.json()
                    if j.get("code") == 0:
                        return j.get("data", {}).get("uname")
        except Exception:
            pass
        return None
