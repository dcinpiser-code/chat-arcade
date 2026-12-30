"""Post-stream recap report & automatic/manual high-energy clip marker (.md / .srt)."""

from __future__ import annotations

from collections import deque
import datetime
import time
from typing import Any
import uuid

from ..core.models import LiveEvent

_HYPE_WORDS = ("666", "草", "笑死", "好听", "绝了", "nb", "NB", "哇", "太强", "爱了", "牛", "泪目", "可爱")


def _fmt_offset(seconds: float) -> str:
    sec = max(0, int(seconds))
    h = sec // 3600
    m = (sec % 3600) // 60
    s = sec % 60
    return f"{h:02d}:{m:02d}:{s:02d}"


def _fmt_srt_time(seconds: float) -> str:
    return f"{_fmt_offset(seconds)},000"


class SessionReportModule:
    def __init__(self) -> None:
        self.started_at: float = time.time()
        self.highlights: list[dict[str, Any]] = []
        self.guards: list[dict[str, Any]] = []
        self.super_chats: list[dict[str, Any]] = []
        self._danmaku_window: deque[tuple[float, str, bool]] = deque()
        self._last_auto_burst_at: float = 0.0

    def reset_session(self) -> dict[str, Any]:
        self.started_at = time.time()
        self.highlights.clear()
        self.guards.clear()
        self.super_chats.clear()
        self._danmaku_window.clear()
        self._last_auto_burst_at = 0.0
        return self.get_state()

    def _add_highlight(self, kind: str, label: str, sample_text: str = "", danmaku_rate: int = 0) -> dict[str, Any]:
        now = time.time()
        offset = max(0.0, now - self.started_at)
        item = {
            "id": uuid.uuid4().hex[:10],
            "at": int(now * 1000),
            "offset_sec": round(offset, 1),
            "offset_str": _fmt_offset(offset),
            "kind": kind,
            "label": label[:80],
            "sample_text": sample_text[:80],
            "danmaku_rate": danmaku_rate,
        }
        self.highlights.append(item)
        if len(self.highlights) > 200:
            self.highlights = self.highlights[-200:]
        return item

    def add_manual_highlight(self, label: str = "") -> dict[str, Any]:
        clean = (label or "").strip() or "主播手动高能打点"
        return self._add_highlight("manual", clean)

    def delete_highlight(self, hid: str) -> bool:
        before = len(self.highlights)
        self.highlights = [h for h in self.highlights if h["id"] != hid]
        return len(self.highlights) < before

    def on_event(self, event: LiveEvent) -> None:
        now = time.time()
        if event.type == "guard":
            self.guards.append(
                {
                    "user": event.user.display_name,
                    "level": event.payload.guard_level or 3,
                    "offset_str": _fmt_offset(now - self.started_at),
                }
            )
            self._add_highlight("guard", f"新上舰：{event.user.display_name}")
        elif event.type == "super_chat":
            cny = float(event.payload.price_cny or 0.0)
            txt = (event.payload.super_chat_text or event.payload.text or "").strip()
            self.super_chats.append(
                {
                    "user": event.user.display_name,
                    "price_cny": cny,
                    "text": txt[:120],
                    "offset_str": _fmt_offset(now - self.started_at),
                }
            )
            if cny >= 30:
                self._add_highlight("super_chat", f"醒目留言 ¥{cny:.0f}：{event.user.display_name}", sample_text=txt)
        elif event.type == "danmaku":
            text = (event.payload.text or "").strip()
            is_hype = any(w in text for w in _HYPE_WORDS)
            self._danmaku_window.append((now, text, is_hype))
            cutoff = now - 15.0
            while self._danmaku_window and self._danmaku_window[0][0] < cutoff:
                self._danmaku_window.popleft()
            total_15s = len(self._danmaku_window)
            hype_15s = sum(1 for _, _, h in self._danmaku_window if h)
            if (total_15s >= 8 or hype_15s >= 4) and (now - self._last_auto_burst_at >= 45.0):
                self._last_auto_burst_at = now
                sample = next((t for _, t, h in reversed(self._danmaku_window) if h), text)
                self._add_highlight(
                    "auto_burst",
                    f"弹幕高能爆发（15s 内 {total_15s} 条）",
                    sample_text=sample,
                    danmaku_rate=total_15s,
                )

    def get_state(self) -> dict[str, Any]:
        return {
            "started_at": int(self.started_at * 1000),
            "duration_str": _fmt_offset(time.time() - self.started_at),
            "highlights": list(reversed(self.highlights)),
            "guard_count": len(self.guards),
            "sc_count": len(self.super_chats),
        }

    def export_markdown(
        self,
        impression_state: dict[str, Any],
        songs_state: dict[str, Any],
        raffle_state: dict[str, Any],
    ) -> str:
        start_dt = datetime.datetime.fromtimestamp(self.started_at).strftime("%Y-%m-%d %H:%M")
        m = impression_state.get("metrics") or {}
        lines = [
            f"# Chat Arcade 直播场次复盘战报",
            "",
            f"- **统计起点**：{start_dt}（已持续 `{_fmt_offset(time.time() - self.started_at)}`）",
            f"- **弹幕总数**：{m.get('danmaku_count', 0)} 条 · **活跃观众**：{m.get('active_viewers', 0)} 人",
            f"- **礼物 / SC / 舰长**：{m.get('gift_count', 0)} 份礼物 · {m.get('sc_count', 0)} 条 SC · {m.get('guard_count', 0)} 位大航海",
            "",
            "## 1. 高能切片打点时间轴",
            "",
        ]
        if self.highlights:
            for h in self.highlights:
                extra = f" — “{h['sample_text']}”" if h.get("sample_text") else ""
                lines.append(f"- `{h['offset_str']}` **[{h['kind']}]** {h['label']}{extra}")
        else:
            lines.append("- 暂无打点记录")

        lines.extend(["", "## 2. 大航海与醒目留言感谢清单", ""])
        for g in self.guards:
            lines.append(f"- `{g['offset_str']}` 🚢 **{g['user']}**（大航海 Lv.{g['level']}）")
        for sc in self.super_chats:
            lines.append(f"- `{sc['offset_str']}` 💬 **{sc['user']}**（¥{sc['price_cny']:.1f}）：{sc['text']}")
        if not self.guards and not self.super_chats:
            lines.append("- 暂无大航海或 SC 记录")

        sung = songs_state.get("sung_history") or []
        lines.extend(["", f"## 3. 本场已唱曲目（共 {songs_state.get('sung_count', len(sung))} 首）", ""])
        if sung:
            for s in sung[-50:]:
                lines.append(f"- 《{s.get('title', s.get('song', ''))}》 — 点歌人：{s.get('requester', s.get('user_name', ''))}")
        else:
            lines.append("- 暂无已唱记录")

        winners = raffle_state.get("winners") or []
        lines.extend(["", "## 4. 最近抽奖中奖名单", ""])
        if winners:
            for w in winners:
                lines.append(f"- 🎉 **{w.get('display_name', '')}**")
        else:
            lines.append("- 暂无中奖记录")
        return "\n".join(lines) + "\n"

    def export_srt(self) -> str:
        if not self.highlights:
            return "1\n00:00:00,000 --> 00:00:05,000\n[Chat Arcade] 本场暂无高能打点记录\n"
        blocks: list[str] = []
        for idx, h in enumerate(self.highlights, start=1):
            start_s = float(h.get("offset_sec", 0.0))
            end_s = start_s + 5.0
            blocks.append(f"{idx}\n{_fmt_srt_time(start_s)} --> {_fmt_srt_time(end_s)}\n[{h['kind']}] {h['label']}\n")
        return "\n".join(blocks)
