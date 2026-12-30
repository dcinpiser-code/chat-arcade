"""Companion Check-in (娱乐陪伴签到) & Smart Welcome/Follow Announcer.

Strictly entertainment-only companionship titles & streaks: never convertible
to cash, prizes, or raffle probability weights.
"""

from __future__ import annotations

from collections import deque
import datetime
import time
from typing import Any
import uuid

from ..core.models import LiveEvent
from ..core.storage import LocalStore


def _companion_title(points: int, titles: list[str] | None = None) -> str:
    t = titles if (titles and len(titles) >= 5) else ["初遇微光", "元气新星", "星海旅人", "璀璨挚友", "永恒守护星"]
    if points >= 500:
        return f"👑 {t[4]}"
    if points >= 200:
        return f"✨ {t[3]}"
    if points >= 80:
        return f"🌸 {t[2]}"
    if points >= 30:
        return f"☁️ {t[1]}"
    return f"🫧 {t[0]}"


class CheckInAnnouncerModule:
    def __init__(self, store: LocalStore) -> None:
        self._store = store
        self._records: dict[str, dict[str, Any]] = self._store.get_checkin_records()
        self._last_announce_ms: int = 0
        self._recent_notices: deque[dict[str, Any]] = deque(maxlen=20)

    def get_config(self) -> dict[str, Any]:
        return self._store.get_announcer_config()

    def update_config(self, patch: dict[str, Any]) -> dict[str, Any]:
        self._store.save_announcer_config(patch)
        return self.get_state()

    def clear_records(self) -> dict[str, Any]:
        self._records = {}
        self._store.save_checkin_records({})
        return self.get_state()

    def handle_event(self, event: LiveEvent) -> dict[str, Any] | None:
        """Returns an overlay toast announcement dict if triggered, else None."""
        cfg = self.get_config()
        now_ms = int(time.time() * 1000)

        # 1. Daily companion check-in
        if event.type == "danmaku" and cfg.get("checkin_enabled", True):
            kw = str(cfg.get("checkin_keyword") or "签到").strip().casefold()
            txt = (event.payload.text or "").strip().casefold()
            if txt in (kw, "打卡"):
                ukey = event.user.stable_id or f"name:{event.user.display_name.casefold()}"
                today = datetime.date.today().isoformat()
                yesterday = (datetime.date.today() - datetime.timedelta(days=1)).isoformat()
                rec = self._records.get(ukey) or {
                    "display_name": event.user.display_name,
                    "points": 0,
                    "streak": 0,
                    "total_days": 0,
                    "last_date": "",
                }
                rec["display_name"] = event.user.display_name
                if rec.get("last_date") == today:
                    return None  # Silently ignore duplicate same-day check-in to avoid spam

                rec["streak"] = (int(rec.get("streak") or 0) + 1) if rec.get("last_date") == yesterday else 1
                rec["total_days"] = int(rec.get("total_days") or 0) + 1
                gained = 10 + min(15, (rec["streak"] - 1) * 3)
                rec["points"] = int(rec.get("points") or 0) + gained
                rec["last_date"] = today
                self._records[ukey] = rec
                self._store.save_checkin_records(self._records)

                title = _companion_title(rec["points"])
                notice = {
                    "id": uuid.uuid4().hex[:10],
                    "kind": "checkin",
                    "user_name": event.user.display_name,
                    "text": f"📅 {event.user.display_name} 签到成功！连续 {rec['streak']} 天 · {title}（+{gained} 陪伴星）",
                    "at": now_ms,
                }
                self._recent_notices.append(notice)
                return notice

        # Rate-limit automatic welcome / follow notices
        cooldown = max(500, int(cfg.get("cooldown_ms") or 4000))
        if now_ms - self._last_announce_ms < cooldown:
            return None

        if event.type == "enter" and cfg.get("welcome_enabled"):
            if cfg.get("welcome_guard_only") and not event.user.guard_level:
                return None
            min_m = int(cfg.get("welcome_min_medal") or 0)
            if min_m > 0 and not event.user.guard_level and (event.user.medal_level or 0) < min_m:
                return None
            self._last_announce_ms = now_ms
            tmpl = str(cfg.get("welcome_template") or "欢迎 {user} 来到直播间 ✨")
            notice = {
                "id": uuid.uuid4().hex[:10],
                "kind": "welcome",
                "user_name": event.user.display_name,
                "text": tmpl.replace("{user}", event.user.display_name),
                "at": now_ms,
            }
            self._recent_notices.append(notice)
            return notice

        if event.type == "follow" and cfg.get("follow_thanks_enabled"):
            self._last_announce_ms = now_ms
            tmpl = str(cfg.get("follow_template") or "谢谢 {user} 的关注 💖")
            notice = {
                "id": uuid.uuid4().hex[:10],
                "kind": "follow",
                "user_name": event.user.display_name,
                "text": tmpl.replace("{user}", event.user.display_name),
                "at": now_ms,
            }
            self._recent_notices.append(notice)
            return notice

        return None

    def get_state(self) -> dict[str, Any]:
        ranked = sorted(
            self._records.values(),
            key=lambda r: (int(r.get("points") or 0), int(r.get("total_days") or 0)),
            reverse=True,
        )[:30]
        leaderboard = [
            {
                "rank": idx + 1,
                "display_name": r.get("display_name", "观众"),
                "points": int(r.get("points") or 0),
                "streak": int(r.get("streak") or 0),
                "total_days": int(r.get("total_days") or 0),
                "title": _companion_title(int(r.get("points") or 0)),
                "last_date": r.get("last_date", ""),
            }
            for idx, r in enumerate(ranked)
        ]
        return {
            "config": self.get_config(),
            "total_users": len(self._records),
            "leaderboard": leaderboard,
            "recent_notices": list(self._recent_notices),
        }
