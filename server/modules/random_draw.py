"""Random draw (随机抽签 / 随机分组 / 趣味选项) module."""

from __future__ import annotations

import secrets
import time
from typing import Any
import uuid

from ..core.storage import LocalStore

_SYS_RNG = secrets.SystemRandom()


class RandomDrawModule:
    def __init__(self, store: LocalStore) -> None:
        self._store = store
        self.mode: str = "pick"  # "pick" | "group"
        self.title: str = "随机抽签"
        self.last_items: list[str] = []
        self.results: list[str] = []
        self.groups: list[list[str]] = []
        self.updated_at: int | None = None

    def pick(self, title: str, items: list[str], count: int = 1, allow_duplicate: bool = False) -> dict[str, Any]:
        cleaned = [str(x).strip() for x in items if str(x).strip()]
        if not cleaned:
            raise ValueError("请至少填写一个抽签选项")
        count = max(1, min(int(count), 50))
        if allow_duplicate:
            selected = [_SYS_RNG.choice(cleaned) for _ in range(count)]
        else:
            selected = _SYS_RNG.sample(cleaned, min(count, len(cleaned)))
        self.mode = "pick"
        self.title = title.strip() or "随机抽签"
        self.last_items = cleaned
        self.results = selected
        self.groups = []
        self.updated_at = int(time.time() * 1000)
        return self.get_state()

    def split_groups(self, title: str, items: list[str], group_count: int = 2) -> dict[str, Any]:
        cleaned = [str(x).strip() for x in items if str(x).strip()]
        if len(cleaned) < 2:
            raise ValueError("随机分组至少需要 2 个成员")
        gcount = max(2, min(int(group_count), len(cleaned), 8))
        shuffled = cleaned[:]
        _SYS_RNG.shuffle(shuffled)
        groups: list[list[str]] = [[] for _ in range(gcount)]
        for i, item in enumerate(shuffled):
            groups[i % gcount].append(item)
        self.mode = "group"
        self.title = title.strip() or "随机分组"
        self.last_items = cleaned
        self.results = []
        self.groups = groups
        self.updated_at = int(time.time() * 1000)
        return self.get_state()

    def save_preset(self, name: str, items: list[str], preset_id: str | None = None) -> list[dict[str, Any]]:
        cleaned = [str(x).strip() for x in items if str(x).strip()]
        if not name.strip() or not cleaned:
            raise ValueError("预设名称与内容不能为空")
        presets = self._store.get_draw_presets()
        pid = preset_id or f"preset-{uuid.uuid4().hex[:8]}"
        updated = False
        for p in presets:
            if p.get("id") == pid:
                p["name"] = name.strip()
                p["items"] = cleaned
                updated = True
                break
        if not updated:
            presets.append({"id": pid, "name": name.strip(), "items": cleaned})
        self._store.save_draw_presets(presets)
        return presets

    def delete_preset(self, preset_id: str) -> list[dict[str, Any]]:
        presets = [p for p in self._store.get_draw_presets() if p.get("id") != preset_id]
        self._store.save_draw_presets(presets)
        return presets

    def clear(self) -> dict[str, Any]:
        self.results = []
        self.groups = []
        self.updated_at = None
        return self.get_state()

    def get_state(self) -> dict[str, Any]:
        return {
            "mode": self.mode,
            "title": self.title,
            "results": self.results,
            "groups": self.groups,
            "updated_at": self.updated_at,
            "presets": self._store.get_draw_presets(),
        }
