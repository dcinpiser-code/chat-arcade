"""Atomic local JSON storage with strict separation of secrets from settings."""

from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import threading
import time
from typing import Any

DEFAULT_SETTINGS: dict[str, Any] = {
    "port": 17888,
    "adapter": "simulator",
    "room_id": "",
    "jlivertool_ws_url": "ws://127.0.0.1:8081",
    "theme": "auto",  # "auto" | "default" | "aurora" | <pack_id>
    "ui_layout": "workspace",  # "workspace" | "apple" | "compact"
    "mood_preset": "auto_event",  # "auto_event" | "winter_aqua" | "warm_hearth"
    "asmr_quiet_mode": False,
    "color_mode": "dark",  # "dark" | "light"
    "animations_enabled": True,
    "sound_enabled": True,
    "sound_volume": 0.6,
    "tts_enabled": False,
    "overlay_scale": 1.0,
    "overlay_position": "center",
    "overlay_card_width": 820,
    "overlay_list_limit": 8,
    "overlay_game_fill": "standard",  # "standard" | "wide" | "full"
    "overlay_mascot_enabled": False,
    "overlay_emote_pops": True,
    "custom_vrm_file": "",
    "render_tier": "balanced",  # "eco" | "balanced" | "cinema"
    "mascot_camera": "full",  # "full" | "bust" | "peek"
    "mascot_vrm_id": "",
    "theme_realm": "",
    "mascot_lip_sync": False,
    "mascot_vrm_list": [],
    "audio_beat_enabled": True,
    "fluid_bg_enabled": True,
    "close_to_tray": True,
    "overlay_style": "celestial_dark",  # "celestial_dark" | "frosted_light"
    "active_view": "auto",  # "auto" | "raffle" | "draw" | "poll" | "queue" | "songs" | "wordcloud" | "game:<id>" | "idle"
    "active_game_id": "claw",
    "exclude_users": [],
    "overlay_idle_banner": "发送弹幕一起玩吧 ✨",
    "chat_font_size": 16,
    "chat_show_medals": True,
    "chat_show_sc_bar": True,
    "chat_fade_sec": 0,
    "scene_preset": "custom",
    "blocked_words": [],
    "obs_ws_url": "ws://127.0.0.1:4455",
    "vts_ws_url": "ws://127.0.0.1:8001",
    "vts_bindings": {"gift": "", "super_chat": "", "guard": "", "raffle_win": "", "game_highlight": ""},
}


def _atomic_write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    text = json.dumps(data, ensure_ascii=False, indent=2)
    with tmp.open("w", encoding="utf-8") as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    # Windows: antivirus / indexers may briefly lock the target file -> retry a few times
    for attempt in range(6):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            if attempt == 5:
                raise
            time.sleep(0.05 * (attempt + 1))


def _read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return copy.deepcopy(default)
    try:
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return copy.deepcopy(default)


class LocalStore:
    """Thread-safe local JSON persistence. Secrets are stored strictly in secrets.json."""

    def __init__(self, data_dir: Path) -> None:
        self.data_dir = data_dir
        self.media_dir = data_dir / "media"
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.media_dir.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        # In-memory cache: this process is the only writer, so disk is read once per file.
        self._cache: dict[Path, Any] = {}

        self._settings_path = data_dir / "settings.json"
        self._secrets_path = data_dir / "secrets.json"
        self._raffle_history_path = data_dir / "raffle_history.json"
        self._gift_rules_path = data_dir / "gift_rules.json"
        self._draw_presets_path = data_dir / "draw_presets.json"
        self._quiz_bank_path = data_dir / "quiz_bank.json"
        self._fishing_dex_path = data_dir / "fishing_dex.json"
        self._songs_repertoire_path = data_dir / "songs_repertoire.json"
        self._songs_config_path = data_dir / "songs_config.json"
        self._checkin_records_path = data_dir / "checkin_records.json"
        self._announcer_config_path = data_dir / "announcer_config.json"
        self._pet_state_path = data_dir / "pet_state.json"
        self._marshmallow_config_path = data_dir / "marshmallow_config.json"
        self._widgets_config_path = data_dir / "widgets_config.json"
        self._celebration_path = data_dir / "celebration_state.json"
        self._floral_path = data_dir / "floral_state.json"
        self._counters_path = data_dir / "counters.json"

    # ---- Cached IO helpers ----
    def _load(self, path: Path, default: Any) -> Any:
        with self._lock:
            if path not in self._cache:
                self._cache[path] = _read_json(path, default)
            return copy.deepcopy(self._cache[path])

    def _save(self, path: Path, data: Any) -> None:
        with self._lock:
            _atomic_write_json(path, data)
            self._cache[path] = copy.deepcopy(data)

    def next_captain_serial(self) -> int:
        with self._lock:
            data = self._load(self._counters_path, {"captain_serial": 0})
            if not isinstance(data, dict):
                data = {"captain_serial": 0}
            nxt = int(data.get("captain_serial") or 0) + 1
            data["captain_serial"] = nxt
            self._save(self._counters_path, data)
            return nxt

    # ---- Settings ----
    def get_settings(self) -> dict[str, Any]:
        with self._lock:
            saved = self._load(self._settings_path, {})
            merged = copy.deepcopy(DEFAULT_SETTINGS)
            if isinstance(saved, dict):
                merged.update(saved)
            return merged

    def update_settings(self, patch: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            current = self.get_settings()
            for key, value in patch.items():
                if key in DEFAULT_SETTINGS:
                    current[key] = value
            self._save(self._settings_path, current)
            return current

    # ---- Secrets (NEVER exposed raw via API/logs) ----
    def get_secrets(self) -> dict[str, Any]:
        with self._lock:
            data = self._load(self._secrets_path, {})
            return data if isinstance(data, dict) else {}

    def update_secrets(self, patch: dict[str, Any]) -> None:
        with self._lock:
            current = self.get_secrets()
            current.update(patch)
            self._save(self._secrets_path, current)

    def clear_bilibili_cookie(self) -> None:
        with self._lock:
            current = self.get_secrets()
            for k in ("sessdata", "bili_jct", "dedeuserid", "dedeuserid_ckmd5", "account_name"):
                current.pop(k, None)
            self._save(self._secrets_path, current)

    def clear_official_credentials(self) -> None:
        with self._lock:
            current = self.get_secrets()
            for k in ("official_access_key", "official_access_secret", "official_app_id", "official_auth_code"):
                current.pop(k, None)
            self._save(self._secrets_path, current)

    def get_secret_flags(self) -> dict[str, Any]:
        """Safe boolean flags only; never returns secret values."""
        s = self.get_secrets()
        return {
            "has_bilibili_login": bool(s.get("sessdata")),
            "account_name": s.get("account_name") or None,
            "has_official_credentials": bool(
                s.get("official_access_key")
                and s.get("official_access_secret")
                and s.get("official_app_id")
                and s.get("official_auth_code")
            ),
            "official_app_id": s.get("official_app_id") or "",
            "has_obs_password": bool(s.get("obs_ws_password")),
            "has_vts_token": bool(s.get("vts_auth_token")),
        }

    # ---- Raffle history ----
    def get_raffle_history(self) -> list[dict[str, Any]]:
        with self._lock:
            items = self._load(self._raffle_history_path, [])
            return items if isinstance(items, list) else []

    def append_raffle_record(self, record: dict[str, Any]) -> None:
        with self._lock:
            items = self.get_raffle_history()
            items.insert(0, record)
            self._save(self._raffle_history_path, items[:200])

    def clear_raffle_history(self) -> None:
        with self._lock:
            self._save(self._raffle_history_path, [])

    # ---- Gift rules ----
    def get_gift_rules(self) -> list[dict[str, Any]]:
        with self._lock:
            items = self._load(self._gift_rules_path, None)
            if isinstance(items, list):
                if (
                    len(items) == 3
                    and {r.get("id") for r in items} == {"rule-heart", "rule-sc", "rule-guard"}
                    and not any(r.get("enabled") for r in items)
                ):
                    upgraded = default_gift_rules()
                    self._save(self._gift_rules_path, upgraded)
                    return upgraded
                return items
            return default_gift_rules()

    def save_gift_rules(self, rules: list[dict[str, Any]]) -> None:
        with self._lock:
            self._save(self._gift_rules_path, rules)

    # ---- Draw presets ----
    def get_draw_presets(self) -> list[dict[str, Any]]:
        with self._lock:
            items = self._load(self._draw_presets_path, None)
            if isinstance(items, list):
                return items
            return default_draw_presets()

    def save_draw_presets(self, presets: list[dict[str, Any]]) -> None:
        with self._lock:
            self._save(self._draw_presets_path, presets)

    # ---- Quiz bank ----
    def get_quiz_bank(self) -> list[dict[str, Any]]:
        with self._lock:
            items = self._load(self._quiz_bank_path, None)
            if isinstance(items, list):
                return items
            return default_quiz_bank()

    def save_quiz_bank(self, items: list[dict[str, Any]]) -> None:
        with self._lock:
            self._save(self._quiz_bank_path, items)

    # ---- Fishing dex ----
    def get_fishing_dex(self) -> dict[str, Any]:
        with self._lock:
            data = self._load(self._fishing_dex_path, {"catches": {}, "total": 0})
            return data if isinstance(data, dict) else {"catches": {}, "total": 0}

    def save_fishing_dex(self, dex: dict[str, Any]) -> None:
        with self._lock:
            self._save(self._fishing_dex_path, dex)

    # ---- Song Request (点歌姬) ----
    def get_songs_repertoire(self) -> list[dict[str, Any]]:
        with self._lock:
            items = self._load(self._songs_repertoire_path, None)
            if isinstance(items, list):
                return items
            return default_songs_repertoire()

    def save_songs_repertoire(self, items: list[dict[str, Any]]) -> None:
        with self._lock:
            self._save(self._songs_repertoire_path, items)

    def get_songs_config(self) -> dict[str, Any]:
        with self._lock:
            saved = self._load(self._songs_config_path, {})
            merged = default_songs_config()
            if isinstance(saved, dict):
                merged.update(saved)
            return merged

    def save_songs_config(self, cfg: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            current = self.get_songs_config()
            for k in current:
                if k in cfg:
                    current[k] = cfg[k]
            self._save(self._songs_config_path, current)
            return current

    # ---- Check-in & Announcer (陪伴签到 & 欢迎答谢) ----
    def get_checkin_records(self) -> dict[str, Any]:
        with self._lock:
            data = self._load(self._checkin_records_path, {})
            return data if isinstance(data, dict) else {}

    def save_checkin_records(self, records: dict[str, Any]) -> None:
        with self._lock:
            self._save(self._checkin_records_path, records)

    def get_announcer_config(self) -> dict[str, Any]:
        with self._lock:
            saved = self._load(self._announcer_config_path, {})
            merged = default_announcer_config()
            if isinstance(saved, dict):
                merged.update(saved)
            return merged

    def save_announcer_config(self, cfg: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            current = self.get_announcer_config()
            for k in current:
                if k in cfg:
                    current[k] = cfg[k]
            self._save(self._announcer_config_path, current)
            return current

    # ---- Pet State ----
    def get_pet_state(self) -> dict[str, Any]:
        with self._lock:
            saved = self._load(self._pet_state_path, {})
            merged = default_pet_state()
            if isinstance(saved, dict):
                merged.update(saved)
            return merged

    def save_pet_state(self, state: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            current = self.get_pet_state()
            current.update(state)
            self._save(self._pet_state_path, current)
            return current

    # ---- Marshmallow (观众棉花糖提问箱) ----
    def get_marshmallow_config(self) -> dict[str, Any]:
        with self._lock:
            saved = self._load(self._marshmallow_config_path, {})
            merged = default_marshmallow_config()
            if isinstance(saved, dict):
                merged.update(saved)
            return merged

    def save_marshmallow_config(self, cfg: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            current = self.get_marshmallow_config()
            for k in current:
                if k in cfg:
                    current[k] = cfg[k]
            self._save(self._marshmallow_config_path, current)
            return current

    # ---- Widgets Config ----
    def get_widgets_config(self) -> dict[str, Any]:
        with self._lock:
            saved = self._load(self._widgets_config_path, {})
            return saved if isinstance(saved, dict) else {}

    def save_widgets_config(self, cfg: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            self._save(self._widgets_config_path, cfg)
            return cfg

    # ---- Celebration State ----
    def get_celebration_state(self) -> dict[str, Any]:
        with self._lock:
            saved = self._load(self._celebration_path, {})
            return saved if isinstance(saved, dict) else {}

    def save_celebration_state(self, st: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            self._save(self._celebration_path, st)
            return st

    # ---- Floral Frame State ----
    def get_floral_state(self) -> dict[str, Any]:
        with self._lock:
            saved = self._load(self._floral_path, {})
            return saved if isinstance(saved, dict) else {}

    def save_floral_state(self, st: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            self._save(self._floral_path, st)
            return st

    # ---- Sanitized Backup & Privacy Purge ----
    def export_sanitized_config(self) -> dict[str, Any]:
        """Export streamer configuration ONLY; never includes secrets.json or viewer history."""
        with self._lock:
            return {
                "schema": "chat-arcade-config-v1",
                "exported_at": int(time.time()),
                "settings": self.get_settings(),
                "gift_rules": self.get_gift_rules(),
                "draw_presets": self.get_draw_presets(),
                "quiz_bank": self.get_quiz_bank(),
                "songs_repertoire": self.get_songs_repertoire(),
                "songs_config": self.get_songs_config(),
                "announcer_config": self.get_announcer_config(),
                "marshmallow_config": self.get_marshmallow_config(),
                "widgets_config": self.get_widgets_config(),
            }

    def import_sanitized_config(self, payload: dict[str, Any]) -> list[str]:
        """Restore allowed configuration sections; ignores secrets or unknown keys."""
        if not isinstance(payload, dict):
            raise ValueError("配置文件格式无效")
        restored: list[str] = []
        with self._lock:
            if isinstance(payload.get("settings"), dict):
                self.update_settings(payload["settings"])
                restored.append("settings")
            if isinstance(payload.get("gift_rules"), list):
                self.save_gift_rules(payload["gift_rules"])
                restored.append("gift_rules")
            if isinstance(payload.get("draw_presets"), list):
                self.save_draw_presets(payload["draw_presets"])
                restored.append("draw_presets")
            if isinstance(payload.get("quiz_bank"), list):
                self.save_quiz_bank(payload["quiz_bank"])
                restored.append("quiz_bank")
            if isinstance(payload.get("songs_repertoire"), list):
                self.save_songs_repertoire(payload["songs_repertoire"])
                restored.append("songs_repertoire")
            if isinstance(payload.get("songs_config"), dict):
                self.save_songs_config(payload["songs_config"])
                restored.append("songs_config")
            if isinstance(payload.get("announcer_config"), dict):
                self.save_announcer_config(payload["announcer_config"])
                restored.append("announcer_config")
            if isinstance(payload.get("marshmallow_config"), dict):
                self.save_marshmallow_config(payload["marshmallow_config"])
                restored.append("marshmallow_config")
            if isinstance(payload.get("widgets_config"), dict):
                self.save_widgets_config(payload["widgets_config"])
                restored.append("widgets_config")
        return restored

    def purge_viewer_data(self) -> dict[str, bool]:
        """Clear all locally stored viewer records (raffle history, check-ins, fishing dex, pet)."""
        with self._lock:
            self._save(self._raffle_history_path, [])
            self._save(self._checkin_records_path, {})
            self._save(self._fishing_dex_path, {})
            self._save(self._pet_state_path, default_pet_state())
        return {"purged": True}


def default_gift_rules() -> list[dict[str, Any]]:
    return [
        {
            "id": "rule-guard-1",
            "name": "总督君临 · 寰宇王座全屏",
            "enabled": True,
            "match_type": "guard",
            "gift_name": "",
            "gift_id": None,
            "min_price_cny": 0.0,
            "guard_level": 1,
            "effect": "royal_governor",
            "display_mode": "fullscreen",
            "safe_center": True,
            "banner_text": "寰宇礼赞！欢迎 {user} 荣登总督王座！",
            "sticker": None,
            "media_file": None,
            "audio_file": None,
            "cooldown_ms": 500,
            "merge_window_ms": 0,
            "max_per_minute": 30,
            "duration_ms": 6800,
        },
        {
            "id": "rule-guard-2",
            "name": "提督降临 · 紫微星轨全屏",
            "enabled": True,
            "match_type": "guard",
            "gift_name": "",
            "gift_id": None,
            "min_price_cny": 0.0,
            "guard_level": 2,
            "effect": "royal_admiral",
            "display_mode": "fullscreen",
            "safe_center": True,
            "banner_text": "星域领航！欢迎 {user} 荣任舰队提督！",
            "sticker": None,
            "media_file": None,
            "audio_file": None,
            "cooldown_ms": 500,
            "merge_window_ms": 0,
            "max_per_minute": 30,
            "duration_ms": 6000,
        },
        {
            "id": "rule-guard-3",
            "name": "舰长登舰 · 碧海星航全屏",
            "enabled": True,
            "match_type": "guard",
            "gift_name": "",
            "gift_id": None,
            "min_price_cny": 0.0,
            "guard_level": 3,
            "effect": "royal_captain",
            "display_mode": "fullscreen",
            "safe_center": True,
            "banner_text": "扬帆起航！欢迎 {user} 正式登舰成为舰长！",
            "sticker": None,
            "media_file": None,
            "audio_file": None,
            "cooldown_ms": 500,
            "merge_window_ms": 0,
            "max_per_minute": 30,
            "duration_ms": 5200,
        },
        {
            "id": "rule-sc",
            "name": "醒目留言 SC · 璀璨星语剧场",
            "enabled": True,
            "match_type": "super_chat",
            "gift_name": "",
            "gift_id": None,
            "min_price_cny": 0.0,
            "guard_level": None,
            "effect": "sc_spotlight",
            "display_mode": "fullscreen",
            "safe_center": True,
            "banner_text": "{user} 的醒目留言",
            "sticker": None,
            "media_file": None,
            "audio_file": None,
            "cooldown_ms": 500,
            "merge_window_ms": 0,
            "max_per_minute": 30,
            "duration_ms": 6200,
        },
        {
            "id": "rule-ark",
            "name": "小电视飞船 · 星际破空巡航",
            "enabled": True,
            "match_type": "gift_name",
            "gift_name": "小电视飞船",
            "gift_id": None,
            "min_price_cny": 0.0,
            "guard_level": None,
            "effect": "space_ark",
            "display_mode": "fullscreen",
            "safe_center": True,
            "banner_text": "感谢 {user} 发射的 {gift} ×{count}！全舰星际巡航！",
            "sticker": None,
            "media_file": None,
            "audio_file": None,
            "cooldown_ms": 500,
            "merge_window_ms": 3000,
            "max_per_minute": 30,
            "duration_ms": 6000,
        },
        {
            "id": "rule-castle",
            "name": "摩天大楼 · 幻梦星城升起",
            "enabled": True,
            "match_type": "gift_name",
            "gift_name": "摩天大楼",
            "gift_id": None,
            "min_price_cny": 0.0,
            "guard_level": None,
            "effect": "sky_castle",
            "display_mode": "fullscreen",
            "safe_center": True,
            "banner_text": "感谢 {user} 筑起的 {gift} ×{count}！星夜礼花绽放！",
            "sticker": None,
            "media_file": None,
            "audio_file": None,
            "cooldown_ms": 500,
            "merge_window_ms": 3000,
            "max_per_minute": 30,
            "duration_ms": 5800,
        },
        {
            "id": "rule-balloon",
            "name": "告白气球 · 心动花雨全屏",
            "enabled": True,
            "match_type": "gift_name",
            "gift_name": "告白气球",
            "gift_id": None,
            "min_price_cny": 0.0,
            "guard_level": None,
            "effect": "love_balloons",
            "display_mode": "fullscreen",
            "safe_center": True,
            "banner_text": "收到 {user} 飘来的 {gift} ×{count}！心动满溢～",
            "sticker": None,
            "media_file": None,
            "audio_file": None,
            "cooldown_ms": 500,
            "merge_window_ms": 3000,
            "max_per_minute": 30,
            "duration_ms": 5200,
        },
        {
            "id": "rule-wish",
            "name": "星愿 · 星象魔法阵召唤",
            "enabled": True,
            "match_type": "gift_name",
            "gift_name": "星愿",
            "gift_id": None,
            "min_price_cny": 0.0,
            "guard_level": None,
            "effect": "magic_circle",
            "display_mode": "fullscreen",
            "safe_center": True,
            "banner_text": "感谢 {user} 许下的 {gift} ×{count}！星光回应祈愿！",
            "sticker": None,
            "media_file": None,
            "audio_file": None,
            "cooldown_ms": 500,
            "merge_window_ms": 3000,
            "max_per_minute": 30,
            "duration_ms": 5000,
        },
        {
            "id": "rule-gacha",
            "name": "星穹抽卡 · 金色传说全屏",
            "enabled": True,
            "match_type": "gift_name",
            "gift_name": "星穹之翼",
            "gift_id": None,
            "min_price_cny": 0.0,
            "guard_level": None,
            "effect": "gacha_ssr",
            "display_mode": "fullscreen",
            "safe_center": True,
            "banner_text": "金色传说！感谢 {user} 祈愿唤出 {gift} ×{count}！",
            "sticker": None,
            "media_file": None,
            "audio_file": None,
            "cooldown_ms": 500,
            "merge_window_ms": 3000,
            "max_per_minute": 30,
            "duration_ms": 5800,
        },
        {
            "id": "rule-combo",
            "name": "日常投喂 · 侧边灵动连击",
            "enabled": True,
            "match_type": "any",
            "gift_name": "",
            "gift_id": None,
            "min_price_cny": 0.0,
            "guard_level": None,
            "effect": "combo_toast",
            "display_mode": "corner_combo",
            "safe_center": True,
            "banner_text": "谢谢 {user} 投喂 {gift}",
            "sticker": "2.png",
            "media_file": None,
            "audio_file": None,
            "cooldown_ms": 250,
            "merge_window_ms": 5000,
            "max_per_minute": 60,
            "duration_ms": 3500,
        },
    ]


def default_draw_presets() -> list[dict[str, Any]]:
    return [
        {
            "id": "preset-fun",
            "name": "深夜电台小互动",
            "items": [
                "念一条观众心愿",
                "温柔语气夸夸一位观众",
                "清唱一小段副歌",
                "敲十下木鱼积功德",
                "开一局猜猜哪杯甜",
                "给直播间比个大爱心",
            ],
        },
        {
            "id": "preset-game",
            "name": "今晚玩什么",
            "items": ["猜猜哪杯甜", "弹幕打Boss", "摸鱼钓鱼塘", "弹幕娃娃机", "直播间大富翁"],
        },
    ]


def default_quiz_bank() -> list[dict[str, Any]]:
    return [
        {"question": "直播间里 198 元一个月的大航海等级叫什么？", "answers": ["舰长"], "hint": "船长也算差不多啦"},
        {"question": "B站里把付费置顶留言常简称为什么两个英文字母？", "answers": ["sc", "SC", "superchat"], "hint": "Super Chat 的缩写"},
        {"question": "猫猫开心的时候喉咙里会发出什么声音？", "answers": ["呼噜", "呼噜噜", "咕噜", "咕噜噜"], "hint": "叠词两个字"},
        {"question": "直播间大家常发的表示好笑的单个汉字是什么？", "answers": ["草", "哈哈"], "hint": "一种植物~"},
        {"question": "OBS 中用来把网页叠加到直播画面的源叫什么？", "answers": ["浏览器源", "浏览器", "browser"], "hint": "三个字"},
    ]


def default_songs_repertoire() -> list[dict[str, Any]]:
    return [
        {"title": "恋爱循环", "artist": "花泽香菜", "tags": ["日语", "甜歌"]},
        {"title": "勾指起誓", "artist": "洛天依", "tags": ["国语", "甜歌"]},
        {"title": "晴天", "artist": "周杰伦", "tags": ["国语", "经典"]},
        {"title": "花海", "artist": "周杰伦", "tags": ["国语", "抒情"]},
        {"title": "群青", "artist": "YOASOBI", "tags": ["日语", "元气"]},
        {"title": "小幸运", "artist": "田馥甄", "tags": ["国语", "治愈"]},
        {"title": "爱你", "artist": "王心凌", "tags": ["国语", "元气"]},
        {"title": "私奔到月球", "artist": "五月天/陈绮贞", "tags": ["国语", "对唱"]},
    ]


def default_songs_config() -> dict[str, Any]:
    return {
        "enabled": False,
        "keyword": "点歌",
        "cancel_keyword": "取消点歌",
        "guard_priority": True,
        "allow_outside_repertoire": True,
        "max_per_user": 2,
        "max_queue": 30,
        "min_medal_level": 0,
        "cooldown_sec": 10,
        "blacklist": [],
    }


def default_announcer_config() -> dict[str, Any]:
    return {
        "checkin_enabled": True,
        "checkin_keyword": "签到",
        "welcome_enabled": False,
        "welcome_guard_only": False,
        "welcome_min_medal": 5,
        "welcome_template": "欢迎 {user} 来到直播间 ✨",
        "follow_thanks_enabled": False,
        "follow_template": "谢谢 {user} 的关注呀 💖",
        "cooldown_ms": 4000,
    }


def default_marshmallow_config() -> dict[str, Any]:
    return {
        "enabled": True,
        "keywords": ["提问", "棉花糖", "点单"],
        "min_medal_level": 0,
        "cooldown_sec": 15,
        "max_queue": 60,
    }


def default_pet_state() -> dict[str, Any]:
    return {
        "name": "陪伴小宠",
        "level": 1,
        "exp": 0,
        "hunger": 82,
        "mood": 88,
        "merit": 0,
        "total_feeds": 0,
        "total_pats": 0,
        "total_calls": 0,
    }


    # ---- Widgets Config ----
    # (Added below as LocalStore methods)
