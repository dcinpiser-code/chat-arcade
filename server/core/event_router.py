"""Event router: bounded dedupe, room isolation, and listener fan-out."""

from __future__ import annotations

from collections import OrderedDict, deque
import inspect
import logging
import time
from typing import Any, Awaitable, Callable

from .models import LiveEvent

logger = logging.getLogger(__name__)

EventHandler = Callable[[LiveEvent], Any | Awaitable[Any]]


class EventRouter:
    """Central live event bus with bounded deduplication and recent history."""

    def __init__(self, max_dedupe: int = 4096, max_recent: int = 120) -> None:
        self._max_dedupe = max_dedupe
        self._seen_ids: OrderedDict[str, int] = OrderedDict()
        self._handlers: list[EventHandler] = []
        self._recent: deque[dict[str, Any]] = deque(maxlen=max_recent)
        self._total_events = 0
        self._dropped_duplicates = 0
        self._last_event_at: int | None = None
        self._current_room_id: str = ""

    @property
    def total_events(self) -> int:
        return self._total_events

    @property
    def dropped_duplicates(self) -> int:
        return self._dropped_duplicates

    @property
    def last_event_at(self) -> int | None:
        return self._last_event_at

    def get_recent(self, limit: int = 50) -> list[dict[str, Any]]:
        if limit <= 0:
            return []
        items = list(self._recent)
        return items[-limit:]

    def subscribe(self, handler: EventHandler) -> Callable[[], None]:
        self._handlers.append(handler)

        def unsubscribe() -> None:
            if handler in self._handlers:
                self._handlers.remove(handler)

        return unsubscribe

    def reset_room(self, room_id: str) -> None:
        if room_id != self._current_room_id:
            self._current_room_id = room_id
            self._seen_ids.clear()

    def _is_duplicate(self, key: str) -> bool:
        if key in self._seen_ids:
            return True
        self._seen_ids[key] = int(time.time() * 1000)
        while len(self._seen_ids) > self._max_dedupe:
            self._seen_ids.popitem(last=False)
        return False

    async def publish(self, event: LiveEvent) -> bool:
        """Route one normalized event. Returns False if deduplicated."""
        dedupe_key = f"{event.source}:{event.room_id}:{event.event_id}"
        if self._is_duplicate(dedupe_key):
            self._dropped_duplicates += 1
            return False

        self._total_events += 1
        self._last_event_at = event.occurred_at
        if event.type not in ("online_update",):
            self._recent.append(event.to_dict())

        for handler in list(self._handlers):
            try:
                res = handler(event)
                if inspect.isawaitable(res):
                    await res
            except Exception:
                logger.exception("Event handler failed for %s (%s)", event.type, event.event_id)
        return True
