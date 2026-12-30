"""Built-in danmaku quiz (弹幕猜词抢答) controller module.

Adapted for real live-stream latency (3-8s): supports collecting Top 3 fastest
correct viewers before auto-revealing (or streamer manual reveal), optional
fuzzy/contains matching, and a live recent-guesses feed for OBS interaction.
"""

from __future__ import annotations

from collections import deque
import time
from typing import Any

from ..core.models import LiveEvent
from ..core.storage import LocalStore


class QuizModule:
    def __init__(self, store: LocalStore) -> None:
        self._store = store
        self.state: str = "idle"  # idle | active | revealed
        self.current_index: int = 0
        self.show_hint: bool = False
        self.fuzzy_match: bool = True  # Allow short danmaku containing the answer
        self.max_winners_per_round: int = 3  # Top 3 podium to accommodate stream latency
        self.round_winners: list[dict[str, Any]] = []
        self._round_winner_keys: set[str] = set()
        self.recent_guesses: deque[dict[str, str]] = deque(maxlen=6)
        self.winner_name: str | None = None
        self.revealed_answer: str | None = None
        self.scoreboard: dict[str, int] = {}
        self.updated_at: int | None = None
        self.auto_loop: bool = True
        self.round_duration_sec: int = 35
        self.round_ends_at: float = 0.0
        self.next_auto_at: float = 0.0

    def get_bank(self) -> list[dict[str, Any]]:
        return self._store.get_quiz_bank()

    def save_bank(self, items: list[dict[str, Any]]) -> list[dict[str, Any]]:
        cleaned = []
        for it in items:
            q = str(it.get("question") or "").strip()
            ans_raw = it.get("answers") or []
            if isinstance(ans_raw, str):
                ans = [x.strip() for x in ans_raw.split(",") if x.strip()]
            else:
                ans = [str(x).strip() for x in ans_raw if str(x).strip()]
            if q and ans:
                cleaned.append({"question": q, "answers": ans, "hint": str(it.get("hint") or "").strip()})
        self._store.save_quiz_bank(cleaned)
        return cleaned

    def start(self, index: int = 0, max_winners: int = 3, fuzzy_match: bool = True) -> dict[str, Any]:
        bank = self.get_bank()
        if not bank:
            raise ValueError("题库为空，请先添加至少一道题目")
        self.current_index = max(0, min(int(index), len(bank) - 1))
        self.max_winners_per_round = max(1, min(int(max_winners), 5))
        self.fuzzy_match = bool(fuzzy_match)
        self.state = "active"
        self.show_hint = False
        self.round_winners = []
        self._round_winner_keys = set()
        self.recent_guesses.clear()
        self.winner_name = None
        self.revealed_answer = None
        self.updated_at = int(time.time() * 1000)
        self.round_ends_at = time.time() + self.round_duration_sec
        self.next_auto_at = 0.0
        return self.get_state()

    def hint(self) -> dict[str, Any]:
        self.show_hint = True
        self.updated_at = int(time.time() * 1000)
        return self.get_state()

    def reveal(self) -> dict[str, Any]:
        bank = self.get_bank()
        if bank and 0 <= self.current_index < len(bank):
            self.revealed_answer = bank[self.current_index]["answers"][0]
        self.state = "revealed"
        self.updated_at = int(time.time() * 1000)
        self.next_auto_at = (time.time() + 6.0) if self.auto_loop else 0.0
        return self.get_state()

    def next_question(self) -> dict[str, Any]:
        bank = self.get_bank()
        if not bank:
            raise ValueError("题库为空")
        return self.start(
            (self.current_index + 1) % len(bank),
            max_winners=self.max_winners_per_round,
            fuzzy_match=self.fuzzy_match,
        )

    def stop(self) -> dict[str, Any]:
        self.state = "idle"
        self.show_hint = False
        self.updated_at = int(time.time() * 1000)
        return self.get_state()

    def clear_scores(self) -> dict[str, Any]:
        self.scoreboard.clear()
        return self.get_state()

    def set_auto_loop(self, enabled: bool) -> dict[str, Any]:
        self.auto_loop = bool(enabled)
        if not self.auto_loop:
            self.next_auto_at = 0.0
        elif self.state == "revealed" and self.next_auto_at <= 0:
            self.next_auto_at = time.time() + 6.0
        return self.get_state()

    def tick(self) -> bool:
        if not self.auto_loop:
            return False
        now = time.time()
        if self.state == "active" and self.round_ends_at > 0:
            rem = self.round_ends_at - now
            if rem <= self.round_duration_sec * 0.5 and not self.show_hint:
                self.show_hint = True
                self.updated_at = int(now * 1000)
                return True
            if now >= self.round_ends_at:
                self.reveal()
                return True
        elif self.state == "revealed" and self.next_auto_at > 0 and now >= self.next_auto_at:
            self.next_question()
            return True
        return False

    def handle_event(self, event: LiveEvent) -> bool:
        if self.state != "active" or event.type != "danmaku":
            return False
        bank = self.get_bank()
        if not bank or self.current_index >= len(bank):
            return False
        raw_msg = (event.payload.text or "").strip()
        msg = raw_msg.casefold()
        if not msg or len(raw_msg) > 24:
            return False

        ukey = event.user.stable_id or f"name:{event.user.display_name.casefold()}"
        if ukey in self._round_winner_keys:
            return False

        answers = [a.strip().casefold() for a in bank[self.current_index].get("answers", []) if a.strip()]
        is_hit = any(
            (msg == ans) or (self.fuzzy_match and len(ans) >= 2 and ans in msg and len(msg) <= len(ans) + 6)
            for ans in answers
        )

        if is_hit:
            rank = len(self.round_winners) + 1
            pts = {1: 3, 2: 2, 3: 1}.get(rank, 1)
            self._round_winner_keys.add(ukey)
            self.round_winners.append({"rank": rank, "name": event.user.display_name, "points": pts})
            if rank == 1:
                self.winner_name = event.user.display_name
            self.scoreboard[event.user.display_name] = self.scoreboard.get(event.user.display_name, 0) + pts
            if len(self.round_winners) >= self.max_winners_per_round:
                self.revealed_answer = bank[self.current_index]["answers"][0]
                self.state = "revealed"
                if getattr(self, "auto_loop", False):
                    self._next_auto_at = time.time() + getattr(self, "reveal_sec", 8)
            self.updated_at = int(time.time() * 1000)
            return True

        # Record non-command short guess so viewers see their attempts on OBS!
        if raw_msg not in ("指令", "帮助", "规则", "玩法", "签到", "抽奖", "排队"):
            self.recent_guesses.append({"user": event.user.display_name, "text": raw_msg[:14]})
            self.updated_at = int(time.time() * 1000)
            return True
        return False

    def get_state(self) -> dict[str, Any]:
        bank = self.get_bank()
        current = bank[self.current_index] if bank and 0 <= self.current_index < len(bank) else None
        top_scores = sorted(self.scoreboard.items(), key=lambda kv: kv[1], reverse=True)[:10]
        return {
            "state": self.state,
            "current_index": self.current_index,
            "total_questions": len(bank),
            "question": current["question"] if current else "",
            "hint": current["hint"] if (current and self.show_hint) else "",
            "winner_name": self.winner_name,
            "round_winners": self.round_winners,
            "max_winners_per_round": self.max_winners_per_round,
            "recent_guesses": list(self.recent_guesses),
            "revealed_answer": self.revealed_answer if self.state == "revealed" else None,
            "scoreboard": [{"name": k, "score": v} for k, v in top_scores],
            "updated_at": self.updated_at,
        }
