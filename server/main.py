"""CLI / Windows executable entrypoint for Chat Arcade."""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path
import socket
import sys
import threading
import time
import urllib.request
import webbrowser

from aiohttp import web

from server import __version__
from server.app import create_app


def resolve_root_dir() -> Path:
    if getattr(sys, "frozen", False):
        # In PyInstaller onedir builds, bundled resources sit beside the executable (or _internal)
        exe_dir = Path(sys.executable).resolve().parent
        if (exe_dir / "web" / "dist").exists():
            return exe_dir
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass and (Path(meipass) / "web" / "dist").exists():
            return Path(meipass)
        return exe_dir
    return Path(__file__).resolve().parent.parent


def resolve_data_dir(root_dir: Path) -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent / "data"
    return root_dir / "data"


def _is_port_free(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind((host, port))
            return True
        except OSError:
            return False


def _is_chat_arcade_running(host: str, port: int) -> bool:
    try:
        with urllib.request.urlopen(f"http://{host}:{port}/api/health", timeout=0.8) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return bool(data.get("ok") and data.get("name") == "Chat Arcade")
    except Exception:
        return False


def _setup_noconsole_logging(data_dir: Path) -> None:
    """Redirect stdout/stderr to a UTF-8 log file when running with --noconsole."""
    if sys.stdout is not None and sys.stderr is not None:
        return
    data_dir.mkdir(parents=True, exist_ok=True)
    log_path = data_dir / "chat_arcade.log"
    stream = open(log_path, "a", encoding="utf-8", buffering=1)
    if sys.stdout is None:
        sys.stdout = stream
    if sys.stderr is None:
        sys.stderr = stream


def _try_activate_existing(host: str, port: int) -> bool:
    try:
        req = urllib.request.Request(f"http://{host}:{port}/api/desktop/activate", data=b"{}", method="POST")
        req.add_header("Content-Type", "application/json")
        with urllib.request.urlopen(req, timeout=0.8) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return bool(data.get("activated"))
    except Exception:
        return False


def main() -> None:
    parser = argparse.ArgumentParser(description="Chat Arcade (弹幕游乐场) Local Server")
    parser.add_argument("--port", type=int, default=None, help="Local HTTP/WS port (default: settings.json or 17888)")
    parser.add_argument("--no-open", action="store_true", help="Do not open browser or desktop window automatically")
    parser.add_argument("--headless", action="store_true", help="Run as headless HTTP/WS server without native desktop window")
    parser.add_argument("--verbose", action="store_true", help="Enable debug logging")
    args = parser.parse_args()

    root_dir = resolve_root_dir()
    data_dir = resolve_data_dir(root_dir)
    _setup_noconsole_logging(data_dir)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    app = create_app(root_dir=root_dir, data_dir=data_dir)
    host = "127.0.0.1"
    if args.port is None:
        from server.app import _RUNTIME_KEY
        port = int(app[_RUNTIME_KEY].store.get_settings().get("port") or 17888)
    else:
        port = int(args.port)

    if not _is_port_free(host, port):
        if _is_chat_arcade_running(host, port):
            url = f"http://{host}:{port}"
            if _try_activate_existing(host, port):
                return
            print(f"[提示] Chat Arcade 已在 {url} 运行，正在为你打开控制台...")
            if not args.no_open:
                webbrowser.open(url)
            return
        if args.port is None:
            orig = port
            for cand in range(port + 1, port + 11):
                if _is_port_free(host, cand):
                    port = cand
                    print(f"[提示] 端口 {orig} 已被其他程序占用，已自动切换至 {port}")
                    break

    url = f"http://{host}:{port}"

    print("=" * 56)
    print(f"  Chat Arcade（弹幕游乐场）v{__version__}")
    print(f"  主播控制台:  {url}/")
    print(f"  OBS总Overlay: {url}/overlay")
    print(f"  游戏WS桥接:   ws://{host}:{port}/ws/game")
    print("  安全提示:    仅监听本机 127.0.0.1，按 Ctrl+C 停止服务")
    print("=" * 56)

    if not args.headless and not args.no_open:
        from server.app import _RUNTIME_KEY
        from server.desktop import run_desktop

        run_desktop(
            app=app,
            host=host,
            port=port,
            root_dir=root_dir,
            get_close_to_tray=lambda: app[_RUNTIME_KEY].store.get_settings().get("close_to_tray", True),
        )
        return

    try:
        web.run_app(app, host=host, port=port, print=None)
    except OSError as exc:
        print(f"\n[错误] 端口 {port} 启动失败：{exc}\n请尝试使用 --port 17889 启动。")
        if getattr(sys, "frozen", False) and sys.stdin and sys.stdin.isatty():
            try:
                input("按回车键退出...")
            except EOFError:
                pass
        sys.exit(1)


if __name__ == "__main__":
    main()
