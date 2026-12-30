"""Marshmallow / Viewer Q&A Box (观众棉花糖提问箱) module."""

from __future__ import annotations

import re
import time
from typing import Any
import uuid

from ..core.models import LiveEvent
from ..core.storage import LocalStore


def _normalize_text(text: str, limit: int = 5000) -> str:
    s = (text or "").replace("\r\n", "\n").replace("\r", "\n")
    s = re.sub(r"\n{3,}", "\n\n", s).strip()
    return s[:limit]


class MarshmallowModule:
    """Collects viewer questions/requests via danmaku and pins selected cards to OBS."""

    def __init__(self, store: LocalStore) -> None:
        self._store = store
        self.items: list[dict[str, Any]] = []
        self.active_card: dict[str, Any] | None = None
        self.active_stamp: dict[str, Any] | None = None
        self.done_count: int = 0
        self._last_at: dict[str, float] = {}
        self.display_state: dict[str, Any] = {
            "font_size": 22,
            "auto_scroll": False,
            "scroll_speed": 28,
            "scroll_offset": 0,
            "fill_viewport": False,
        }

    def get_config(self) -> dict[str, Any]:
        return self._store.get_marshmallow_config()

    def update_config(self, patch: dict[str, Any]) -> dict[str, Any]:
        clean = dict(patch)
        if "keywords" in clean and isinstance(clean["keywords"], str):
            clean["keywords"] = [x.strip() for x in clean["keywords"].replace("，", ",").split(",") if x.strip()]
        if "min_medal_level" in clean:
            clean["min_medal_level"] = max(0, int(clean["min_medal_level"]))
        if "cooldown_sec" in clean:
            clean["cooldown_sec"] = max(0, min(int(clean["cooldown_sec"]), 300))
        if "max_queue" in clean:
            clean["max_queue"] = max(5, min(int(clean["max_queue"]), 200))
        self._store.save_marshmallow_config(clean)
        return self.get_state()

    def handle_event(self, event: LiveEvent, blocked_words: list[str] | None = None) -> bool:
        cfg = self.get_config()
        if not cfg.get("enabled", True) or event.type != "danmaku":
            return False
        raw = (event.payload.text or "").replace("\u3000", " ").strip()
        if not raw:
            return False
        if blocked_words and any(bw.casefold() in raw.casefold() for bw in blocked_words if bw):
            return False

        keywords = [str(k).strip() for k in (cfg.get("keywords") or ["提问", "棉花糖", "点单"]) if str(k).strip()]
        matched_kw = None
        body = ""
        lower = raw.casefold()
        for kw in keywords:
            kl = kw.casefold()
            if lower.startswith(kl + " ") or (len(lower) > len(kl) and lower.startswith(kl) and raw[len(kw)] in " :："):
                matched_kw = kw
                body = _normalize_text(raw[len(kw):].lstrip(" :："), 5000)
                break
        if not matched_kw or len(body) < 2:
            return False

        min_medal = int(cfg.get("min_medal_level") or 0)
        if min_medal > 0 and not event.user.guard_level and (event.user.medal_level or 0) < min_medal:
            return False

        if len(self.items) >= int(cfg.get("max_queue") or 60):
            return False

        ukey = event.user.stable_id or f"name:{event.user.display_name.casefold()}"
        now_s = time.monotonic()
        cd = int(cfg.get("cooldown_sec") or 15)
        if cd > 0 and (now_s - self._last_at.get(ukey, -9999.0)) < cd:
            return False
        self._last_at[ukey] = now_s

        self.items.append(
            {
                "id": uuid.uuid4().hex[:10],
                "user_name": event.user.display_name,
                "guard_level": event.user.guard_level,
                "medal_level": event.user.medal_level,
                "keyword": matched_kw,
                "text": body,
                "received_at": event.occurred_at,
                "status": "pending",
            }
        )
        return True

    def add_manual(self, user_name: str, text: str) -> dict[str, Any]:
        clean_text = _normalize_text(text, 5000)
        if not clean_text:
            raise ValueError("棉花糖内容不能为空")
        self.items.append(
            {
                "id": uuid.uuid4().hex[:10],
                "user_name": (user_name or "匿名观众").strip()[:24],
                "guard_level": None,
                "medal_level": None,
                "keyword": "手动",
                "text": clean_text,
                "received_at": int(time.time() * 1000),
                "status": "pending",
            }
        )
        return self.get_state()

    def import_batch(self, lines: list[str] | str, source_label: str = "外站导入", mode: str = "paragraph") -> dict[str, Any]:
        cfg = self.get_config()
        max_q = int(cfg.get("max_queue", 60))
        added = 0
        now_ms = int(time.time() * 1000)
        if isinstance(lines, str):
            raw_s = lines.replace("\r\n", "\n").replace("\r", "\n")
            if mode == "line":
                chunks = [ln for ln in raw_s.splitlines() if ln.strip()]
            else:
                chunks = [blk for blk in re.split(r"\n\s*\n", raw_s) if blk.strip()]
        else:
            chunks = [str(x or "") for x in lines]
        for raw in chunks:
            clean = _normalize_text(raw, 5000)
            if not clean:
                continue
            if len(self.items) >= max_q:
                break
            self.items.append(
                {
                    "id": uuid.uuid4().hex[:10],
                    "user_name": (source_label or "外站导入").strip()[:24],
                    "guard_level": None,
                    "medal_level": None,
                    "keyword": "导入",
                    "text": clean,
                    "received_at": now_ms + added,
                    "status": "pending",
                }
            )
            added += 1
        return {"added": added, "state": self.get_state()}

    def pin(self, mid: str) -> dict[str, Any]:
        for it in self.items:
            if it["id"] == mid:
                if self.active_card and self.active_card.get("id") != mid:
                    for old in self.items:
                        if old["id"] == self.active_card.get("id"):
                            old["status"] = "done"
                it["status"] = "pinned"
                self.active_card = dict(it)
                self.active_stamp = None
                return self.get_state()
        raise ValueError("未找到该条棉花糖")

    def dismiss_active(self) -> dict[str, Any]:
        if self.active_card:
            aid = self.active_card.get("id")
            self.items = [it for it in self.items if it["id"] != aid]
            self.active_card = None
            self.active_stamp = None
            self.done_count += 1
        return self.get_state()

    def remove(self, mid: str) -> dict[str, Any]:
        self.items = [it for it in self.items if it["id"] != mid]
        if self.active_card and self.active_card.get("id") == mid:
            self.active_card = None
            self.active_stamp = None
        return self.get_state()

    def clear(self) -> dict[str, Any]:
        self.items.clear()
        self.active_card = None
        self.active_stamp = None
        return self.get_state()

    def set_stamp(self, stamp_id: str, label: str, style: str = "pink", emote_url: str = "") -> dict[str, Any]:
        self.active_stamp = {
            "id": str(stamp_id or "good")[:24],
            "label": str(label or "好问题")[:16],
            "style": str(style or "pink")[:16],
            "emote_url": str(emote_url or "")[:240],
            "at": int(time.time() * 1000),
        }
        return self.get_state()

    def clear_stamp(self) -> dict[str, Any]:
        self.active_stamp = None
        return self.get_state()

    def edit_item(self, mid: str, text: str, user_name: str = "") -> dict[str, Any]:
        clean_text = _normalize_text(text, 5000)
        if not clean_text:
            raise ValueError("棉花糖内容不能为空")
        for it in self.items:
            if it["id"] == mid:
                it["text"] = clean_text
                if user_name.strip():
                    it["user_name"] = user_name.strip()[:24]
                if self.active_card and self.active_card.get("id") == mid:
                    self.active_card = dict(it)
                return self.get_state()
        raise ValueError("未找到该条棉花糖")

    def update_display(self, patch: dict[str, Any]) -> dict[str, Any]:
        if "font_size" in patch:
            self.display_state["font_size"] = max(14, min(int(patch["font_size"]), 48))
        if "auto_scroll" in patch:
            self.display_state["auto_scroll"] = bool(patch["auto_scroll"])
        if "scroll_speed" in patch:
            self.display_state["scroll_speed"] = max(8, min(int(patch["scroll_speed"]), 120))
        if "scroll_offset" in patch:
            self.display_state["scroll_offset"] = max(0, int(patch["scroll_offset"]))
        if "fill_viewport" in patch:
            self.display_state["fill_viewport"] = bool(patch["fill_viewport"])
        return self.get_state()

    def get_state(self) -> dict[str, Any]:
        return {
            "config": self.get_config(),
            "active_card": self.active_card,
            "active_stamp": self.active_stamp,
            "items": list(self.items),
            "done_count": self.done_count,
            "display": dict(self.display_state),
        }
