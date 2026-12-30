"""Gift / SC / Guard visual & audio rule engine (never alters raffle fairness)."""

from __future__ import annotations

from collections import deque
import time
from typing import Any
import uuid

from ..core.models import LiveEvent
from ..core.storage import LocalStore

GUARD_NAMES = {1: "总督", 2: "提督", 3: "舰长"}


def _safe_format_banner(template: str, event: LiveEvent, count: int) -> str:
    glevel = event.payload.guard_level or 0
    gift_label = event.payload.gift_name or (GUARD_NAMES.get(glevel, "大航海") if event.type == "guard" else "醒目留言")
    values = {
        "{user}": event.user.display_name,
        "{gift}": gift_label,
        "{count}": str(count),
        "{price}": f"{event.payload.price_cny:.2f}" if event.payload.price_cny is not None else "",
        "{text}": (event.payload.super_chat_text or event.payload.text or "")[:500],
    }
    out = template or "谢谢 {user} 的支持！"
    for k, v in values.items():
        out = out.replace(k, v)
    return out


class GiftRulesEngine:
    def __init__(self, store: LocalStore) -> None:
        self._store = store
        self._rules: list[dict[str, Any]] = self._store.get_gift_rules()
        self._last_trigger_ms: dict[str, int] = {}
        self._minute_hits: dict[str, deque[int]] = {}
        self._merge_state: dict[str, dict[str, Any]] = {}
        self._recent_triggers: deque[dict[str, Any]] = deque(maxlen=25)

    def get_rules(self) -> list[dict[str, Any]]:
        return self._rules

    def save_rules(self, rules: list[dict[str, Any]]) -> list[dict[str, Any]]:
        cleaned: list[dict[str, Any]] = []
        for r in rules:
            rid = str(r.get("id") or f"rule-{uuid.uuid4().hex[:8]}")
            cleaned.append(
                {
                    "id": rid,
                    "name": str(r.get("name") or "未命名规则").strip()[:60],
                    "enabled": bool(r.get("enabled", False)),
                    "match_type": str(r.get("match_type") or "gift_name"),
                    "gift_name": str(r.get("gift_name") or "").strip(),
                    "gift_id": int(r["gift_id"]) if r.get("gift_id") not in (None, "") else None,
                    "min_price_cny": float(r.get("min_price_cny") or 0.0),
                    "guard_level": int(r["guard_level"]) if r.get("guard_level") not in (None, "") else None,
                    "effect": str(r.get("effect") or "confetti"),
                    "display_mode": str(r.get("display_mode") or ("corner_combo" if r.get("effect") in ("combo_toast", "banner") else "fullscreen")),
                    "safe_center": bool(r.get("safe_center", True)),
                    "banner_text": str(r.get("banner_text") or "谢谢 {user} 送出的 {gift} ×{count}！")[:400],
                    "sticker": str(r.get("sticker") or "").strip() or None,
                    "media_file": str(r.get("media_file") or "").strip() or None,
                    "audio_file": str(r.get("audio_file") or "").strip() or None,
                    "cooldown_ms": max(0, int(r.get("cooldown_ms") or 0)),
                    "merge_window_ms": max(0, int(r.get("merge_window_ms") or 0)),
                    "max_per_minute": max(1, min(int(r.get("max_per_minute") or 20), 120)),
                    "duration_ms": max(1000, min(int(r.get("duration_ms") or 3500), 15000)),
                }
            )
        self._rules = cleaned
        self._store.save_gift_rules(cleaned)
        return self._rules

    def _matches(self, rule: dict[str, Any], event: LiveEvent) -> bool:
        mtype = rule.get("match_type")
        if mtype == "super_chat":
            return event.type == "super_chat"
        if mtype == "guard":
            if event.type != "guard":
                return False
            req_lvl = rule.get("guard_level")
            if req_lvl not in (None, "", 0) and event.payload.guard_level is not None:
                return int(event.payload.guard_level) == int(req_lvl)
            return True
        if event.type != "gift":
            return False
        if mtype == "any":
            return True
        if mtype == "gift_id":
            return rule.get("gift_id") is not None and event.payload.gift_id == int(rule["gift_id"])
        if mtype == "gift_name":
            target = (rule.get("gift_name") or "").strip().casefold()
            actual = (event.payload.gift_name or "").strip().casefold()
            return bool(target) and actual == target
        if mtype == "min_price":
            if event.payload.paid is not True or event.payload.price_cny is None:
                return False
            return event.payload.price_cny >= float(rule.get("min_price_cny") or 0.0)
        return False

    def evaluate(self, event: LiveEvent, force_preview: bool = False) -> list[dict[str, Any]]:
        if event.type not in ("gift", "super_chat", "guard"):
            return []
        now = int(time.time() * 1000)
        fired: list[dict[str, Any]] = []
        specific_rules = [r for r in self._rules if r.get("match_type") != "any"]
        any_rules = [r for r in self._rules if r.get("match_type") == "any"]
        specific_gift_matched = False

        for rule in specific_rules + any_rules:
            if not force_preview and not rule.get("enabled"):
                continue
            if not force_preview and rule.get("match_type") == "any" and event.type == "gift" and specific_gift_matched:
                continue
            if not force_preview and not self._matches(rule, event):
                continue
            if event.type == "gift" and rule.get("match_type") != "any":
                specific_gift_matched = True
            rid = rule["id"]
            if not force_preview:
                # Per-minute cap
                hits = self._minute_hits.setdefault(rid, deque())
                while hits and now - hits[0] > 60_000:
                    hits.popleft()
                if len(hits) >= int(rule.get("max_per_minute", 20)):
                    continue

                # Cooldown
                last = self._last_trigger_ms.get(rid, 0)
                if now - last < int(rule.get("cooldown_ms", 0)):
                    # Still allow combo accumulation if within merge window
                    mwin = int(rule.get("merge_window_ms", 0))
                    mkey = f"{rid}:{event.user.stable_id or event.user.display_name}:{event.payload.gift_name or event.type}"
                    ms = self._merge_state.get(mkey)
                    if mwin > 0 and ms and now - ms["at"] <= mwin:
                        ms["count"] += max(1, int(event.payload.gift_count or 1))
                        ms["at"] = now
                    continue

                self._last_trigger_ms[rid] = now
                hits.append(now)

            # Combo merge count
            if len(self._merge_state) > 200:
                expired = [k for k, v in self._merge_state.items() if now - v["at"] > 60_000]
                for k in expired:
                    self._merge_state.pop(k, None)
            raw_count = max(1, int(event.payload.gift_count or 1))
            mwin = int(rule.get("merge_window_ms", 0))
            mkey = f"{rid}:{event.user.stable_id or event.user.display_name}:{event.payload.gift_name or event.type}"
            if mwin > 0 and not force_preview:
                prev = self._merge_state.get(mkey)
                if prev and now - prev["at"] <= mwin:
                    merged_count = prev["count"] + raw_count
                else:
                    merged_count = raw_count
                self._merge_state[mkey] = {"count": merged_count, "at": now}
            else:
                merged_count = raw_count

            captain_serial = (self._store.next_captain_serial() if not force_preview else 18) if event.type == "guard" else None
            trigger = {
                "trigger_id": uuid.uuid4().hex[:12],
                "rule_id": rid,
                "rule_name": rule["name"],
                "effect": rule["effect"],
                "display_mode": rule.get("display_mode") or ("corner_combo" if rule["effect"] in ("combo_toast", "banner") else "fullscreen"),
                "safe_center": bool(rule.get("safe_center", True)),
                "text": _safe_format_banner(rule["banner_text"], event, merged_count),
                "super_chat_text": (event.payload.super_chat_text or event.payload.text or "")[:500],
                "guard_level": event.payload.guard_level,
                "avatar_url": event.user.avatar_url,
                "medal_name": event.user.medal_name,
                "medal_level": event.user.medal_level,
                "captain_serial": captain_serial,
                "sticker": rule.get("sticker"),
                "media_file": rule.get("media_file"),
                "audio_file": rule.get("audio_file"),
                "duration_ms": rule.get("duration_ms", 3500),
                "user_name": event.user.display_name,
                "event_type": event.type,
                "gift_name": event.payload.gift_name,
                "count": merged_count,
                "price_cny": event.payload.price_cny,
                "triggered_at": now,
            }
            self._recent_triggers.append(trigger)
            fired.append(trigger)
        return fired

    def get_recent(self) -> list[dict[str, Any]]:
        return list(self._recent_triggers)
