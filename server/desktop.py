"""Native Windows desktop shell for Chat Arcade (pywebview + pystray + Win32 hotkeys)."""

from __future__ import annotations

import asyncio
import ctypes
from ctypes import wintypes
import logging
from pathlib import Path
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from typing import Any

from aiohttp import web

logger = logging.getLogger(__name__)

_WINDOW: Any = None
_TRAY: Any = None
_QUITTING = False
_LOOP: asyncio.AbstractEventLoop | None = None
_RUNNER: web.AppRunner | None = None
_HOTKEY_THREAD_STOP = False
_APP_URL = "http://127.0.0.1:17888"


def is_desktop_active() -> bool:
    return _WINDOW is not None


def activate_window() -> bool:
    """Restore and focus the native desktop window (used by tray & single-instance)."""
    if _WINDOW is None:
        return False
    try:
        _WINDOW.show()
        _WINDOW.restore()
        return True
    except Exception as exc:
        logger.debug("activate_window failed: %s", exc)
        return False


def quit_app() -> None:
    """Cleanly shut down tray, hotkeys, webview window, and aiohttp server."""
    global _QUITTING, _HOTKEY_THREAD_STOP
    _QUITTING = True
    _HOTKEY_THREAD_STOP = True
    if _TRAY is not None:
        try:
            _TRAY.stop()
        except Exception:
            pass
    if _WINDOW is not None:
        try:
            _WINDOW.destroy()
        except Exception:
            pass
    if _LOOP is not None and _LOOP.is_running():
        try:
            _LOOP.call_soon_threadsafe(_LOOP.stop)
        except Exception:
            pass


def _apply_win32_window_polish(title: str, icon_path: Path | None) -> None:
    """Set dark titlebar and app icon on the WebView2 Win32 window."""
    if sys.platform != "win32":
        return
    try:
        user32 = ctypes.windll.user32
        dwmapi = ctypes.windll.dwmapi
        hwnd = None
        for _ in range(25):
            hwnd = user32.FindWindowW(None, title)
            if hwnd:
                break
            time.sleep(0.15)
        if not hwnd:
            return
        # DWMWA_USE_IMMERSIVE_DARK_MODE = 20
        val = ctypes.c_int(1)
        dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(val), ctypes.sizeof(val))
        if icon_path and icon_path.exists():
            # IMAGE_ICON = 1, LR_LOADFROMFILE = 0x0010
            hicon = user32.LoadImageW(None, str(icon_path), 1, 0, 0, 0x0010)
            if hicon:
                # WM_SETICON = 0x0080, ICON_SMALL = 0, ICON_BIG = 1
                user32.SendMessageW(hwnd, 0x0080, 0, hicon)
                user32.SendMessageW(hwnd, 0x0080, 1, hicon)
    except Exception as exc:
        logger.debug("Win32 window polish skipped: %s", exc)


def _post_local(path: str) -> None:
    try:
        req = urllib.request.Request(f"{_APP_URL}{path}", data=b"{}", method="POST")
        req.add_header("Content-Type", "application/json")
        urllib.request.urlopen(req, timeout=1.5).close()
    except Exception as exc:
        logger.debug("Local hotkey POST %s failed: %s", path, exc)


def _start_global_hotkeys() -> None:
    """Register Ctrl+Shift+X (panic) and Ctrl+Shift+M (highlight) on Windows."""
    if sys.platform != "win32":
        return

    def _pump() -> None:
        user32 = ctypes.windll.user32
        MOD_CONTROL = 0x0002
        MOD_SHIFT = 0x0004
        MOD_NOREPEAT = 0x4000
        WM_HOTKEY = 0x0312
        # 1: Ctrl+Shift+X (0x58), 2: Ctrl+Shift+M (0x4D)
        user32.RegisterHotKey(None, 1, MOD_CONTROL | MOD_SHIFT | MOD_NOREPEAT, 0x58)
        user32.RegisterHotKey(None, 2, MOD_CONTROL | MOD_SHIFT | MOD_NOREPEAT, 0x4D)
        msg = wintypes.MSG()
        try:
            while not _HOTKEY_THREAD_STOP:
                if user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1):
                    if msg.message == WM_HOTKEY:
                        if msg.wParam == 1:
                            threading.Thread(target=_post_local, args=("/api/safety/panic",), daemon=True).start()
                        elif msg.wParam == 2:
                            threading.Thread(target=_post_local, args=("/api/session/highlight",), daemon=True).start()
                else:
                    time.sleep(0.08)
        finally:
            user32.UnregisterHotKey(None, 1)
            user32.UnregisterHotKey(None, 2)

    threading.Thread(target=_pump, daemon=True, name="win32-hotkeys").start()


def _start_tray(url: str, icon_path: Path | None) -> None:
    global _TRAY
    try:
        import pystray
        from PIL import Image
    except Exception as exc:
        logger.warning("pystray unavailable: %s", exc)
        return

    if icon_path and icon_path.exists():
        image = Image.open(icon_path)
    else:
        image = Image.new("RGBA", (64, 64), (255, 110, 165, 255))

    def on_show(_icon: Any, _item: Any) -> None:
        activate_window()

    def on_overlay(_icon: Any, _item: Any) -> None:
        webbrowser.open(f"{url}/overlay")

    def on_panic(_icon: Any, _item: Any) -> None:
        threading.Thread(target=_post_local, args=("/api/safety/panic",), daemon=True).start()

    def on_quit(_icon: Any, _item: Any) -> None:
        quit_app()

    menu = pystray.Menu(
        pystray.MenuItem("显示主控制台", on_show, default=True),
        pystray.MenuItem("打开 OBS 总览 (/overlay)", on_overlay),
        pystray.MenuItem("一键清屏 / 紧急暂停 (Ctrl+Shift+X)", on_panic),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("完全退出", on_quit),
    )
    _TRAY = pystray.Icon("ChatArcade", image, "Chat Arcade 弹幕游乐场", menu)
    threading.Thread(target=_TRAY.run, daemon=True, name="tray-icon").start()


def _start_server_thread(app: web.Application, host: str, port: int) -> threading.Event:
    ready = threading.Event()

    def _run() -> None:
        global _LOOP, _RUNNER
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        _LOOP = loop
        runner = web.AppRunner(app)
        _RUNNER = runner
        loop.run_until_complete(runner.setup())
        site = web.TCPSite(runner, host, port)
        loop.run_until_complete(site.start())
        ready.set()
        try:
            loop.run_forever()
        finally:
            loop.run_until_complete(runner.cleanup())
            loop.close()

    threading.Thread(target=_run, daemon=True, name="aiohttp-server").start()
    return ready


def run_desktop(app: web.Application, host: str, port: int, root_dir: Path, get_close_to_tray: Any) -> None:
    """Start embedded aiohttp server and native WebView2 desktop window."""
    global _WINDOW, _APP_URL
    _APP_URL = f"http://{host}:{port}"
    ready = _start_server_thread(app, host, port)
    ready.wait(timeout=10.0)

    icon_path = root_dir / "server" / "assets" / "app.ico"
    if not icon_path.exists():
        icon_path = Path(__file__).resolve().parent / "assets" / "app.ico"

    _start_tray(_APP_URL, icon_path)
    _start_global_hotkeys()

    title = "Chat Arcade 弹幕游乐场"
    try:
        import webview

        _WINDOW = webview.create_window(
            title,
            _APP_URL,
            width=1280,
            height=840,
            min_size=(960, 640),
            background_color="#0f111a",
            confirm_close=False,
        )

        def on_closing() -> bool:
            if not _QUITTING and bool(get_close_to_tray()):
                try:
                    _WINDOW.hide()
                except Exception:
                    pass
                return False
            quit_app()
            return True

        _WINDOW.events.closing += on_closing

        def on_started() -> None:
            _apply_win32_window_polish(title, icon_path)

        webview.start(on_started, gui="edgechromium", debug=False)
    except Exception as exc:
        logger.warning("pywebview failed (%s), falling back to Edge --app mode", exc)
        _WINDOW = None
        edge_candidates = [
            Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
            Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
        ]
        edge_exe = next((p for p in edge_candidates if p.exists()), None)
        if edge_exe:
            subprocess.Popen([str(edge_exe), f"--app={_APP_URL}", "--window-size=1280,840"])
        else:
            webbrowser.open(_APP_URL)
        while not _QUITTING:
            time.sleep(0.5)
