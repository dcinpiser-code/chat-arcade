"""Interactive 20-zone danmaku ScratchCard module (全员弹幕刮刮乐)."""

from __future__ import annotations

import random
import re
import time
from typing import Any

from ..core.models import LiveEvent

_DIR_ZONES: dict[str, tuple[int, ...]] = {
    "左上": (0, 1, 5, 6),
    "中上": (2, 7),
    "右上": (3, 4, 8, 9),
    "左": (5, 10),
    "中间": (7, 12, 11, 13),
    "右": (9, 14),
    "左下": (10, 11, 15, 16),
    "中下": (12, 17),
    "右下": (13, 14, 18, 19),
}


class ScratchCardModule:
    """20-zone (5x4) collaborative danmaku scratch-off prize card."""

    def __init__(self) -> None:
        self.active: bool = False
        self.title: str = "神秘星光刮刮乐"
        self.prize_text: str = "解锁「歌回加唱一首」+ 全场手写祝福 ✨"
        self.prize_sub: str = "全员发「刮」或「刮1~20」一起刮开涂层！"
        self.grid_cols: int = 5
        self.grid_rows: int = 4
        self.cells: list[bool] = [False] * 20
        self.strokes: list[dict[str, Any]] = []
        self.revealed: bool = False
        self.contributors: list[str] = []
        self.presets: list[dict[str, str]] = [
            {"title": "神秘星光刮刮乐", "prize_text": "解锁「歌回加唱一首」+ 全场手写祝福 ✨", "prize_sub": "全员发「刮」或「刮1~20」一起刮开涂层！"},
            {"title": "舰礼惊喜盲刮", "prize_text": "抽出 1 位幸运小伙伴送出专属签名明信片 🎁", "prize_sub": "发「刮左上 / 刮中间 / 刮1~20」加速揭晓！"},
            {"title": "深夜电台惩罚刮刮卡", "prize_text": "主播现场清唱副歌 + 卖萌三连拍 📸", "prize_sub": "刮开 68% 即刻揭晓大奖！"},
        ]

    def start(self, title: str = "", prize_text: str = "", prize_sub: str = "") -> dict[str, Any]:
        self.active = True
        if title.strip():
            self.title = title.strip()[:60]
        if prize_text.strip():
            self.prize_text = prize_text.strip()[:160]
        if prize_sub.strip():
            self.prize_sub = prize_sub.strip()[:120]
        self.cells = [False] * 20
        self.strokes = []
        self.revealed = False
        self.contributors = []
        return self.get_state()

    def _zone_to_xy(self, zone: int) -> tuple[float, float]:
        col = zone % self.grid_cols
        row = zone // self.grid_cols
        x = (col + 0.5) / self.grid_cols + random.uniform(-0.04, 0.04)
        y = (row + 0.5) / self.grid_rows + random.uniform(-0.04, 0.04)
        return (max(0.06, min(0.94, x)), max(0.08, min(0.92, y)))

    def scratch(self, user_name: str = "观众", zone: int | None = None, x: float | None = None, y: float | None = None) -> dict[str, Any]:
        if not self.active:
            self.active = True
        unscratched = [i for i, v in enumerate(self.cells) if not v]
        if zone is not None and 0 <= zone < 20:
            idx = zone
        elif unscratched:
            idx = random.choice(unscratched)
        else:
            idx = random.randrange(20)

        self.cells[idx] = True
        sx, sy = (x, y) if (x is not None and y is not None) else self._zone_to_xy(idx)
        self.strokes.append({
            "x": round(float(sx), 4),
            "y": round(float(sy), 4),
            "r": 0.13,
            "user": (user_name or "观众")[:20],
            "at": int(time.time() * 1000),
        })
        if len(self.strokes) > 120:
            self.strokes = self.strokes[-120:]

        uname = (user_name or "观众")[:20]
        if uname and uname not in self.contributors:
            self.contributors.append(uname)
            if len(self.contributors) > 30:
                self.contributors = self.contributors[-30:]

        if self.cleared_pct >= 68:
            self.revealed = True
        return self.get_state()

    def reveal(self) -> dict[str, Any]:
        self.active = True
        self.cells = [True] * 20
        self.revealed = True
        return self.get_state()

    def reset(self) -> dict[str, Any]:
        self.active = False
        self.cells = [False] * 20
        self.strokes = []
        self.revealed = False
        self.contributors = []
        return self.get_state()

    @property
    def cleared_pct(self) -> int:
        return int(round((sum(1 for c in self.cells if c) / 20.0) * 100))

    def handle_event(self, event: LiveEvent) -> bool:
        if not self.active or event.type != "danmaku":
            return False
        raw = (event.payload.text or "").strip()
        if not raw:
            return False
        low = raw.casefold()
        if not (low.startswith("刮") or low.startswith("scratch")):
            return False

        zone: int | None = None
        m = re.search(r"(\d{1,2})", raw)
        if m:
            num = int(m.group(1))
            if 1 <= num <= 20:
                zone = num - 1
        if zone is None:
            for kw, candidates in _DIR_ZONES.items():
                if kw in raw:
                    avail = [z for z in candidates if not self.cells[z]]
                    zone = random.choice(avail or list(candidates))
                    break

        self.scratch(event.user.display_name, zone=zone)
        return True

    def get_state(self) -> dict[str, Any]:
        return {
            "active": self.active,
            "title": self.title,
            "prize_text": self.prize_text,
            "prize_sub": self.prize_sub,
            "grid_cols": self.grid_cols,
            "grid_rows": self.grid_rows,
            "cells": list(self.cells),
            "strokes": list(self.strokes),
            "cleared_pct": self.cleared_pct,
            "revealed": self.revealed,
            "contributors": list(self.contributors),
            "presets": list(self.presets),
        }
