"""Core unified event model and adapter types for Chat Arcade."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import time
from typing import Any, Literal
import uuid

LiveEventType = Literal[
    "danmaku",
    "gift",
    "super_chat",
    "guard",
    "enter",
    "follow",
    "share",
    "like",
    "room_update",
    "online_update",
    "live_start",
    "live_end",
]

EventSource = Literal[
    "simulator",
    "jlivertool",
    "blivedm_web",
    "bilibili_official",
]


@dataclass(slots=True)
class LiveUser:
    """Normalized viewer identity. Missing fields remain None (never fabricated)."""

    display_name: str
    platform_user_id: str | None = None
    open_id: str | None = None
    avatar_url: str | None = None
    medal_name: str | None = None
    medal_level: int | None = None
    medal_room_id: str | None = None
    guard_level: int | None = None  # 1=总督, 2=提督, 3=舰长

    @property
    def stable_id(self) -> str | None:
        if self.platform_user_id and self.platform_user_id != "0":
            return f"uid:{self.platform_user_id}"
        if self.open_id:
            return f"oid:{self.open_id}"
        return None


@dataclass(slots=True)
class LivePayload:
    """Normalized event payload."""

    text: str | None = None
    gift_id: int | None = None
    gift_name: str | None = None
    gift_count: int | None = None
    paid: bool | None = None
    price_cny: float | None = None  # Paid total in CNY when confirmed by source
    price_milli_yuan: int | None = None  # Exact integer total (1/1000 CNY)
    combo_id: str | None = None
    super_chat_text: str | None = None
    guard_level: int | None = None  # 1=总督, 2=提督, 3=舰长
    guard_unit: str | None = None
    room_title: str | None = None
    live_status: int | None = None
    online_count: int | None = None
    raw_type: str | None = None


@dataclass(slots=True)
class LiveEvent:
    """Unified internal live event across all adapters."""

    type: LiveEventType
    room_id: str
    user: LiveUser
    payload: LivePayload = field(default_factory=LivePayload)
    source: EventSource = "simulator"
    event_id: str = field(default_factory=lambda: uuid.uuid4().hex)
    occurred_at: int = field(default_factory=lambda: int(time.time() * 1000))

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class AdapterCapabilities:
    has_stable_uid: bool = True
    has_gift_id: bool = True
    has_exact_price: bool = True
    has_medal: bool = True
    has_guard: bool = True
    has_super_chat: bool = True
    requires_login: bool = False
    supports_qr_login: bool = False
    note: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class ConnectionStatus:
    source: EventSource
    state: Literal["disconnected", "connecting", "connected", "error"] = "disconnected"
    room_id: str = ""
    room_title: str = ""
    live_status: int | None = None
    online_count: int | None = None
    last_event_at: int | None = None
    last_error: str | None = None
    event_count: int = 0
    logged_in: bool = False
    account_name: str | None = None
    masked_identity_detected: bool = False
    capabilities: AdapterCapabilities = field(default_factory=AdapterCapabilities)

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        return d
