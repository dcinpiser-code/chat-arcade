"""Fleet Lounge (大航海专属 QQ 秀席位): Guard Presence & Customizable 2D Paper-Doll Avatars."""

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
    "hairs": [
        {"id": "short", "label": "短发", "kw": "短发"},
        {"id": "long", "label": "长直", "kw": "长直 长发"},
        {"id": "twintail", "label": "双马尾", "kw": "双马尾 马尾"},
        {"id": "curly", "label": "卷发", "kw": "卷发"},
        {"id": "wolf", "label": "狼尾", "kw": "狼尾"},
        {"id": "bun", "label": "丸子头", "kw": "丸子头 丸子"},
        {"id": "ahoge", "label": "呆毛", "kw": "呆毛"},
        {"id": "sidetail", "label": "侧马尾", "kw": "侧马尾"},
    ],
    "hair_colors": [
        {"id": "#1E2028", "label": "曜石黑", "kw": "黑发 曜石黑 黑色"},
        {"id": "#DCE4F2", "label": "星河银", "kw": "银发 星河银 银色"},
        {"id": "#F3D08B", "label": "香槟金", "kw": "金发 香槟金 金色"},
        {"id": "#F4A7C3", "label": "樱花粉", "kw": "粉发 樱花粉 粉色"},
        {"id": "#7CD4FD", "label": "冰川蓝", "kw": "蓝发 冰川蓝 蓝色 水色"},
        {"id": "#B794F6", "label": "薰衣草紫", "kw": "紫发 薰衣草紫 紫色"},
        {"id": "#EF6B73", "label": "绯红", "kw": "红发 绯红 红色"},
        {"id": "#6EE7B7", "label": "薄荷绿", "kw": "绿发 薄荷绿 绿色"},
        {"id": "#A6754B", "label": "焦糖棕", "kw": "棕发 焦糖棕 棕色"},
        {"id": "#F8FAFC", "label": "纯白", "kw": "白发 纯白 白色"},
    ],
    "outfits": [
        {"id": "captain", "label": "舰长制服", "kw": "舰长制服 制服 舰长"},
        {"id": "hoodie", "label": "星空卫衣", "kw": "星空卫衣 卫衣"},
        {"id": "suit", "label": "燕尾礼服", "kw": "燕尾礼服 礼服 西装"},
        {"id": "pajama", "label": "软萌睡衣", "kw": "软萌睡衣 睡衣"},
        {"id": "techwear", "label": "机能夹克", "kw": "机能夹克 机能 夹克"},
        {"id": "sailor", "label": "水手服", "kw": "水手服"},
        {"id": "hanfu", "label": "国风汉服", "kw": "国风汉服 汉服"},
        {"id": "mage", "label": "星象魔法袍", "kw": "魔法袍 法袍"},
    ],
    "hats": [
        {"id": "none", "label": "无", "kw": "无头饰 摘掉"},
        {"id": "cat_ears", "label": "猫耳", "kw": "猫耳 猫猫"},
        {"id": "bunny_ears", "label": "兔耳", "kw": "兔耳 兔子"},
        {"id": "mecha_bunny", "label": "机械兔耳", "kw": "机械兔耳 机械兔"},
        {"id": "crown", "label": "皇冠", "kw": "皇冠"},
        {"id": "captain_hat", "label": "舰长帽", "kw": "舰长帽"},
        {"id": "halo", "label": "光环", "kw": "光环 天使环"},
        {"id": "headphones", "label": "降噪耳机", "kw": "耳机 降噪耳机"},
        {"id": "ribbon", "label": "蝴蝶结", "kw": "蝴蝶结"},
        {"id": "devil_horns", "label": "小恶魔角", "kw": "恶魔角 小恶魔角"},
    ],
    "exprs": [
        {"id": "smile", "label": "微笑", "kw": "微笑"},
        {"id": "star", "label": "星星眼", "kw": "星星眼"},
        {"id": "cool", "label": "墨镜", "kw": "墨镜 酷"},
        {"id": "shy", "label": "害羞", "kw": "害羞 脸红"},
        {"id": "happy", "label": "眯眼笑", "kw": "眯眼笑 开心"},
        {"id": "wow", "label": "惊讶", "kw": "惊讶"},
        {"id": "sleepy", "label": "困困", "kw": "困困 睡觉"},
        {"id": "smug", "label": "傲娇", "kw": "傲娇"},
    ],
    "props": [
        {"id": "lightstick", "label": "荧光棒", "kw": "荧光棒 应援棒"},
        {"id": "milktea", "label": "奶茶", "kw": "奶茶"},
        {"id": "mic", "label": "麦克风", "kw": "麦克风 话筒"},
        {"id": "wand", "label": "星星魔杖", "kw": "魔杖 星星魔杖"},
        {"id": "cat_plush", "label": "小猫玩偶", "kw": "小猫玩偶 玩偶"},
        {"id": "gamepad", "label": "游戏手柄", "kw": "手柄 游戏手柄"},
        {"id": "coffee", "label": "咖啡", "kw": "咖啡"},
        {"id": "sign", "label": "应援牌", "kw": "应援牌"},
    ],
    "actions": [
        {"id": "wave", "label": "挥手", "kw": "挥手"},
        {"id": "dance", "label": "跳舞", "kw": "跳舞"},
        {"id": "spin", "label": "转圈", "kw": "转圈"},
        {"id": "heart", "label": "比心", "kw": "比心"},
        {"id": "cheer", "label": "应援", "kw": "应援"},
        {"id": "sleep", "label": "睡觉", "kw": "睡觉 晚安"},
    ],
}

DEFAULT_CONFIG: dict[str, Any] = {
    "enabled": True,
    "access_mode": "guards_only",  # "guards_only" | "guards_and_medal" | "all"
    "min_medal_level": 10,
    "layout_mode": "roam",  # "roam" | "seated"
    "max_visible": 12,
    "idle_timeout_min": 20,
    "show_bubbles": True,
    "stage_height": 185,
}


def _default_avatar(uid_key: str, guard_level: int | None) -> dict[str, str]:
    h = int(hashlib.sha256(uid_key.encode("utf-8")).hexdigest()[:12], 16)
    hairs = [x["id"] for x in CATALOG["hairs"]]
    colors = [x["id"] for x in CATALOG["hair_colors"]]
    outfits = [x["id"] for x in CATALOG["outfits"]]
    hats = [x["id"] for x in CATALOG["hats"]]
    exprs = [x["id"] for x in CATALOG["exprs"]]
    props = [x["id"] for x in CATALOG["props"]]

    hat = hats[h % len(hats)]
    outfit = outfits[(h >> 4) % len(outfits)]
    prop = props[(h >> 8) % len(props)]
    if guard_level == 1:
        hat = "crown"
        outfit = "suit"
    elif guard_level == 2:
        hat = "captain_hat" if (h % 2 == 0) else "halo"
        outfit = "captain"
    elif guard_level == 3:
        outfit = "captain" if (h % 3 == 0) else outfit
        prop = "lightstick" if (h % 2 == 0) else prop

    return {
        "hair": hairs[(h >> 2) % len(hairs)],
        "hair_color": colors[(h >> 6) % len(colors)],
        "outfit": outfit,
        "hat": hat,
        "expr": exprs[(h >> 10) % len(exprs)],
        "prop": prop,
    }


def _random_avatar() -> dict[str, str]:
    return {
        "hair": random.choice(CATALOG["hairs"])["id"],
        "hair_color": random.choice(CATALOG["hair_colors"])["id"],
        "outfit": random.choice(CATALOG["outfits"])["id"],
        "hat": random.choice(CATALOG["hats"])["id"],
        "expr": random.choice(CATALOG["exprs"])["id"],
        "prop": random.choice(CATALOG["props"])["id"],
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
                self.profiles = raw["profiles"]
        except Exception:
            pass

    def _save(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self._path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"config": self.config, "profiles": self.profiles}, ensure_ascii=False, indent=2), encoding="utf-8")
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

    def _ensure_profile(self, ukey: str, display_name: str, guard_level: int | None, medal_name: str | None, medal_level: int | None, avatar_url: str | None) -> dict[str, Any]:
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
        return prof

    def _match_outfit_tokens(self, text: str, avatar: dict[str, str]) -> bool:
        changed = False
        low = text.casefold()
        slot_map = [
            ("hairs", "hair"),
            ("hair_colors", "hair_color"),
            ("outfits", "outfit"),
            ("hats", "hat"),
            ("exprs", "expr"),
            ("props", "prop"),
        ]
        for cat_key, slot_key in slot_map:
            for item in CATALOG[cat_key]:
                kws = item["kw"].split() + [item["label"].casefold(), item["id"].casefold()]
                if any(k.casefold() in low for k in kws):
                    avatar[slot_key] = item["id"]
                    changed = True
                    break
        return changed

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
                pres["action"] = "cheer"
                pres["action_until"] = now + 6.5
                pres["bubble_text"] = "荣登大航海席位 ✨"
                pres["bubble_until"] = now + 6.5

        if event.type == "danmaku":
            txt = (event.payload.text or "").strip()
            if txt in ("换装 随机", "随机换装"):
                prof["avatar"] = _random_avatar()
                pres["action"] = "spin"
                pres["action_until"] = now + 4.0
                pres["bubble_text"] = "换了一套新造型 ✨"
                pres["bubble_until"] = now + 6.0
                self._save()
                return True, fx
            if txt.startswith(("换装 ", "发色 ", "发型 ", "服装 ", "头饰 ", "表情 ", "道具 ")):
                if self._match_outfit_tokens(txt, prof["avatar"]):
                    pres["action"] = "spin"
                    pres["action_until"] = now + 4.0
                    pres["bubble_text"] = "换装成功 ✨"
                    pres["bubble_until"] = now + 6.0
                    self._save()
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
            pres["action"] = "cheer"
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
            self.config["stage_height"] = max(130, min(240, int(patch["stage_height"])))
        self._save()
        return self.get_state()

    def update_profile(self, uid_key: str, patch: dict[str, Any]) -> dict[str, Any]:
        prof = self.profiles.get(uid_key)
        if not prof:
            raise ValueError("未找到该席位成员档案")
        if "custom_title" in patch:
            prof["custom_title"] = str(patch["custom_title"] or "")[:16]
        if isinstance(patch.get("avatar"), dict):
            av = prof["avatar"]
            for k in ("hair", "hair_color", "outfit", "hat", "expr", "prop"):
                if k in patch["avatar"]:
                    av[k] = str(patch["avatar"][k])
        self._save()
        return self.get_state()

    def trigger_action(self, uid_key: str, action: str, bubble: str = "") -> dict[str, Any]:
        pres = self.present.get(uid_key)
        if pres:
            now = time.time()
            if action:
                pres["action"] = str(action)
                pres["action_until"] = now + 5.5
            if bubble:
                pres["bubble_text"] = str(bubble)[:42]
                pres["bubble_until"] = now + 6.0
                pres["speaking_until"] = now + 2.5
        return self.get_state()

    def demo_spawn(self) -> dict[str, Any]:
        now = time.time()
        demos = [
            ("demo-gov-1", "星海总督大人", 1, "星芒", 28, "总督降临", "今晚歌回太好听了！✨", "cheer",
             {"hair": "long", "hair_color": "#F3D08B", "outfit": "suit", "hat": "crown", "expr": "star", "prop": "wand"}),
            ("demo-adm-2", "银翼提督", 2, "星芒", 24, "提督护航", "打 call 打 call！", "dance",
             {"hair": "wolf", "hair_color": "#DCE4F2", "outfit": "captain", "hat": "captain_hat", "expr": "cool", "prop": "lightstick"}),
            ("demo-cap-3", "软绵舰长酱", 3, "星芒", 19, "", "刚换了机械兔耳和奶茶 ~", "wave",
             {"hair": "twintail", "hair_color": "#F4A7C3", "outfit": "sailor", "hat": "mecha_bunny", "expr": "happy", "prop": "milktea"}),
            ("demo-cap-4", "深夜听歌猫", 3, "星芒", 15, "", "晚安好梦 🌙", "heart",
             {"hair": "short", "hair_color": "#7CD4FD", "outfit": "hoodie", "hat": "headphones", "expr": "smile", "prop": "coffee"}),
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
            members.append({
                "uid_key": ukey,
                "display_name": prof["display_name"],
                "guard_level": prof.get("guard_level"),
                "medal_name": prof.get("medal_name", ""),
                "medal_level": prof.get("medal_level", 0),
                "custom_title": prof.get("custom_title", ""),
                "avatar": prof["avatar"],
                "bubble_text": pres["bubble_text"] if (self.config.get("show_bubbles", True) and now < pres.get("bubble_until", 0)) else "",
                "speaking": now < pres.get("speaking_until", 0),
                "action": pres["action"] if now < pres.get("action_until", 0) else "idle",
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
