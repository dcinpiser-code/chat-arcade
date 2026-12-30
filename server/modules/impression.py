"""Streamer Impression Word Cloud (主播印象词云) & Real-time Session Analytics."""

from __future__ import annotations

from collections import Counter
import re
import time
from typing import Any

from ..core.models import LiveEvent

_STOP_WORDS = {
    "抽奖", "排队", "签到", "打卡", "点歌", "取消点歌", "钓鱼", "收杆",
    "投喂", "摸摸", "贴贴", "打call", "加入", "掷骰", "左", "右", "抓", "丢",
    "哈哈", "哈哈哈", "哈哈哈哈", "233", "2333", "666", "6666", "？？？", "???",
    "这个", "那个", "什么", "怎么", "一下", "可以", "不是", "没有", "就是", "真的",
}

_TOKEN_RE = re.compile(r"[\u4e00-\u9fffA-Za-z0-9]{2,10}")


class ImpressionAnalyticsModule:
    """Tracks viewer impression tags, live hot phrases, and per-session stream metrics."""

    def __init__(self) -> None:
        self.reset_session()

    def reset_session(self) -> dict[str, Any]:
        self.started_at: int = int(time.time() * 1000)
        self.danmaku_count: int = 0
        self.gift_count: int = 0
        self.paid_revenue_milli: int = 0
        self.sc_count: int = 0
        self.guard_count: int = 0
        self.enter_count: int = 0
        self.follow_count: int = 0
        self.like_count: int = 0

        self._unique_users: set[str] = set()
        self._user_activity: Counter[str] = Counter()
        self._user_names: dict[str, str] = {}

        self._word_weights: Counter[str] = Counter()
        self._explicit_tags: set[str] = set()
        self._user_tagged: set[tuple[str, str]] = set()
        return self.get_state()

    def add_manual_tag(self, tag: str, weight: int = 5) -> dict[str, Any]:
        clean = tag.strip()[:12]
        if len(clean) >= 2:
            self._word_weights[clean] += max(1, int(weight))
            self._explicit_tags.add(clean)
        return self.get_state()

    def remove_tag(self, tag: str) -> dict[str, Any]:
        t = tag.strip()
        self._word_weights.pop(t, None)
        self._explicit_tags.discard(t)
        return self.get_state()

    def handle_event(self, event: LiveEvent, blocked_words: list[str] | None = None) -> bool:
        ukey = event.user.stable_id or f"name:{event.user.display_name.casefold()}"
        if event.user.display_name and event.user.display_name != "system":
            self._user_names[ukey] = event.user.display_name

        if event.type == "danmaku":
            raw_txt = event.payload.text or ""
            if blocked_words and any(bw.casefold() in raw_txt.casefold() for bw in blocked_words if bw):
                return False
            self.danmaku_count += 1
            self._unique_users.add(ukey)
            self._user_activity[ukey] += 1
            self._ingest_text(ukey, raw_txt)
            return True
        if event.type == "gift":
            cnt = max(1, int(event.payload.gift_count or 1))
            self.gift_count += cnt
            self._unique_users.add(ukey)
            self._user_activity[ukey] += 2
            if event.payload.paid and event.payload.price_milli_yuan:
                self.paid_revenue_milli += int(event.payload.price_milli_yuan)
            return True
        if event.type == "super_chat":
            self.sc_count += 1
            self._unique_users.add(ukey)
            self._user_activity[ukey] += 5
            if event.payload.price_milli_yuan:
                self.paid_revenue_milli += int(event.payload.price_milli_yuan)
            self._ingest_text(ukey, event.payload.super_chat_text or "")
            return True
        if event.type == "guard":
            self.guard_count += max(1, int(event.payload.gift_count or 1))
            self._unique_users.add(ukey)
            self._user_activity[ukey] += 10
            if event.payload.price_milli_yuan:
                self.paid_revenue_milli += int(event.payload.price_milli_yuan)
            return True
        if event.type == "enter":
            self.enter_count += 1
            return False
        if event.type == "follow":
            self.follow_count += 1
            return True
        if event.type == "like":
            self.like_count += 1
            return False
        return False

    def _ingest_text(self, ukey: str, raw: str) -> None:
        # Strip Bilibili built-in emote brackets like [区宝宝日常_大头] before extracting words
        s = re.sub(r"\[[^\]]{1,24}\]", " ", raw).strip()
        if not s:
            return
        # Explicit viewer impression command: "印象 歌回神仙" or "标签 温柔宠粉"
        for prefix in ("印象", "标签", "#印象"):
            if s.startswith(prefix) and len(s) > len(prefix):
                rest = s[len(prefix):].lstrip(" :：#").strip()[:12]
                if len(rest) >= 2 and rest.casefold() not in _STOP_WORDS:
                    pair = (ukey, rest.casefold())
                    if pair not in self._user_tagged:
                        self._user_tagged.add(pair)
                        self._word_weights[rest] += 3
                        self._explicit_tags.add(rest)
                return

        if s.isdigit() or s.casefold() in _STOP_WORDS:
            return
        # Short phrase extraction (keep whole short danmaku 2..8 chars, else tokens)
        if 2 <= len(s) <= 8 and not any(sw == s.casefold() for sw in _STOP_WORDS):
            if re.fullmatch(r"[\u4e00-\u9fffA-Za-z0-9！!~～♡✨]+", s):
                clean = s.strip("！!~～")
                if 2 <= len(clean) <= 8 and clean.casefold() not in _STOP_WORDS and not clean.isdigit():
                    self._word_weights[clean] += 1
                    return

        for m in _TOKEN_RE.findall(s):
            if m.isdigit() or m.casefold() in _STOP_WORDS:
                continue
            self._word_weights[m] += 1
        if len(self._word_weights) > 800:
            self._word_weights = Counter(dict(self._word_weights.most_common(400)))

    def get_state(self) -> dict[str, Any]:
        top_words = [
            {
                "text": word,
                "weight": weight,
                "explicit": word in self._explicit_tags,
            }
            for word, weight in self._word_weights.most_common(36)
        ]
        top_users = [
            {"display_name": self._user_names.get(uk, "观众"), "score": sc}
            for uk, sc in self._user_activity.most_common(10)
        ]
        return {
            "started_at": self.started_at,
            "metrics": {
                "danmaku_count": self.danmaku_count,
                "active_viewers": len(self._unique_users),
                "gift_count": self.gift_count,
                "sc_count": self.sc_count,
                "guard_count": self.guard_count,
                "enter_count": self.enter_count,
                "follow_count": self.follow_count,
                "like_count": self.like_count,
                "paid_revenue_cny": round(self.paid_revenue_milli / 1000.0, 2),
            },
            "words": top_words,
            "top_companions": top_users,
        }
