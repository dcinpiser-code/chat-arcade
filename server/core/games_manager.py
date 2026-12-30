"""Games plugin discovery, safe ZIP installer, and path-traversal protection."""

from __future__ import annotations

import io
import json
from pathlib import Path, PurePosixPath
import re
import shutil
from typing import Any
import zipfile

_VALID_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,40}$")
_MAX_ZIP_FILES = 200
_MAX_UNCOMPRESSED_BYTES = 20 * 1024 * 1024  # 20 MB


def _safe_resolve_under(root: Path, relative: str) -> Path:
    root_resolved = root.resolve()
    target = (root_resolved / relative).resolve()
    try:
        target.relative_to(root_resolved)
    except ValueError as exc:
        raise ValueError("非法路径：禁止越界访问") from exc
    return target


class GamesManager:
    def __init__(self, games_dir: Path) -> None:
        self.games_dir = games_dir
        self.games_dir.mkdir(parents=True, exist_ok=True)

    def list_games(self) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []
        for entry in sorted(self.games_dir.iterdir()):
            if not entry.is_dir() or entry.name.startswith("_"):
                continue
            manifest_path = entry / "manifest.json"
            if not manifest_path.is_file():
                continue
            try:
                manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
                gid = str(manifest.get("id") or entry.name).strip()
                index_file = str(manifest.get("entry") or "index.html").strip()
                if not _VALID_ID_RE.match(entry.name):
                    continue
                _safe_resolve_under(entry, index_file)
                if not (entry / index_file).is_file():
                    continue
                results.append(
                    {
                        "id": entry.name,
                        "manifest_id": gid,
                        "name": str(manifest.get("name") or entry.name),
                        "version": str(manifest.get("version") or "1.0.0"),
                        "author": str(manifest.get("author") or "未知"),
                        "description": str(manifest.get("description") or ""),
                        "commands": manifest.get("commands") if isinstance(manifest.get("commands"), list) else [],
                        "entry": index_file,
                        "url": f"/games/{entry.name}/{index_file}",
                        "builtin": bool(manifest.get("builtin", False)),
                    }
                )
            except Exception:
                continue
        return results

    def get_game(self, game_id: str) -> dict[str, Any] | None:
        if not _VALID_ID_RE.match(game_id):
            return None
        for g in self.list_games():
            if g["id"] == game_id:
                return g
        return None

    def resolve_asset(self, game_id: str, rel_path: str) -> Path | None:
        if game_id != "_shared" and not _VALID_ID_RE.match(game_id):
            return None
        folder = (self.games_dir / game_id).resolve()
        if not folder.is_dir():
            return None
        try:
            target = _safe_resolve_under(folder, rel_path)
        except ValueError:
            return None
        if not target.is_file():
            return None
        return target

    def install_zip_bytes(self, raw_bytes: bytes) -> dict[str, Any]:
        """Safely validates and installs an HTML5 game plugin ZIP archive."""
        if not raw_bytes:
            raise ValueError("ZIP 文件为空")
        if len(raw_bytes) > _MAX_UNCOMPRESSED_BYTES:
            raise ValueError("ZIP 包超过 20 MB 限制")

        try:
            zf = zipfile.ZipFile(io.BytesIO(raw_bytes))
        except zipfile.BadZipFile as exc:
            raise ValueError("不是有效的 ZIP 压缩包") from exc

        with zf:
            infos = zf.infolist()
            if len(infos) > _MAX_ZIP_FILES:
                raise ValueError(f"压缩包文件数超过上限（{_MAX_ZIP_FILES}）")

            total_size = 0
            entries: list[tuple[zipfile.ZipInfo, PurePosixPath]] = []
            for info in infos:
                # Reject symlinks (POSIX mode bits)
                unix_mode = (info.external_attr >> 16) & 0o170000
                if unix_mode == 0o120000:
                    raise ValueError(f"禁止包含符号链接：{info.filename}")
                norm = info.filename.replace("\\", "/")
                p = PurePosixPath(norm)
                if p.is_absolute() or ".." in p.parts or ":" in norm:
                    raise ValueError(f"检测到非法路径：{info.filename}")
                total_size += info.file_size
                if total_size > _MAX_UNCOMPRESSED_BYTES:
                    raise ValueError("解压后总大小超过 20 MB 限制")
                if not info.is_dir():
                    entries.append((info, p))

            if not entries:
                raise ValueError("压缩包中没有可安装文件")

            # Support both root-level manifest.json and single top-level wrapper dir
            strip_prefix = ""
            root_manifests = [p for _, p in entries if p.as_posix() == "manifest.json"]
            if not root_manifests:
                top_dirs = {p.parts[0] for _, p in entries if len(p.parts) >= 2}
                nested_manifests = [p for _, p in entries if len(p.parts) == 2 and p.parts[1] == "manifest.json"]
                if len(top_dirs) == 1 and len(nested_manifests) == 1:
                    strip_prefix = next(iter(top_dirs)) + "/"
                else:
                    raise ValueError("压缩包根目录必须包含 manifest.json")

            manifest_bytes = None
            for info, p in entries:
                rel = p.as_posix()[len(strip_prefix):] if strip_prefix else p.as_posix()
                if rel == "manifest.json":
                    manifest_bytes = zf.read(info)
                    break
            if not manifest_bytes:
                raise ValueError("未找到 manifest.json")

            try:
                manifest = json.loads(manifest_bytes.decode("utf-8"))
            except Exception as exc:
                raise ValueError("manifest.json 不是合法 UTF-8 JSON") from exc

            game_id = str(manifest.get("id") or "").strip().lower()
            if not _VALID_ID_RE.match(game_id):
                raise ValueError("manifest.json 中的 id 必须为小写字母/数字/短横线/下划线（1–41 字符）")

            entry_file = str(manifest.get("entry") or "index.html").strip()
            entry_exists = False
            for _, p in entries:
                rel = p.as_posix()[len(strip_prefix):] if strip_prefix else p.as_posix()
                if rel == entry_file:
                    entry_exists = True
                    break
            if not entry_exists:
                raise ValueError(f"manifest.json 指定的入口文件不存在：{entry_file}")

            dest_dir = _safe_resolve_under(self.games_dir, game_id)
            staging_dir = _safe_resolve_under(self.games_dir, f".staging_{game_id}")
            if staging_dir.exists():
                shutil.rmtree(staging_dir)
            staging_dir.mkdir(parents=True, exist_ok=True)
            try:
                for info, p in entries:
                    rel = p.as_posix()[len(strip_prefix):] if strip_prefix else p.as_posix()
                    out_path = _safe_resolve_under(staging_dir, rel)
                    out_path.parent.mkdir(parents=True, exist_ok=True)
                    with zf.open(info, "r") as src, out_path.open("wb") as dst:
                        shutil.copyfileobj(src, dst)

                if dest_dir.exists():
                    shutil.rmtree(dest_dir)
                staging_dir.replace(dest_dir)
            finally:
                if staging_dir.exists():
                    shutil.rmtree(staging_dir, ignore_errors=True)

        installed = self.get_game(game_id)
        if not installed:
            raise ValueError("插件安装后校验失败")
        return installed

    def uninstall(self, game_id: str) -> bool:
        if not _VALID_ID_RE.match(game_id):
            raise ValueError("非法游戏 ID")
        game = self.get_game(game_id)
        if not game:
            return False
        if game.get("builtin"):
            raise ValueError("内置示范游戏不支持卸载，可在控制台取消启用")
        target = _safe_resolve_under(self.games_dir, game_id)
        shutil.rmtree(target)
        return True
