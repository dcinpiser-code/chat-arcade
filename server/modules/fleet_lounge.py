"""Guard Lounge (大航海观众席): Guard Presence & Animated Chibi Stage."""

from __future__ import annotations

import copy
import hashlib
import json
import random
import time
from pathlib import Path
from typing import Any

from ..core.models import LiveEvent

CATALOG: dict[str, list[dict[str, str]]] = {
    "archetypes": [
        {"id": "commander", "label": "船长", "kw": "船长 舰长 指挥官 制服 敬礼"},
        {"id": "knight", "label": "小骑士", "kw": "骑士 小骑士 披风 圣骑"},
        {"id": "virtuoso", "label": "耳机乐手", "kw": "乐手 耳机 歌手 音乐"},
        {"id": "nekomage", "label": "猫耳兜帽", "kw": "猫猫 猫耳 猫娘 兜帽 软萌"},
        {"id": "florist", "label": "花艺少女", "kw": "花艺 和服 樱花 浴衣"},
        {"id": "traveler", "label": "围巾旅人", "kw": "旅人 围巾 贝雷帽 冬日"},
        {"id": "mechanic", "label": "兔耳工匠", "kw": "兔匠 兔耳 机械兔 护目镜 工匠"},
        {"id": "butler", "label": "红茶执事", "kw": "执事 红茶 西装 管家"},
    ],
    "palettes": [
        {"id": "original", "label": "原色", "swatch": "#38BDF8", "kw": "原色 默认 经典"},
        {"id": "dawn_gold", "label": "暖阳金", "swatch": "#F59E0B", "kw": "暖阳金 晨曦金 金色 暖金"},
        {"id": "glacier", "label": "晴空蓝", "swatch": "#60A5FA", "kw": "晴空蓝 冰川蓝 蓝色 天蓝 水色"},
        {"id": "sakura", "label": "樱花粉", "swatch": "#F472B6", "kw": "樱花粉 粉色 粉红"},
        {"id": "midnight", "label": "浅紫藤", "swatch": "#A78BFA", "kw": "浅紫藤 幻夜紫 紫色 薰衣草"},
        {"id": "mint", "label": "薄荷青", "swatch": "#34D399", "kw": "薄荷青 薄荷 绿色 翡翠"},
        {"id": "crimson", "label": "莓果红", "swatch": "#FB7185", "kw": "莓果红 绯红 红色"},
        {"id": "obsidian", "label": "炭灰金", "swatch": "#94A3B8", "kw": "炭灰金 曜石 黑色 暗黑"},
    ],
    "halos": [
        {"id": "none", "label": "无装饰", "kw": "无装饰 无光环 摘掉光环"},
        {"id": "gold_crown", "label": "小皇冠", "kw": "小皇冠 皇冠 星冠 黄金星冠"},
        {"id": "aqua_halo", "label": "水光环", "kw": "水光环 光环 天使环 冰晶"},
        {"id": "crimson_wings", "label": "小翅膀", "kw": "小翅膀 翅膀 恶魔翼"},
        {"id": "astrolabe", "label": "几何光轮", "kw": "几何光轮 罗盘 星象 法阵"},
        {"id": "music_ring", "label": "漂浮音符", "kw": "漂浮音符 音符 音符环 音乐"},
        {"id": "aurora_stars", "label": "双小星", "kw": "双小星 双星 极光 星星"},
        {"id": "snow_crest", "label": "小雪花", "kw": "小雪花 雪花 雪冠 冬日"},
    ],
    "companions": [
        {"id": "none", "label": "无挂件", "kw": "无挂件 无伴宠 摘掉伴宠"},
        {"id": "star_spirit", "label": "发光小球", "kw": "发光小球 星灵 浮游 精灵"},
        {"id": "lightsticks", "label": "应援双棒", "kw": "荧光棒 应援棒 双棒"},
        {"id": "milktea_pet", "label": "漂浮奶茶", "kw": "奶茶 漂浮奶茶"},
        {"id": "note_bubble", "label": "音符泡泡", "kw": "泡泡 音符泡泡"},
        {"id": "paper_crane", "label": "千纸鹤", "kw": "纸鹤 千纸鹤"},
    ],
    "actions": [
        {"id": "wave", "label": "挥手", "kw": "挥手 打招呼"},
        {"id": "dance", "label": "跳舞", "kw": "跳舞 蹦迪"},
        {"id": "cheer", "label": "应援", "kw": "应援 打call"},
        {"id": "firework", "label": "放烟花", "kw": "烟花 放烟花 庆祝"},
        {"id": "toast", "label": "干杯", "kw": "干杯 喝茶"},
        {"id": "dash", "label": "冲刺", "kw": "冲刺 跑"},
        {"id": "rest", "label": "休息", "kw": "休息 睡觉 晚安"},
    ],
}

_VALID_ARCHETYPES = {x["id"] for x in CATALOG["archetypes"]}
_VALID_PALETTES = {x["id"] for x in CATALOG["palettes"]}
_VALID_HALOS = {x["id"] for x in CATALOG["halos"]}
_VALID_COMPANIONS = {x["id"] for x in CATALOG["companions"]}

DEFAULT_CONFIG: dict[str, Any] = {
    "enabled": True,
    "access_mode": "guards_only",  # "guards_only" | "guards_and_medal" | "all"
    "min_medal_level": 10,
    "layout_mode": "roam",  # "roam" | "seated"
    "max_visible": 12,
    "idle_timeout_min": 20,
    "show_bubbles": True,
    "stage_height": 210,
}


def _default_avatar(uid_key: str, guard_level: int | None) -> dict[str, str]:
    h = int(hashlib.sha256(uid_key.encode("utf-8")).hexdigest()[:12], 16)
    archetypes = [x["id"] for x in CATALOG["archetypes"]]
    palettes = [x["id"] for x in CATALOG["palettes"]]
    halos = [x["id"] for x in CATALOG["halos"] if x["id"] != "none"]
    companions = [x["id"] for x in CATALOG["companions"] if x["id"] != "none"]

    archetype = archetypes[h % len(archetypes)]
    palette = palettes[(h >> 3) % len(palettes)]
    halo = "none"
    companion = companions[(h >> 6) % len(companions)]

    if guard_level == 1:
        archetype = "commander" if (h % 2 == 0) else "knight"
        halo = "gold_crown"
        companion = "star_spirit"
    elif guard_level == 2:
        halo = "astrolabe" if (h % 2 == 0) else "aurora_stars"
        companion = "lightsticks"
    elif guard_level == 3:
        halo = halos[(h >> 9) % len(halos)] if (h % 2 == 0) else "aqua_halo"

    return {
        "archetype": archetype,
        "palette": palette,
        "halo": halo,
        "companion": companion,
    }


def _normalize_avatar(raw: dict[str, Any] | None, uid_key: str, guard_level: int | None) -> dict[str, str]:
    base = _default_avatar(uid_key, guard_level)
    if not isinstance(raw, dict):
        return base
    if raw.get("archetype") in _VALID_ARCHETYPES:
        base["archetype"] = str(raw["archetype"])
    if raw.get("palette") in _VALID_PALETTES:
        base["palette"] = str(raw["palette"])
    if raw.get("halo") in _VALID_HALOS:
        base["halo"] = str(raw["halo"])
    if raw.get("companion") in _VALID_COMPANIONS:
        base["companion"] = str(raw["companion"])
    return base


def _random_avatar() -> dict[str, str]:
    return {
        "archetype": random.choice(CATALOG["archetypes"])["id"],
        "palette": random.choice(CATALOG["palettes"])["id"],
        "halo": random.choice(CATALOG["halos"])["id"],
        "companion": random.choice(CATALOG["companions"])["id"],
    }


class FleetLoungeModule:
    def __init__(self, data_dir: Path) -> None:
        self._path = data_dir / "fleet_profiles.json"
        self.config: dict[str, Any] = copy.deepcopy(DEFAULT_CONFIG)
        self.profiles: dict[str, dict[str, Any]] = {}
        self.roster: dict[str, dict[str, Any]] = {}
        self.present: dict[str, dict[str, Any]] = {}
        self._load()

    def _load(self) -> None:
        if not self._path.is_file():
            return
        try:
            raw = json.loads(self._path.read_text(encoding="utf-8"))
            if isinstance(raw.get("config"), dict):
                self.config.update(raw["config"])
            if isinstance(raw.get("profiles"), dict):
                for ukey, prof in raw["profiles"].items():
                    if isinstance(prof, dict):
                        prof["avatar"] = _normalize_avatar(prof.get("avatar"), ukey, prof.get("guard_level"))
                        self.profiles[ukey] = prof
        except Exception:
            pass

    def _save(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self._path.with_suffix(".tmp")
        tmp.write_text(
            json.dumps({"config": self.config, "profiles": self.profiles}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        tmp.replace(self._path)

    def update_roster(self, entries: list[dict[str, Any]]) -> None:
        new_roster: dict[str, dict[str, Any]] = {}
        for item in entries:
            uid = str(item.get("uid") or "").strip()
            if uid:
                new_roster[uid] = item
        self.roster = new_roster

    def resolve_guard_level(self, uid: str, event_guard_level: int | None) -> int | None:
        if event_guard_level in (1, 2, 3):
            return int(event_guard_level)
        if uid and uid in self.roster:
            gl = self.roster[uid].get("guard_level")
            if gl in (1, 2, 3):
                return int(gl)
        return None

    def _is_eligible(self, guard_level: int | None, medal_level: int | None) -> bool:
        mode = self.config.get("access_mode", "guards_only")
        if mode == "all":
            return True
        if guard_level in (1, 2, 3):
            return True
        if mode == "guards_and_medal":
            return int(medal_level or 0) >= int(self.config.get("min_medal_level", 10))
        return False

    def _ensure_profile(
        self,
        ukey: str,
        display_name: str,
        guard_level: int | None,
        medal_name: str | None,
        medal_level: int | None,
        avatar_url: str | None,
    ) -> dict[str, Any]:
        prof = self.profiles.get(ukey)
        if not prof:
            prof = {
                "uid_key": ukey,
                "display_name": display_name,
                "guard_level": guard_level,
                "medal_name": medal_name or "",
                "medal_level": int(medal_level or 0),
                "avatar_url": avatar_url or "",
                "custom_title": "",
                "avatar": _default_avatar(ukey, guard_level),
            }
            self.profiles[ukey] = prof
        else:
            if display_name:
                prof["display_name"] = display_name
            if guard_level in (1, 2, 3):
                prof["guard_level"] = guard_level
            if medal_name:
                prof["medal_name"] = medal_name
            if medal_level is not None:
                prof["medal_level"] = int(medal_level)
            if avatar_url:
                prof["avatar_url"] = avatar_url
            prof["avatar"] = _normalize_avatar(prof.get("avatar"), ukey, prof.get("guard_level"))
        return prof

    def _match_outfit_tokens(self, text: str, avatar: dict[str, str]) -> bool:
        changed = False
        low = text.casefold()
        slot_map = [
            ("archetypes", "archetype"),
            ("palettes", "palette"),
            ("halos", "halo"),
            ("companions", "companion"),
        ]
        for cat_key, slot_key in slot_map:
            for item in CATALOG[cat_key]:
                kws = item["kw"].split() + [item["label"].casefold(), item["id"].casefold()]
                if any(k.casefold() in low for k in kws):
                    avatar[slot_key] = item["id"]
                    changed = True
                    break
        return changed

    def _find_hug_target(self, self_ukey: str, query: str) -> tuple[str, str] | None:
        others = [(k, self.profiles[k]["display_name"]) for k in self.present if k != self_ukey and k in self.profiles]
        if not others:
            return None
        q = query.strip().casefold()
        if q:
            for k, name in others:
                if q in name.casefold():
                    return k, name
        return random.choice(others)

    def handle_event(self, event: LiveEvent) -> tuple[bool, dict[str, Any] | None]:
        if not self.config.get("enabled", True):
            return False, None
        uid = str(event.user.platform_user_id or "").strip()
        ukey = uid or f"name:{event.user.display_name.casefold()}"
        gl = self.resolve_guard_level(uid, event.user.guard_level)
        if not self._is_eligible(gl, event.user.medal_level):
            return False, None

        now = time.time()
        prof = self._ensure_profile(
            ukey,
            event.user.display_name,
            gl,
            event.user.medal_name,
            event.user.medal_level,
            event.user.avatar_url,
        )
        is_new = ukey not in self.present
        pres = self.present.get(ukey) or {
            "uid_key": ukey,
            "joined_at": now,
            "last_seen": now,
            "bubble_text": "",
            "bubble_until": 0.0,
            "speaking_until": 0.0,
            "action": "",
            "action_until": 0.0,
            "target_uid": "",
        }
        pres["last_seen"] = now
        self.present[ukey] = pres

        fx: dict[str, Any] | None = None
        if is_new or event.type == "guard":
            fx = {
                "type": "fleet_enter",
                "data": {"uid_key": ukey, "display_name": prof["display_name"], "guard_level": prof.get("guard_level")},
            }
            if event.type == "guard":
                pres["action"] = "firework"
                pres["action_until"] = now + 6.5
                pres["bubble_text"] = "欢迎入座大航海观众席 ✨"
                pres["bubble_until"] = now + 6.5

        if event.type == "danmaku":
            txt = (event.payload.text or "").strip()
            if txt in ("换装 随机", "随机换装"):
                prof["avatar"] = _random_avatar()
                pres["action"] = "firework"
                pres["action_until"] = now + 4.5
                pres["bubble_text"] = "换好了新造型 ✨"
                pres["bubble_until"] = now + 6.0
                self._save()
                return True, fx
            if txt.startswith(("换装 ", "形象 ", "配色 ", "光环 ", "伴宠 ")):
                if self._match_outfit_tokens(txt, prof["avatar"]):
                    pres["action"] = "cheer"
                    pres["action_until"] = now + 4.5
                    pres["bubble_text"] = "换装完成 ✨"
                    pres["bubble_until"] = now + 6.0
                    self._save()
                    return True, fx
            if txt == "贴贴" or txt.startswith("贴贴 "):
                target = self._find_hug_target(ukey, txt[2:])
                if target:
                    pres["action"] = "hug"
                    pres["target_uid"] = target[0]
                    pres["action_until"] = now + 6.5
                    pres["bubble_text"] = f"向 {target[1]} 飞奔贴贴 ♡"
                    pres["bubble_until"] = now + 6.5
                    return True, fx
            if txt.startswith("动作 "):
                act_q = txt[3:].strip().casefold()
                for act in CATALOG["actions"]:
                    if any(k in act_q for k in act["kw"].split()):
                        pres["action"] = act["id"]
                        pres["action_until"] = now + 5.5
                        return True, fx
            if txt:
                pres["bubble_text"] = txt[:42]
                pres["bubble_until"] = now + 6.0
                pres["speaking_until"] = now + 2.6

        elif event.type in ("gift", "super_chat"):
            pres["action"] = "firework"
            pres["action_until"] = now + 6.5
            gname = event.payload.gift_name or "SC"
            pres["bubble_text"] = f"送出 {gname} ✨"[:42]
            pres["bubble_until"] = now + 6.0

        self._save()
        return True, fx

    def update_config(self, patch: dict[str, Any]) -> dict[str, Any]:
        if "enabled" in patch:
            self.config["enabled"] = bool(patch["enabled"])
        if patch.get("access_mode") in ("guards_only", "guards_and_medal", "all"):
            self.config["access_mode"] = patch["access_mode"]
        if "min_medal_level" in patch:
            self.config["min_medal_level"] = max(1, min(40, int(patch["min_medal_level"])))
        if patch.get("layout_mode") in ("roam", "seated"):
            self.config["layout_mode"] = patch["layout_mode"]
        if "max_visible" in patch:
            self.config["max_visible"] = max(4, min(24, int(patch["max_visible"])))
        if "idle_timeout_min" in patch:
            self.config["idle_timeout_min"] = max(3, min(180, int(patch["idle_timeout_min"])))
        if "show_bubbles" in patch:
            self.config["show_bubbles"] = bool(patch["show_bubbles"])
        if "stage_height" in patch:
            self.config["stage_height"] = max(150, min(260, int(patch["stage_height"])))
        self._save()
        return self.get_state()

    def update_profile(self, uid_key: str, patch: dict[str, Any]) -> dict[str, Any]:
        prof = self.profiles.get(uid_key)
        if not prof:
            raise ValueError("未找到该席位成员档案")
        if "custom_title" in patch:
            prof["custom_title"] = str(patch["custom_title"] or "")[:16]
        if isinstance(patch.get("avatar"), dict):
            prof["avatar"] = _normalize_avatar(patch["avatar"], uid_key, prof.get("guard_level"))
        self._save()
        return self.get_state()

    def trigger_action(self, uid_key: str, action: str, bubble: str = "", target_uid: str = "") -> dict[str, Any]:
        pres = self.present.get(uid_key)
        if pres:
            now = time.time()
            if action:
                pres["action"] = str(action)
                pres["action_until"] = now + 6.0
            if target_uid:
                pres["target_uid"] = str(target_uid)
            if bubble:
                pres["bubble_text"] = str(bubble)[:42]
                pres["bubble_until"] = now + 6.0
                pres["speaking_until"] = now + 2.5
        return self.get_state()

    def demo_spawn(self) -> dict[str, Any]:
        now = time.time()
        demos = [
            ("demo-gov-1", "阿海同学", 1, "星芒", 28, "头号老粉", "今晚歌回太好听了！✨", "firework",
             {"archetype": "commander", "palette": "original", "halo": "gold_crown", "companion": "star_spirit"}),
            ("demo-adm-2", "银翼小号", 2, "星芒", 24, "打call担当", "打 call 打 call！", "dance",
             {"archetype": "virtuoso", "palette": "glacier", "halo": "music_ring", "companion": "lightsticks"}),
            ("demo-cap-3", "绵绵今天摸鱼吗", 3, "星芒", 19, "", "刚换了樱花粉和漂浮奶茶 ~", "cheer",
             {"archetype": "nekomage", "palette": "sakura", "halo": "aurora_stars", "companion": "milktea_pet"}),
            ("demo-cap-4", "夜宵点什么好", 3, "星芒", 15, "", "晚安好梦 🌙", "wave",
             {"archetype": "florist", "palette": "original", "halo": "snow_crest", "companion": "paper_crane"}),
        ]
        for ukey, name, gl, mname, mlvl, ctitle, bubble, act, av in demos:
            prof = self._ensure_profile(ukey, name, gl, mname, mlvl, "")
            prof["custom_title"] = ctitle
            prof["avatar"] = av
            self.present[ukey] = {
                "uid_key": ukey,
                "joined_at": now,
                "last_seen": now,
                "bubble_text": bubble,
                "bubble_until": now + 30.0,
                "speaking_until": now + 3.0,
                "action": act,
                "action_until": now + 10.0,
                "target_uid": "",
            }
        self._save()
        return self.get_state()

    def clear_present(self) -> dict[str, Any]:
        self.present.clear()
        return self.get_state()

    def get_state(self) -> dict[str, Any]:
        now = time.time()
        timeout_sec = int(self.config.get("idle_timeout_min", 20)) * 60
        expired = [k for k, v in self.present.items() if now - float(v.get("last_seen", 0)) > timeout_sec]
        for k in expired:
            self.present.pop(k, None)

        members: list[dict[str, Any]] = []
        for ukey, pres in self.present.items():
            prof = self.profiles.get(ukey)
            if not prof:
                continue
            active_act = pres["action"] if now < pres.get("action_until", 0) else "idle"
            members.append({
                "uid_key": ukey,
                "display_name": prof["display_name"],
                "guard_level": prof.get("guard_level"),
                "medal_name": prof.get("medal_name", ""),
                "medal_level": prof.get("medal_level", 0),
                "custom_title": prof.get("custom_title", ""),
                "avatar": _normalize_avatar(prof.get("avatar"), ukey, prof.get("guard_level")),
                "bubble_text": pres["bubble_text"] if (self.config.get("show_bubbles", True) and now < pres.get("bubble_until", 0)) else "",
                "speaking": now < pres.get("speaking_until", 0),
                "action": active_act,
                "target_uid": pres.get("target_uid", "") if active_act == "hug" else "",
                "joined_at": pres["joined_at"],
                "last_seen": pres["last_seen"],
            })

        members.sort(key=lambda m: (m["guard_level"] if m["guard_level"] in (1, 2, 3) else 9, m["joined_at"]))
        max_vis = int(self.config.get("max_visible", 12))
        return {
            "config": copy.deepcopy(self.config),
            "members": members[:max_vis],
            "roster_count": len(self.roster),
            "total_profiles": len(self.profiles),
            "catalog": CATALOG,
        }
