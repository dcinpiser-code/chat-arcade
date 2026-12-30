"""Abstract base class for live event adapters."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Awaitable, Callable

from ..core.models import ConnectionStatus, LiveEvent

EventCallback = Callable[[LiveEvent], Awaitable[None]]


class LiveEventAdapter(ABC):
    def __init__(self, on_event: EventCallback, on_status: Callable[[ConnectionStatus], None]) -> None:
        self._on_event = on_event
        self._on_status = on_status

    @property
    @abstractmethod
    def status(self) -> ConnectionStatus: ...

    @abstractmethod
    async def connect(self, config: dict) -> None: ...

    @abstractmethod
    async def disconnect(self) -> None: ...

    def _emit_status(self) -> None:
        self._on_status(self.status)
