"""Interactive Left/Right Swipe Review module (投稿/二创左右滑卡评鉴)."""

from __future__ import annotations

import time
from typing import Any
import uuid

from ..core.models import LiveEvent


class SwipeReviewModule:
    """Tinder-style Left/Right swipe card deck with live danmaku dual-vote bar."""

    def __init__(self) -> None:
        self.title: str = "粉丝投稿 · 左右滑卡评鉴"
        self.left_label: str = "下次一定"
        self.right_label: str = "神作入库"
        self.queue: list[dict[str, Any]] = []
        self.current: dict[str, Any] | None = None
        self.votes_left: int = 0
        self.votes_right: int = 0
        self._voted_users: set[str] = set()
        self.approved: list[dict[str, Any]] = []
        self.passed_count: int = 0
        self.last_swipe: dict[str, Any] | None = None

    def configure(self, patch: dict[str, Any]) -> dict[str, Any]:
        if "title" in patch and str(patch["title"]).strip():
            self.title = str(patch["title"]).strip()[:60]
        if "left_label" in patch and str(patch["left_label"]).strip():
            self.left_label = str(patch["left_label"]).strip()[:16]
        if "right_label" in patch and str(patch["right_label"]).strip():
            self.right_label = str(patch["right_label"]).strip()[:16]
        return self.get_state()

    def add_card(self, title: str, author: str = "匿名投稿", text: str = "", image_url: str = "") -> dict[str, Any]:
        card = {
            "id": uuid.uuid4().hex[:10],
            "title": (title or "未命名投稿").strip()[:60],
            "author": (author or "匿名投稿").strip()[:24],
            "text": (text or "").strip()[:300],
            "image_url": (image_url or "").strip()[:240],
            "added_at": int(time.time() * 1000),
        }
        if self.current is None:
            self.current = card
            self.votes_left = 0
            self.votes_right = 0
            self._voted_users.clear()
        else:
            self.queue.append(card)
        return self.get_state()

    def swipe(self, direction: str) -> dict[str, Any]:
        d = "right" if str(direction).lower() == "right" else "left"
        if self.current is not None:
            self.last_swipe = {
                "direction": d,
                "card_id": self.current["id"],
                "title": self.current["title"],
                "at": int(time.time() * 1000),
            }
            if d == "right":
                self.approved.insert(0, dict(self.current))
                if len(self.approved) > 30:
                    self.approved = self.approved[:30]
            else:
                self.passed_count += 1
        self.current = self.queue.pop(0) if self.queue else None
        self.votes_left = 0
        self.votes_right = 0
        self._voted_users.clear()
        return self.get_state()

    def clear(self) -> dict[str, Any]:
        self.queue.clear()
        self.current = None
        self.votes_left = 0
        self.votes_right = 0
        self._voted_users.clear()
        self.approved.clear()
        self.passed_count = 0
        self.last_swipe = None
        return self.get_state()

    def handle_event(self, event: LiveEvent) -> bool:
        if self.current is None or event.type != "danmaku":
            return False
        raw = (event.payload.text or "").strip().casefold()
        if not raw:
            return False
        ukey = event.user.stable_id or f"name:{event.user.display_name.casefold()}"
        if ukey in self._voted_users:
            return False

        if raw in ("左", "pass", "下次一定", "1", "left"):
            self._voted_users.add(ukey)
            self.votes_left += 1
            return True
        if raw in ("右", "神作", "入库", "神作入库", "2", "right"):
            self._voted_users.add(ukey)
            self.votes_right += 1
            return True
        return False

    def get_state(self) -> dict[str, Any]:
        return {
            "title": self.title,
            "left_label": self.left_label,
            "right_label": self.right_label,
            "current": self.current,
            "queue": list(self.queue),
            "votes_left": self.votes_left,
            "votes_right": self.votes_right,
            "approved": list(self.approved),
            "passed_count": self.passed_count,
            "last_swipe": self.last_swipe,
        }
