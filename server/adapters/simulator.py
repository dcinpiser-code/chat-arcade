"""Built-in simulator adapter for offline development, preview, and stress testing."""

from __future__ import annotations

import asyncio
import random
import time
from typing import Any
import uuid

from ..core.models import (
    AdapterCapabilities,
    ConnectionStatus,
    LiveEvent,
    LivePayload,
    LiveUser,
)
from .base import LiveEventAdapter

SAMPLE_NAMES = [
    "星海旅人_01",
    "元气弹幕君",
    "深夜听众",
    "歌回爱好者",
    "欧气满满",
    "摸鱼打工人",
    "热心观众",
    "前排打卡",
    "半糖冰美式",
    "熬夜守星人",
    "云朵软糖",
    "早睡计划中",
]

SAMPLE_GIFTS = [
    (1, "辣条", False, 0.0, 0),
    (30607, "小心心", True, 0.1, 100),
    (31036, "小花花", True, 0.1, 100),
    (31214, "牛哇牛哇", True, 0.1, 100),
    (31039, "粉丝团灯牌", True, 0.1, 100),
    (30857, "星愿水晶球", True, 10.0, 10000),
    (31164, "花好月圆", True, 9.9, 9900),
]

SAMPLE_SONGS = ["恋爱循环", "勾指起誓", "晴天", "花海", "群青", "爱你", "小幸运", "私奔到月球"]
SAMPLE_IMPRESSIONS = ["声音超好听", "深夜陪伴神器", "整活天花板", "超级宠粉", "氛围拉满", "唱功绝了", "今日好运", "欢乐源泉"]


class SimulatorAdapter(LiveEventAdapter):
    def __init__(self, on_event, on_status) -> None:
        super().__init__(on_event, on_status)
        self._status = ConnectionStatus(
            source="simulator",
            state="disconnected",
            room_id="sim-local",
            room_title="【模拟直播间】Chat Arcade 互动测试中 ✨",
            live_status=1,
            online_count=256,
            capabilities=AdapterCapabilities(
                has_stable_uid=True,
                has_gift_id=True,
                has_exact_price=True,
                has_medal=True,
                has_guard=True,
                has_super_chat=True,
                note="内置模拟器：无需登录或开播，完整支持所有事件与全套测试剧本。",
            ),
        )
        self._burst_task: asyncio.Task[None] | None = None
        self._last_status_emit_mono: float = 0.0

    @property
    def status(self) -> ConnectionStatus:
        return self._status

    async def connect(self, config: dict) -> None:
        self._status.room_id = str(config.get("room_id") or "sim-local")
        self._status.state = "connected"
        self._status.last_error = None
        self._emit_status()

    async def disconnect(self) -> None:
        if self._burst_task and not self._burst_task.done():
            self._burst_task.cancel()
            try:
                await self._burst_task
            except asyncio.CancelledError:
                pass
        self._status.state = "disconnected"
        self._emit_status()

    def _make_user(self, uid: int | None = None, name: str | None = None, guard_level: int | None = None) -> LiveUser:
        idx = uid if uid is not None else random.randint(10001, 10060)
        display_name = name or SAMPLE_NAMES[idx % len(SAMPLE_NAMES)]
        if name is None and idx > 10012:
            display_name = f"{display_name}_{idx % 100}"
        return LiveUser(
            platform_user_id=str(idx),
            display_name=display_name,
            medal_name="粉丝团",
            medal_level=random.randint(1, 32),
            medal_room_id=self._status.room_id or "sim-local",
            guard_level=guard_level if guard_level is not None else (3 if idx % 7 == 0 else None),
        )

    async def emit_custom(self, kind: str, data: dict[str, Any] | None = None) -> LiveEvent:
        d = data or {}
        now_ms = int(time.time() * 1000)
        uid_raw = d.get("uid")
        uid_val = int(uid_raw) if uid_raw is not None and str(uid_raw).isdigit() else None
        user = self._make_user(uid=uid_val, name=d.get("uname") or None, guard_level=d.get("guard_level"))

        if kind == "danmaku":
            ev = LiveEvent(
                type="danmaku",
                room_id=self._status.room_id,
                user=user,
                payload=LivePayload(text=str(d.get("text") or "晚上好呀！")),
                source="simulator",
                event_id=str(d.get("event_id") or uuid.uuid4().hex),
                occurred_at=now_ms,
            )
        elif kind == "gift":
            gid, gname, paid, unit_price, unit_milli = random.choice(SAMPLE_GIFTS)
            if d.get("gift_name"):
                gname = str(d["gift_name"])
                gid = int(d.get("gift_id") or 30607)
                paid = bool(d.get("paid", True))
                unit_price = float(d.get("price_cny", 0.1 if paid else 0.0))
                unit_milli = int(round(unit_price * 1000))
            count = max(1, int(d.get("gift_count") or 1))
            total_cny = round(unit_price * count, 3) if paid else 0.0
            total_milli = unit_milli * count if paid else 0
            ev = LiveEvent(
                type="gift",
                room_id=self._status.room_id,
                user=user,
                payload=LivePayload(
                    gift_id=gid,
                    gift_name=gname,
                    gift_count=count,
                    paid=paid,
                    price_cny=total_cny,
                    price_milli_yuan=total_milli,
                ),
                source="simulator",
                event_id=str(d.get("event_id") or uuid.uuid4().hex),
                occurred_at=now_ms,
            )
        elif kind == "super_chat":
            price = float(d.get("price_cny") or 30)
            ev = LiveEvent(
                type="super_chat",
                room_id=self._status.room_id,
                user=user,
                payload=LivePayload(
                    super_chat_text=str(d.get("text") or "今晚歌回太好听啦，祝大家开心！"),
                    text=str(d.get("text") or "今晚歌回太好听啦，祝大家开心！"),
                    paid=True,
                    price_cny=price,
                    price_milli_yuan=int(round(price * 1000)),
                ),
                source="simulator",
                event_id=str(d.get("event_id") or uuid.uuid4().hex),
                occurred_at=now_ms,
            )
        elif kind == "guard":
            level = int(d.get("guard_level") or 3)
            price_map = {1: 19998.0, 2: 1998.0, 3: 198.0}
            price = price_map.get(level, 198.0)
            ev = LiveEvent(
                type="guard",
                room_id=self._status.room_id,
                user=LiveUser(
                    platform_user_id=user.platform_user_id,
                    display_name=user.display_name,
                    medal_name=user.medal_name,
                    medal_level=user.medal_level,
                    medal_room_id=user.medal_room_id,
                    guard_level=level,
                ),
                payload=LivePayload(
                    guard_level=level,
                    gift_count=int(d.get("gift_count") or 1),
                    paid=True,
                    price_cny=price,
                    price_milli_yuan=int(price * 1000),
                ),
                source="simulator",
                event_id=str(d.get("event_id") or uuid.uuid4().hex),
                occurred_at=now_ms,
            )
        elif kind in ("enter", "follow", "share", "like"):
            ev = LiveEvent(
                type=kind,  # type: ignore[arg-type]
                room_id=self._status.room_id,
                user=user,
                payload=LivePayload(),
                source="simulator",
                event_id=str(d.get("event_id") or uuid.uuid4().hex),
                occurred_at=now_ms,
            )
        else:
            ev = LiveEvent(
                type="enter",
                room_id=self._status.room_id,
                user=user,
                payload=LivePayload(),
                source="simulator",
                event_id=str(d.get("event_id") or uuid.uuid4().hex),
                occurred_at=now_ms,
            )

        self._status.event_count += 1
        self._status.last_event_at = ev.occurred_at
        now_m = time.monotonic()
        if now_m - self._last_status_emit_mono >= 0.5:
            self._last_status_emit_mono = now_m
            self._emit_status()
        await self._on_event(ev)
        return ev

    async def run_scenario(self, scenario: str, count: int = 12) -> None:
        count = max(1, min(count, 80))
        if self._burst_task and not self._burst_task.done():
            self._burst_task.cancel()

        async def _runner() -> None:
            for i in range(count):
                if scenario == "raffle":
                    await self.emit_custom("danmaku", {"uid": 20000 + i, "text": "抽奖"})
                elif scenario == "poll":
                    choice = str(random.randint(1, 3))
                    await self.emit_custom("danmaku", {"uid": 21000 + i, "text": choice})
                elif scenario == "queue":
                    await self.emit_custom("danmaku", {"uid": 22000 + i, "text": "排队"})
                elif scenario == "songs":
                    song = SAMPLE_SONGS[i % len(SAMPLE_SONGS)]
                    guard_lvl = 3 if i % 4 == 0 else None
                    await self.emit_custom("danmaku", {"uid": 26000 + i, "text": f"点歌 {song}", "guard_level": guard_lvl})
                elif scenario == "impression":
                    tag = random.choice(SAMPLE_IMPRESSIONS)
                    prefix = "印象 " if i % 2 == 0 else ""
                    await self.emit_custom("danmaku", {"uid": 27000 + (i % 14), "text": f"{prefix}{tag}"})
                elif scenario == "checkin":
                    await self.emit_custom("danmaku", {"uid": 28000 + i, "text": "签到"})
                elif scenario == "race":
                    team = random.choice(["1", "2", "3", "蓝蝶队", "樱花队", "奶金队"])
                    await self.emit_custom("danmaku", {"uid": 23000 + (i % 10), "text": team})
                elif scenario == "fishing":
                    cmd = random.choice(["钓鱼", "抛竿", "拉"])
                    await self.emit_custom("danmaku", {"uid": 24000 + (i % 8), "text": cmd})
                elif scenario == "claw":
                    cmd = random.choice(["抓1", "抓2", "抓3", "抓4", "抓5"])
                    await self.emit_custom("danmaku", {"uid": 29000 + i, "text": cmd})
                elif scenario == "pet":
                    cmd = random.choice(["敲木鱼", "功德", "投喂", "摸摸", "打call"])
                    await self.emit_custom("danmaku", {"uid": 30000 + (i % 10), "text": cmd})
                elif scenario == "monopoly":
                    cmd = "接好运" if i % 5 == 4 else "掷骰"
                    await self.emit_custom("danmaku", {"uid": 31000 + (i % 5), "text": cmd})
                elif scenario == "bonk":
                    cmd = random.choice(["666", "贴贴", "哈哈", "好听", "？"])
                    await self.emit_custom("danmaku", {"uid": 32000 + (i % 8), "text": cmd})
                elif scenario == "teatrick":
                    cmd = random.choice(["1", "2", "3", "查1", "翻倍2", "清醒"])
                    await self.emit_custom("danmaku", {"uid": 33000 + (i % 8), "text": cmd})
                elif scenario == "bossraid":
                    cmd = random.choice(["打", "冲", "666", "盾", "大招", "贴贴"])
                    await self.emit_custom("danmaku", {"uid": 34000 + (i % 10), "text": cmd})
                elif scenario == "merge":
                    cmd = random.choice(["1", "2", "3", "4", "5", "6", "7", "左", "中", "右"])
                    await self.emit_custom("danmaku", {"uid": 35000 + (i % 10), "text": cmd})
                elif scenario == "plinko":
                    cmd = random.choice(["丢1", "丢2", "丢3", "丢4", "丢5"])
                    await self.emit_custom("danmaku", {"uid": 36000 + (i % 10), "text": cmd})
                elif scenario == "avatars":
                    cmd = random.choice(["跳", "跳舞", "贴贴", "决斗", "放烟花", "晚上好呀"])
                    await self.emit_custom("danmaku", {"uid": 37000 + (i % 10), "text": cmd})
                elif scenario == "floral":
                    cmd = random.choice(["插花 冬日快乐", "蓝花", "粉花", "金花", "红花", "白花"])
                    await self.emit_custom("danmaku", {"uid": 38000 + (i % 10), "text": cmd})
                elif scenario == "gifts":
                    if i % 5 == 0:
                        await self.emit_custom("super_chat")
                    elif i % 7 == 0:
                        await self.emit_custom("guard", {"guard_level": 3})
                    else:
                        await self.emit_custom("gift", {"gift_name": "小心心", "gift_count": random.randint(1, 5)})
                else:
                    await self.emit_custom("danmaku", {"uid": 25000 + i, "text": f"晚上好呀 #{i + 1} ✨"})
                await asyncio.sleep(0.14)

        self._burst_task = asyncio.create_task(_runner())
