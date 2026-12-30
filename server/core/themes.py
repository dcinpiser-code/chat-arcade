"""Hot-pluggable Theme Pack manager for Chat Arcade.

Separates universal OSS core functionality from optional streamer-specific
visual/lore packs stored under ``themes/<pack_id>/theme.json``.
"""

from __future__ import annotations

import copy
import io
import json
import re
import shutil
import zipfile
from pathlib import Path
from typing import Any

_VALID_PACK_ID_RE = re.compile(r"^[a-zA-Z0-9_-]{1,40}$")
_STICKER_EXTS = {".png", ".gif", ".webp", ".svg"}
_VRM_EXTS = {".vrm", ".glb"}
_EMOTE_EXTS = {".gif", ".webp", ".png"}
_CARD_EXTS = {".png", ".jpg", ".jpeg", ".webp"}
_VIDEO_EXTS = {".mp4", ".webm"}
MAX_THEME_ZIP_BYTES = 80 * 1024 * 1024

BUILTIN_DEFAULT_PACK: dict[str, Any] = {
    "id": "default",
    "name": "深海磨砂（通用默认）",
    "description": "纯净通用水蓝极光主题，不含任何第三方角色素材。",
    "palette": {
        "accent": "#5CC8FF",
        "accent_soft": "#9BE4FF",
        "accent_alt": "#8B8BFF",
        "gold": "#F3D08B",
    },
    "labels": {
        "fan_name": "小伙伴",
        "fan_team": "弹幕联合队",
        "host_name": "主播",
        "venue_name": "弹幕游乐场",
        "mascot_name": "陪伴小宠",
        "idle_banner": "发送弹幕一起玩吧 ✨",
    },
    "checkin_titles": ["新朋友", "常客", "老熟人", "铁粉", "资深陪伴"],
    "sample_nicknames": [
        "前排观众",
        "元气弹幕君",
        "深夜听众",
        "歌回爱好者",
        "好运满满",
        "摸鱼同学",
        "热心观众",
        "打卡常客",
    ],
    "sample_impressions": [
        "声音超好听",
        "深夜陪伴神器",
        "整活天花板",
        "超级宠粉",
        "氛围拉满",
        "唱功绝了",
        "今日好运",
        "欢乐源泉",
    ],
    "quiz_bank": [],
    "game_overrides": {
        "bonk_keywords": [],
        "claw_special_ball": {"name": "心愿彩蛋球", "emoji": "🌟", "wish": "请主播比个心！"},
        "monopoly_home": "开播起点",
        "teatrick_title": "猜猜哪杯甜",
        "bossraid_bonus_keywords": [],
    },
    "has_stickers": False,
    "private_pack": False,
    "vrm_url": "",
    "vrm_models": [],
    "cards": [],
    "cards_base_url": "",
    "videos_base_url": "",
    "realms": [],
    "tagline": "",
    "asmr_defaults": {},
    "goal_milestones": [],
    "emotes": [],
    "emotes_base_url": "",
    "emote_map": {},
    "emote_keywords": {},
    "scratch_presets": [],
    "wheel_presets": [],
    "review_presets": [],
}


class ThemePackManager:
    """Loads, validates, and installs hot-pluggable theme packs."""

    def __init__(self, themes_dir: Path) -> None:
        self.themes_dir = themes_dir
        self.themes_dir.mkdir(parents=True, exist_ok=True)

    def _list_stickers(self, pack_dir: Path) -> list[str]:
        sdir = pack_dir / "stickers"
        if not sdir.is_dir():
            return []
        return sorted(
            p.name for p in sdir.iterdir() if p.is_file() and p.suffix.lower() in _STICKER_EXTS
        )

    def _list_vrm(self, pack_dir: Path) -> list[str]:
        vdir = pack_dir / "vrm"
        if not vdir.is_dir():
            return []
        return sorted(
            p.name for p in vdir.iterdir() if p.is_file() and p.suffix.lower() in _VRM_EXTS
        )

    def _list_emotes(self, pack_dir: Path) -> list[str]:
        edir = pack_dir / "emotes"
        if not edir.is_dir():
            return []
        return sorted(
            p.name for p in edir.iterdir() if p.is_file() and p.suffix.lower() in _EMOTE_EXTS
        )

    def _list_cards(self, pack_dir: Path) -> list[str]:
        cdir = pack_dir / "cards"
        if not cdir.is_dir():
            return []
        return sorted(
            p.name for p in cdir.iterdir() if p.is_file() and p.suffix.lower() in _CARD_EXTS
        )

    def _list_videos(self, pack_dir: Path) -> list[str]:
        vdir = pack_dir / "videos"
        if not vdir.is_dir():
            return []
        return sorted(
            p.name for p in vdir.iterdir() if p.is_file() and p.suffix.lower() in _VIDEO_EXTS
        )

    def _load_pack_dir(self, pack_dir: Path) -> dict[str, Any] | None:
        manifest = pack_dir / "theme.json"
        if not manifest.is_file():
            return None
        try:
            raw = json.loads(manifest.read_text(encoding="utf-8"))
        except Exception:
            return None
        if not isinstance(raw, dict):
            return None
        pack_id = str(raw.get("id") or pack_dir.name).strip()
        if not _VALID_PACK_ID_RE.match(pack_id) or pack_id.startswith("_"):
            return None

        merged = copy.deepcopy(BUILTIN_DEFAULT_PACK)
        for key in ("name", "description", "has_stickers", "private_pack"):
            if key in raw:
                merged[key] = raw[key]
        for dict_key in ("palette", "labels", "game_overrides"):
            if isinstance(raw.get(dict_key), dict):
                merged[dict_key].update(raw[dict_key])
        for list_key in ("checkin_titles", "sample_nicknames", "sample_impressions", "quiz_bank"):
            if isinstance(raw.get(list_key), list) and raw[list_key]:
                merged[list_key] = raw[list_key]

        merged["id"] = pack_id
        stickers = self._list_stickers(pack_dir)
        merged["stickers"] = stickers
        merged["has_stickers"] = bool(stickers) and bool(raw.get("has_stickers", True))
        merged["stickers_base_url"] = f"/themes/{pack_id}/stickers" if stickers else ""

        vrms = self._list_vrm(pack_dir)
        req_vrm = str(raw.get("vrm_file") or "").strip()
        chosen_vrm = req_vrm if req_vrm in vrms else (vrms[0] if vrms else "")
        merged["vrm_file"] = chosen_vrm
        merged["vrm_url"] = f"/themes/{pack_id}/vrm/{chosen_vrm}" if chosen_vrm else ""

        raw_vrm_models = raw.get("vrm_models") if isinstance(raw.get("vrm_models"), list) else []
        vrm_models: list[dict[str, Any]] = []
        for item in raw_vrm_models:
            if not isinstance(item, dict):
                continue
            fname = str(item.get("file") or "").strip()
            if fname and fname in vrms:
                vrm_models.append({
                    "id": str(item.get("id") or fname).strip(),
                    "name": str(item.get("name") or fname).strip(),
                    "tag": str(item.get("tag") or "").strip(),
                    "file": fname,
                    "url": f"/themes/{pack_id}/vrm/{fname}",
                })
        if not vrm_models and chosen_vrm:
            vrm_models.append({
                "id": "default",
                "name": merged["labels"].get("mascot_name", "默认模型"),
                "tag": "3D",
                "file": chosen_vrm,
                "url": merged["vrm_url"],
            })
        merged["vrm_models"] = vrm_models

        card_files = self._list_cards(pack_dir)
        merged["cards_base_url"] = f"/themes/{pack_id}/cards" if card_files else ""
        video_files = self._list_videos(pack_dir)
        merged["videos_base_url"] = f"/themes/{pack_id}/videos" if video_files else ""
        raw_cards = raw.get("cards") if isinstance(raw.get("cards"), list) else []
        cards: list[dict[str, Any]] = []
        for item in raw_cards:
            if not isinstance(item, dict):
                continue
            fname = str(item.get("file") or "").strip()
            if fname and fname in card_files:
                vname = str(item.get("video") or "").strip()
                c_obj: dict[str, Any] = {
                    "id": str(item.get("id") or fname).strip(),
                    "title": str(item.get("title") or fname).strip(),
                    "series": str(item.get("series") or "").strip(),
                    "rarity": str(item.get("rarity") or "SR").strip(),
                    "quote": str(item.get("quote") or "").strip(),
                    "file": fname,
                    "url": f"/themes/{pack_id}/cards/{fname}",
                }
                if vname and vname in video_files:
                    c_obj["video_url"] = f"/themes/{pack_id}/videos/{vname}"
                cards.append(c_obj)
        merged["cards"] = cards
        if isinstance(raw.get("tagline"), str):
            merged["tagline"] = raw["tagline"]
        if isinstance(raw.get("asmr_defaults"), dict):
            merged["asmr_defaults"] = raw["asmr_defaults"]
        if isinstance(raw.get("goal_milestones"), list):
            merged["goal_milestones"] = raw["goal_milestones"]

        if isinstance(raw.get("realms"), list):
            merged["realms"] = [r for r in raw["realms"] if isinstance(r, dict) and r.get("id") and isinstance(r.get("palette"), dict)]
        if isinstance(raw.get("emote_keywords"), dict):
            merged["emote_keywords"] = {str(k): str(v) for k, v in raw["emote_keywords"].items() if k and v}
        for pk in ("scratch_presets", "wheel_presets", "review_presets"):
            if isinstance(raw.get(pk), list):
                merged[pk] = [x for x in raw[pk] if isinstance(x, dict)]

        emotes = self._list_emotes(pack_dir)
        merged["emotes"] = emotes
        merged["emotes_base_url"] = f"/themes/{pack_id}/emotes" if emotes else ""
        raw_map = raw.get("emote_map") if isinstance(raw.get("emote_map"), dict) else {}
        emote_map: dict[str, str] = {}
        for k, fname in raw_map.items():
            if str(fname) in emotes:
                emote_map[str(k)] = str(fname)
        for key in ("love", "clap", "hug", "shy", "spark", "shock", "like", "milktea", "launch", "tea", "yes", "hmm", "poke", "sign", "chips", "wonder"):
            if key not in emote_map:
                for ext in (".gif", ".webp", ".png"):
                    if f"{key}{ext}" in emotes:
                        emote_map[key] = f"{key}{ext}"
                        break
        merged["emote_map"] = emote_map
        return merged

    def list_packs(self) -> list[dict[str, Any]]:
        packs: list[dict[str, Any]] = []
        seen: set[str] = set()
        if self.themes_dir.is_dir():
            for child in sorted(self.themes_dir.iterdir()):
                if not child.is_dir() or child.name.startswith("_"):
                    continue
                pack = self._load_pack_dir(child)
                if pack and pack["id"] not in seen:
                    packs.append(pack)
                    seen.add(pack["id"])
        if "default" not in seen:
            d = copy.deepcopy(BUILTIN_DEFAULT_PACK)
            d["stickers"] = []
            d["stickers_base_url"] = ""
            packs.insert(0, d)
        return packs

    def get_default_pack_id(self) -> str:
        """Auto-pick an installed private_pack if present, otherwise 'default'."""
        for pack in self.list_packs():
            if pack.get("private_pack"):
                return str(pack["id"])
        return "default"

    def get_pack(self, pack_id: str | None) -> dict[str, Any]:
        target = (pack_id or "").strip()
        if not target or target == "auto":
            target = self.get_default_pack_id()
        packs = {p["id"]: p for p in self.list_packs()}
        if target in packs:
            return packs[target]
        return packs.get("default") or copy.deepcopy(BUILTIN_DEFAULT_PACK)

    def resolve_sticker(self, pack_id: str, filename: str) -> Path | None:
        return self._resolve_asset(pack_id, "stickers", filename, _STICKER_EXTS)

    def resolve_vrm(self, pack_id: str, filename: str) -> Path | None:
        return self._resolve_asset(pack_id, "vrm", filename, _VRM_EXTS)

    def resolve_emote(self, pack_id: str, filename: str) -> Path | None:
        return self._resolve_asset(pack_id, "emotes", filename, _EMOTE_EXTS)

    def resolve_card(self, pack_id: str, filename: str) -> Path | None:
        return self._resolve_asset(pack_id, "cards", filename, _CARD_EXTS)

    def resolve_video(self, pack_id: str, filename: str) -> Path | None:
        return self._resolve_asset(pack_id, "videos", filename, _VIDEO_EXTS)

    def _resolve_asset(self, pack_id: str, subdir: str, filename: str, allowed_exts: set[str]) -> Path | None:
        if not _VALID_PACK_ID_RE.match(pack_id) or pack_id.startswith("_"):
            return None
        if not re.match(r"^[a-zA-Z0-9._-]{1,80}$", filename):
            return None
        sdir = (self.themes_dir / pack_id / subdir).resolve()
        target = (sdir / filename).resolve()
        try:
            target.relative_to(sdir)
        except ValueError:
            return None
        if not target.is_file() or target.suffix.lower() not in allowed_exts:
            return None
        return target

    def install_zip(self, zip_bytes: bytes) -> dict[str, Any]:
        if len(zip_bytes) > MAX_THEME_ZIP_BYTES:
            raise ValueError("主题包过大（上限 25 MB）")
        try:
            zf = zipfile.ZipFile(io.BytesIO(zip_bytes))
        except zipfile.BadZipFile as exc:
            raise ValueError("无效的 .zip 压缩包") from exc

        with zf:
            infos = [m for m in zf.infolist() if not m.is_dir()]
            if not infos:
                raise ValueError("主题包为空")
            if len(infos) > 150:
                raise ValueError("主题包文件数量过多（上限 150 个）")
            total_uncompressed = 0
            for m in infos:
                if ((m.external_attr >> 16) & 0o170000) == 0o120000:
                    raise ValueError("安全拦截：主题包不得包含符号链接")
                total_uncompressed += max(0, int(m.file_size))
                if total_uncompressed > 120 * 1024 * 1024:
                    raise ValueError("主题包解压后体积过大（上限 120 MB）")
            names = [m.filename.replace("\\", "/") for m in infos]
            # Support either theme.json at root or inside a single top-level folder
            prefix = ""
            if "theme.json" not in names:
                candidates = [n for n in names if n.endswith("/theme.json") and n.count("/") == 1]
                if not candidates:
                    raise ValueError("主题包缺少 theme.json")
                prefix = candidates[0].rsplit("/", 1)[0] + "/"

            manifest_name = f"{prefix}theme.json"
            try:
                raw = json.loads(zf.read(manifest_name).decode("utf-8"))
            except Exception as exc:
                raise ValueError("theme.json 解析失败") from exc
            if not isinstance(raw, dict):
                raise ValueError("theme.json 格式无效")
            pack_id = str(raw.get("id") or "").strip()
            if not _VALID_PACK_ID_RE.match(pack_id) or pack_id.startswith("_") or pack_id in ("default", "aurora"):
                raise ValueError("主题包 id 非法或与内置主题冲突")

            tmp_dest = (self.themes_dir / f".tmp_{pack_id}").resolve()
            if tmp_dest.exists():
                shutil.rmtree(tmp_dest)
            tmp_dest.mkdir(parents=True, exist_ok=True)

            try:
                for member in infos:
                    rel = member.filename.replace("\\", "/")
                    if prefix:
                        if not rel.startswith(prefix):
                            continue
                        rel = rel[len(prefix):]
                    if not rel or rel.startswith("/") or ".." in Path(rel).parts:
                        raise ValueError("检测到不安全的压缩包路径")
                    target = (tmp_dest / rel).resolve()
                    target.relative_to(tmp_dest)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with zf.open(member) as src, target.open("wb") as dst:
                        shutil.copyfileobj(src, dst)

                loaded = self._load_pack_dir(tmp_dest)
                if not loaded:
                    raise ValueError("主题包安装后校验失败")
                dest = (self.themes_dir / pack_id).resolve()
                if dest.exists():
                    shutil.rmtree(dest)
                tmp_dest.rename(dest)
                return loaded
            except Exception:
                if tmp_dest.exists():
                    shutil.rmtree(tmp_dest, ignore_errors=True)
                raise
