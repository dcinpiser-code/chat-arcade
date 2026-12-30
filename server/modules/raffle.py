"""Raffle (弹幕抽奖) state machine with cryptographic randomness and reroll auditing."""

from __future__ import annotations

import csv
import io
import secrets
import time
from typing import Any
import uuid

from .. import __version__
from ..core.models import LiveEvent
from ..core.storage import LocalStore

_SYS_RNG = secrets.SystemRandom()


def _normalize_text(text: str, case_sensitive: bool) -> str:
    s = text.replace("\u3000", " ").strip()
    return s if case_sensitive else s.casefold()


class RaffleModule:
    def __init__(self, store: LocalStore) -> None:
        self._store = store
        self.state: str = "idle"  # idle | collecting | drawing | completed | cancelled
        self.raffle_id: str = ""
        self.config: dict[str, Any] = self._default_config()
        self.participants: dict[str, dict[str, Any]] = {}  # key -> entry
        self.winners: list[dict[str, Any]] = []
        self.past_winner_keys: set[str] = set()
        self.reroll_logs: list[dict[str, Any]] = []
        self.started_at: int | None = None
        self.ends_at: int | None = None
        self.completed_at: int | None = None
        self.identity_warning: str | None = None

    @staticmethod
    def _default_config() -> dict[str, Any]:
        return {
            "title": "直播间弹幕抽奖",
            "keyword": "抽奖",
            "match_mode": "contains",  # "exact" | "contains"
            "case_sensitive": False,
            "winner_count": 1,
            "duration_sec": 60,
            "min_medal_level": 0,
            "guard_only": False,
            "exclude_names": [],
            "no_repeat_winners": True,
        }

    def start(self, config: dict[str, Any] | None = None) -> dict[str, Any]:
        cfg = self._default_config()
        if config:
            for k in cfg:
                if k in config:
                    cfg[k] = config[k]
        cfg["winner_count"] = max(1, min(int(cfg["winner_count"]), 100))
        cfg["duration_sec"] = max(0, min(int(cfg["duration_sec"]), 3600))
        cfg["min_medal_level"] = max(0, int(cfg["min_medal_level"]))
        cfg["keyword"] = str(cfg["keyword"]).strip() or "抽奖"
        cfg["title"] = str(cfg["title"]).strip() or "直播间弹幕抽奖"
        if isinstance(cfg["exclude_names"], str):
            cfg["exclude_names"] = [x.strip() for x in cfg["exclude_names"].splitlines() if x.strip()]

        self.config = cfg
        self.raffle_id = uuid.uuid4().hex[:12]
        self.participants = {}
        self.winners = []
        self.reroll_logs = []
        self.identity_warning = None
        self.state = "collecting"
        now = int(time.time() * 1000)
        self.started_at = now
        self.ends_at = (now + cfg["duration_sec"] * 1000) if cfg["duration_sec"] > 0 else None
        self.completed_at = None
        return self.get_state()

    def stop_collecting(self) -> dict[str, Any]:
        if self.state == "collecting":
            self.state = "drawing"
            self.ends_at = int(time.time() * 1000)
        return self.get_state()

    def cancel(self) -> dict[str, Any]:
        if self.state in ("collecting", "drawing"):
            self.state = "cancelled"
            self.completed_at = int(time.time() * 1000)
        return self.get_state()

    def reset(self) -> dict[str, Any]:
        self.state = "idle"
        self.participants = {}
        self.winners = []
        self.reroll_logs = []
        self.started_at = None
        self.ends_at = None
        self.completed_at = None
        self.identity_warning = None
        return self.get_state()

    def tick(self) -> bool:
        """Auto-close collection when countdown expires. Returns True if state changed."""
        if self.state == "collecting" and self.ends_at is not None and int(time.time() * 1000) >= self.ends_at:
            self.state = "drawing"
            return True
        return False

    def handle_event(self, event: LiveEvent) -> bool:
        if self.state != "collecting" or event.type != "danmaku":
            return False
        text = event.payload.text or ""
        kw = _normalize_text(self.config["keyword"], bool(self.config["case_sensitive"]))
        msg = _normalize_text(text, bool(self.config["case_sensitive"]))
        matched = msg == kw if self.config["match_mode"] == "exact" else kw in msg
        if not matched:
            return False

        user = event.user
        # Exclude list check (merge per-raffle & global exclude_users)
        global_excludes = self._store.get_settings().get("exclude_users") or []
        excludes = {str(n).casefold() for n in [*self.config.get("exclude_names", []), *global_excludes] if n}
        if user.display_name.casefold() in excludes or (user.platform_user_id and user.platform_user_id in excludes):
            return False

        # Guard & medal filters (only enforced when rule enabled)
        if self.config["guard_only"] and not user.guard_level:
            return False
        if self.config["min_medal_level"] > 0:
            lvl = user.medal_level or 0
            if lvl < self.config["min_medal_level"]:
                return False

        # Dedupe key (prefer stable UID / open_id; fall back to display_name with warning)
        stable = user.stable_id
        if stable:
            key = stable
        else:
            key = f"name:{user.display_name.casefold()}"
            self.identity_warning = "当前事件源未提供完整用户 UID，去重能力有限（按昵称去重）。"

        if key in self.participants:
            return False
        if self.config["no_repeat_winners"] and key in self.past_winner_keys:
            return False

        self.participants[key] = {
            "key": key,
            "display_name": user.display_name,
            "medal_level": user.medal_level,
            "guard_level": user.guard_level,
            "joined_at": event.occurred_at,
        }
        return True

    def draw(self, reroll_reason: str | None = None) -> dict[str, Any]:
        if self.state not in ("collecting", "drawing", "completed"):
            raise ValueError("当前没有可开奖的抽奖活动")

        is_reroll = self.state == "completed"
        prev_keys: set[str] = set()
        if is_reroll:
            prev_keys = {w["key"] for w in self.winners}
            self.reroll_logs.append(
                {
                    "at": int(time.time() * 1000),
                    "reason": (reroll_reason or "主播手动重新抽取").strip(),
                    "previous_winners": [w["display_name"] for w in self.winners],
                }
            )

        pool = list(self.participants.values())
        count = min(int(self.config["winner_count"]), len(pool))
        if is_reroll and self.config["no_repeat_winners"] and prev_keys:
            eligible = [p for p in pool if p["key"] not in prev_keys]
            draw_pool = eligible if len(eligible) >= count else pool
        else:
            draw_pool = pool
        selected = _SYS_RNG.sample(draw_pool, count) if count > 0 else []

        self.winners = selected
        for w in selected:
            self.past_winner_keys.add(w["key"])
        self.state = "completed"
        self.completed_at = int(time.time() * 1000)

        record = {
            "raffle_id": self.raffle_id,
            "title": self.config["title"],
            "keyword": self.config["keyword"],
            "participant_count": len(pool),
            "winner_count_requested": int(self.config["winner_count"]),
            "winners": [w["display_name"] for w in selected],
            "drawn_at": self.completed_at,
            "reroll": is_reroll,
            "reroll_reason": reroll_reason or "",
            "rules_summary": {
                "match_mode": self.config["match_mode"],
                "min_medal_level": self.config["min_medal_level"],
                "guard_only": self.config["guard_only"],
                "no_repeat_winners": self.config["no_repeat_winners"],
            },
            "app_version": __version__,
        }
        self._store.append_raffle_record(record)
        return self.get_state()

    def clear_past_winners(self) -> None:
        self.past_winner_keys.clear()

    def export_history_csv(self) -> str:
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["活动ID", "标题", "关键词", "参与人数", "中奖名单", "开奖时间", "是否重抽", "重抽原因", "版本"])
        for rec in self._store.get_raffle_history():
            ts = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime((rec.get("drawn_at") or 0) / 1000))
            writer.writerow(
                [
                    rec.get("raffle_id", ""),
                    rec.get("title", ""),
                    rec.get("keyword", ""),
                    rec.get("participant_count", 0),
                    " / ".join(rec.get("winners", [])),
                    ts,
                    "是" if rec.get("reroll") else "否",
                    rec.get("reroll_reason", ""),
                    rec.get("app_version", ""),
                ]
            )
        return "\ufeff" + buf.getvalue()

    def get_state(self, include_history: bool = False) -> dict[str, Any]:
        # Never expose UID keys to public overlay payload; display names only
        public_participants = [
            {"display_name": p["display_name"], "guard_level": p["guard_level"]}
            for p in list(self.participants.values())[-60:]
        ]
        public_winners = [
            {"display_name": w["display_name"], "guard_level": w["guard_level"]}
            for w in self.winners
        ]
        remaining_ms = 0
        if self.state == "collecting" and self.ends_at is not None:
            remaining_ms = max(0, self.ends_at - int(time.time() * 1000))
        out = {
            "state": self.state,
            "raffle_id": self.raffle_id,
            "config": self.config,
            "participant_count": len(self.participants),
            "participants_preview": public_participants,
            "winners": public_winners,
            "reroll_logs": self.reroll_logs,
            "remaining_ms": remaining_ms,
            "started_at": self.started_at,
            "ends_at": self.ends_at,
            "completed_at": self.completed_at,
            "identity_warning": self.identity_warning,
            "past_winner_count": len(self.past_winner_keys),
        }
        if include_history:
            out["history"] = self._store.get_raffle_history()
        return out
