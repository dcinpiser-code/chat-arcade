"""Danmaku poll (弹幕投票) module: 2-6 options, 1 vote per viewer, optional change-vote."""

from __future__ import annotations

import time
from typing import Any
import uuid

from ..core.models import LiveEvent


_FULLWIDTH_TRANS = str.maketrans("０１２３４５６７８９\u3000", "0123456789 ")


class PollModule:
    def __init__(self) -> None:
        self.state: str = "idle"  # idle | active | ended
        self.poll_id: str = ""
        self.question: str = "大家想先玩什么？"
        self.options: list[dict[str, Any]] = []
        self.allow_change_vote: bool = True
        self.ends_at: int | None = None
        self._votes: dict[str, int] = {}  # voter_key -> option_index
        self.identity_warning: str | None = None

    def start(
        self,
        question: str,
        options: list[str],
        duration_sec: int = 60,
        allow_change_vote: bool = True,
    ) -> dict[str, Any]:
        cleaned = [str(o).strip() for o in options if str(o).strip()]
        if len(cleaned) < 2 or len(cleaned) > 6:
            raise ValueError("投票选项需在 2–6 个之间")
        self.poll_id = uuid.uuid4().hex[:10]
        self.question = question.strip() or "弹幕投票"
        self.options = [{"index": i + 1, "label": label, "count": 0} for i, label in enumerate(cleaned)]
        self.allow_change_vote = bool(allow_change_vote)
        self._votes = {}
        self.identity_warning = None
        self.state = "active"
        dur = max(0, min(int(duration_sec), 3600))
        self.ends_at = (int(time.time() * 1000) + dur * 1000) if dur > 0 else None
        return self.get_state()

    def stop(self) -> dict[str, Any]:
        if self.state == "active":
            self.state = "ended"
            self.ends_at = int(time.time() * 1000)
        return self.get_state()

    def reset(self) -> dict[str, Any]:
        self.state = "idle"
        self._votes = {}
        self.options = []
        self.ends_at = None
        self.identity_warning = None
        return self.get_state()

    def tick(self) -> bool:
        if self.state == "active" and self.ends_at is not None and int(time.time() * 1000) >= self.ends_at:
            self.state = "ended"
            return True
        return False

    def _match_option(self, text: str) -> int | None:
        s = text.translate(_FULLWIDTH_TRANS).strip()
        if not s:
            return None
        # Numeric shortcut: "1", "#1", "选1", "投1", "投票1"
        cleaned_num = s.lstrip("#＃").removeprefix("投票").removeprefix("选").removeprefix("投").strip()
        if cleaned_num.isdigit():
            idx = int(cleaned_num)
            if 1 <= idx <= len(self.options):
                return idx - 1
        cf = s.casefold()
        for i, opt in enumerate(self.options):
            if cf == opt["label"].casefold():
                return i
        return None

    def handle_event(self, event: LiveEvent) -> bool:
        if self.state != "active" or event.type != "danmaku":
            return False
        choice = self._match_option(event.payload.text or "")
        if choice is None:
            return False
        voter_key = event.user.stable_id
        if not voter_key:
            voter_key = f"name:{event.user.display_name.casefold()}"
            self.identity_warning = "当前事件源未提供完整 UID，按昵称计票。"

        prev = self._votes.get(voter_key)
        if prev is not None:
            if not self.allow_change_vote or prev == choice:
                return False
            self.options[prev]["count"] = max(0, self.options[prev]["count"] - 1)
        self._votes[voter_key] = choice
        self.options[choice]["count"] += 1
        return True

    def get_state(self) -> dict[str, Any]:
        total = sum(o["count"] for o in self.options)
        enriched = []
        max_count = max((o["count"] for o in self.options), default=0)
        for o in self.options:
            pct = round((o["count"] / total) * 100, 1) if total > 0 else 0.0
            enriched.append(
                {
                    "index": o["index"],
                    "label": o["label"],
                    "count": o["count"],
                    "percent": pct,
                    "is_leading": max_count > 0 and o["count"] == max_count,
                }
            )
        remaining_ms = 0
        if self.state == "active" and self.ends_at is not None:
            remaining_ms = max(0, self.ends_at - int(time.time() * 1000))
        return {
            "state": self.state,
            "poll_id": self.poll_id,
            "question": self.question,
            "options": enriched,
            "total_votes": total,
            "allow_change_vote": self.allow_change_vote,
            "remaining_ms": remaining_ms,
            "ends_at": self.ends_at,
            "identity_warning": self.identity_warning,
        }
