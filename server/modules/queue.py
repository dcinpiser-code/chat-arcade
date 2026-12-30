"""Danmaku queue (弹幕排队姬) module."""

from __future__ import annotations

import time
from typing import Any

from ..core.models import LiveEvent


class QueueModule:
    def __init__(self) -> None:
        self.enabled: bool = False
        self.keyword: str = "排队"
        self.max_size: int = 50
        self.items: list[dict[str, Any]] = []
        self.done_count: int = 0

    def configure(self, enabled: bool | None = None, keyword: str | None = None, max_size: int | None = None) -> dict[str, Any]:
        if enabled is not None:
            self.enabled = bool(enabled)
        if keyword is not None and keyword.strip():
            self.keyword = keyword.strip()
        if max_size is not None:
            self.max_size = max(1, min(int(max_size), 200))
        return self.get_state()

    def handle_event(self, event: LiveEvent) -> bool:
        if not self.enabled or event.type != "danmaku":
            return False
        text = (event.payload.text or "").strip()
        kw = self.keyword.strip()
        if not (text.casefold() == kw.casefold() or text.casefold().startswith(kw.casefold() + " ")):
            return False
        if len(self.items) >= self.max_size:
            return False
        key = event.user.stable_id or f"name:{event.user.display_name.casefold()}"
        if any(it["key"] == key for it in self.items):
            return False
        note = text[len(kw):].strip()[:120]
        self.items.append(
            {
                "key": key,
                "display_name": event.user.display_name,
                "guard_level": event.user.guard_level,
                "note": note,
                "joined_at": event.occurred_at,
            }
        )
        return True

    def add_manual(self, display_name: str, note: str = "") -> dict[str, Any]:
        name = display_name.strip()
        if not name:
            raise ValueError("名称不能为空")
        self.items.append(
            {
                "key": f"manual:{name.casefold()}:{time.monotonic_ns()}",
                "display_name": name,
                "guard_level": None,
                "note": note.strip()[:120],
                "joined_at": int(time.time() * 1000),
            }
        )
        return self.get_state()

    def pop_next(self) -> dict[str, Any]:
        if self.items:
            self.items.pop(0)
            self.done_count += 1
        return self.get_state()

    def remove_at(self, index: int) -> dict[str, Any]:
        if 0 <= index < len(self.items):
            self.items.pop(index)
        return self.get_state()

    def move_to_front(self, index: int) -> dict[str, Any]:
        if 0 < index < len(self.items):
            item = self.items.pop(index)
            self.items.insert(0, item)
        return self.get_state()

    def clear(self) -> dict[str, Any]:
        self.items.clear()
        return self.get_state()

    def get_state(self) -> dict[str, Any]:
        public_items = [
            {
                "index": i + 1,
                "display_name": it["display_name"],
                "guard_level": it["guard_level"],
                "note": it["note"],
                "joined_at": it["joined_at"],
            }
            for i, it in enumerate(self.items)
        ]
        return {
            "enabled": self.enabled,
            "keyword": self.keyword,
            "max_size": self.max_size,
            "total": len(self.items),
            "done_count": self.done_count,
            "items": public_items,
        }
