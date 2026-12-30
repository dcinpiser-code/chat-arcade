"""Preserved Flower Shadowbox Frame (弹幕永生花相框) mosaic engine."""

from __future__ import annotations

import copy
import io
import math
import random
import time
from typing import Any

from ..core.models import LiveEvent
from ..core.storage import LocalStore

_COLOR_KW_MAP = {
    "蓝花": "blue",
    "红花": "red",
    "金花": "gold",
    "黄花": "gold",
    "绿花": "green",
    "粉花": "pink",
    "白花": "white",
}


def _classify_hue(r: int, g: int, b: int) -> str:
    if r > 225 and g > 225 and b > 225:
        return "white"
    if r >= g and r >= b:
        if g > 165 and b < 140:
            return "gold"
        if b > 140:
            return "pink"
        return "red"
    if g >= r and g >= b:
        return "green"
    return "blue"


def _build_template_cells(template_id: str, grid_size: int) -> list[dict[str, Any]]:
    cells: list[dict[str, Any]] = []
    half = (grid_size - 1) / 2.0
    idx = 0
    for gy in range(grid_size):
        for gx in range(grid_size):
            nx = (gx - half) / half
            ny = (gy - half) / half
            dist = math.hypot(nx, ny)
            ang = math.atan2(ny, nx)
            hex_c = None

            if template_id == "wreath":
                if 0.44 <= dist <= 0.88:
                    if ny > 0.45 and abs(nx) < 0.32:
                        hex_c = "#e11d48" if (gx + gy) % 2 == 0 else "#f3d08b"
                    elif (gx * 7 + gy * 13) % 11 == 0:
                        hex_c = "#ef4444"
                    elif (gx * 3 + gy * 5) % 9 == 0:
                        hex_c = "#f3d08b"
                    else:
                        hex_c = "#15803d" if (gx + gy) % 2 == 0 else "#22c55e"
            elif template_id == "snowflake":
                arm = abs(math.sin(ang * 3.0))
                if dist <= 0.18 or (dist <= 0.90 and (arm < 0.22 or (0.45 <= dist <= 0.56 and arm < 0.5))):
                    hex_c = "#ffffff" if dist < 0.22 else ("#9be4ff" if (gx + gy) % 2 == 0 else "#5cc8ff")
            elif template_id == "cake":
                if -0.25 <= nx <= 0.25 and -0.82 <= ny <= -0.58:
                    hex_c = "#fbbf24" if ny < -0.68 else "#ffffff"
                elif -0.45 <= nx <= 0.45 and -0.55 <= ny <= -0.10:
                    hex_c = "#f48fb1" if ny < -0.40 else "#fff1f2"
                elif -0.72 <= nx <= 0.72 and -0.05 <= ny <= 0.65:
                    hex_c = "#f3d08b" if ny < 0.08 else ("#fda4af" if (gx + gy) % 2 == 0 else "#ffe4e6")
            elif template_id == "cat":
                ear_l = math.hypot(nx + 0.42, ny + 0.48) < 0.24
                ear_r = math.hypot(nx - 0.42, ny + 0.48) < 0.24
                head = math.hypot(nx, ny + 0.12) < 0.48
                body = math.hypot(nx * 0.95, (ny - 0.45) * 0.9) < 0.46
                if head or ear_l or ear_r or body:
                    if 0.20 <= ny <= 0.30 and abs(nx) < 0.36:
                        hex_c = "#f3d08b"
                    else:
                        hex_c = "#9be4ff" if (gx + gy) % 2 == 0 else "#a78bfa"

            if hex_c:
                r = int(hex_c[1:3], 16)
                g = int(hex_c[3:5], 16)
                b = int(hex_c[5:7], 16)
                cells.append(
                    {
                        "idx": idx,
                        "x": gx,
                        "y": gy,
                        "hex": hex_c,
                        "hue_group": _classify_hue(r, g, b),
                        "variety": (gx * 3 + gy * 7) % 5,
                        "planted": False,
                        "user": "",
                        "note": "",
                        "at": 0,
                    }
                )
                idx += 1
    return cells


class FloralFrameModule:
    def __init__(self, store: LocalStore) -> None:
        self._store = store
        self._dirty = False
        self._last_persist_mono = 0.0
        self._last_user_ms: dict[str, int] = {}
        saved = self._store.get_floral_state()
        if saved and isinstance(saved.get("cells"), list) and saved["cells"]:
            self.state = saved
        else:
            self.state = self._make_state("wreath", "single", "wood", "冬日永生花画框")
            self._store.save_floral_state(self.state)

    def _make_state(self, template_id: str, scale: str, frame_style: str, title: str, cells: list[dict[str, Any]] | None = None) -> dict[str, Any]:
        grid_size = 26 if scale == "epic" else 16
        grid_cells = cells if cells is not None else _build_template_cells(template_id, grid_size)
        return {
            "title": title[:40],
            "template_id": template_id,
            "scale": scale,
            "frame_style": frame_style if frame_style in ("wood", "gold", "crystal") else "wood",
            "grid_size": grid_size,
            "sealed": False,
            "total_cells": len(grid_cells),
            "planted_count": sum(1 for c in grid_cells if c.get("planted")),
            "contributors": [],
            "recent_plants": [],
            "cells": grid_cells,
        }

    def _persist(self, *, force: bool = True) -> None:
        now = time.monotonic()
        if force or now - self._last_persist_mono >= 2.0:
            self._store.save_floral_state(self.state)
            self._last_persist_mono = now
            self._dirty = False
        else:
            self._dirty = True

    def flush_if_dirty(self) -> None:
        if self._dirty:
            self._persist(force=True)

    def get_state(self) -> dict[str, Any]:
        return copy.deepcopy(self.state)

    def get_summary(self) -> dict[str, Any]:
        return {
            "title": self.state.get("title", "冬日永生花相框"),
            "template_id": self.state.get("template_id", "wreath"),
            "scale": self.state.get("scale", "single"),
            "frame_style": self.state.get("frame_style", "wood"),
            "grid_size": self.state.get("grid_size", 16),
            "sealed": bool(self.state.get("sealed", False)),
            "total_cells": int(self.state.get("total_cells", 0)),
            "planted_count": int(self.state.get("planted_count", 0)),
            "contributor_count": len(self.state.get("contributors") or []),
            "recent_plants": list(self.state.get("recent_plants") or []),
        }

    def select_template(self, template_id: str = "wreath", scale: str = "single", frame_style: str = "wood", title: str = "") -> dict[str, Any]:
        if template_id not in ("wreath", "snowflake", "cake", "cat"):
            template_id = "wreath"
        sc = "epic" if scale == "epic" else "single"
        titles = {"wreath": "冬日圣诞永生花相框", "snowflake": "冬日冰晶永生花相框", "cake": "星光生日永生花相框", "cat": "星海萌猫永生花相框"}
        self.state = self._make_state(template_id, sc, frame_style, title or titles[template_id])
        self._persist()
        return self.get_state()

    def set_frame_style(self, frame_style: str | None = None, title: str | None = None) -> dict[str, Any]:
        if frame_style in ("wood", "gold", "crystal"):
            self.state["frame_style"] = frame_style
        if title is not None and title.strip():
            self.state["title"] = title.strip()[:40]
        self._persist()
        return self.get_state()

    def set_sealed(self, sealed: bool) -> dict[str, Any]:
        self.state["sealed"] = bool(sealed)
        self._persist()
        return self.get_state()

    def reset_progress(self) -> dict[str, Any]:
        for c in self.state.get("cells", []):
            c["planted"] = False
            c["user"] = ""
            c["note"] = ""
            c["at"] = 0
        self.state["planted_count"] = 0
        self.state["sealed"] = False
        self.state["contributors"] = []
        self.state["recent_plants"] = []
        self._persist()
        return self.get_state()

    def load_custom_image(self, image_bytes: bytes, title: str = "专属定制永生花相框", scale: str = "single") -> dict[str, Any]:
        if len(image_bytes) > 10 * 1024 * 1024:
            raise ValueError("图片过大（上限 10 MB）")
        from PIL import Image

        try:
            img = Image.open(io.BytesIO(image_bytes)).convert("RGBA")
        except Exception as exc:
            raise ValueError("无法解析图片文件") from exc

        sc = "epic" if scale == "epic" else "single"
        grid_size = 26 if sc == "epic" else 16
        w, h = img.size
        side = min(w, h)
        left = (w - side) // 2
        top = (h - side) // 2
        img = img.crop((left, top, left + side, top + side)).resize((grid_size, grid_size), Image.Resampling.LANCZOS)

        cells: list[dict[str, Any]] = []
        idx = 0
        for gy in range(grid_size):
            for gx in range(grid_size):
                r, g, b, a = img.getpixel((gx, gy))
                if a < 40:
                    continue
                cells.append(
                    {
                        "idx": idx,
                        "x": gx,
                        "y": gy,
                        "hex": f"#{r:02x}{g:02x}{b:02x}",
                        "hue_group": _classify_hue(r, g, b),
                        "variety": (gx * 3 + gy * 7) % 5,
                        "planted": False,
                        "user": "",
                        "note": "",
                        "at": 0,
                    }
                )
                idx += 1
        if not cells:
            raise ValueError("图片有效像素为空")
        self.state = self._make_state("custom", sc, self.state.get("frame_style", "wood"), title or "专属定制永生花相框", cells=cells)
        self._persist()
        return self.get_state()

    def _plant_cells(self, user: str, count: int, note: str = "", hue_pref: str | None = None) -> tuple[list[dict[str, Any]], bool]:
        unplanted = [c for c in self.state.get("cells", []) if not c.get("planted")]
        if not unplanted:
            return [], False
        chosen: list[dict[str, Any]] = []
        if hue_pref:
            matching = [c for c in unplanted if c.get("hue_group") == hue_pref]
            random.shuffle(matching)
            chosen.extend(matching[:count])
        if len(chosen) < count:
            rest = [c for c in unplanted if c not in chosen]
            random.shuffle(rest)
            chosen.extend(rest[: count - len(chosen)])

        now_ms = int(time.time() * 1000)
        clean_user = (user or "观众").strip()[:24]
        clean_note = note.strip()[:200]
        for c in chosen:
            c["planted"] = True
            c["user"] = clean_user
            c["note"] = clean_note
            c["at"] = now_ms

        self.state["planted_count"] = sum(1 for c in self.state.get("cells", []) if c.get("planted"))
        if clean_user not in self.state["contributors"]:
            self.state["contributors"].append(clean_user)
            if len(self.state["contributors"]) > 300:
                self.state["contributors"] = self.state["contributors"][-300:]
        for c in chosen[:3]:
            self.state["recent_plants"].insert(0, {"idx": c["idx"], "user": clean_user, "note": clean_note, "hex": c["hex"], "variety": c["variety"], "at": now_ms})
        self.state["recent_plants"] = self.state["recent_plants"][:12]

        just_completed = False
        if self.state["planted_count"] >= self.state["total_cells"] and not self.state.get("sealed"):
            self.state["sealed"] = True
            just_completed = True
        self._persist()
        return [copy.deepcopy(c) for c in chosen], just_completed

    def plant_burst(self, user: str = "主播", count: int = 5, note: str = "") -> tuple[list[dict[str, Any]], bool]:
        return self._plant_cells(user, max(1, min(count, 50)), note)

    def on_event(self, event: LiveEvent) -> tuple[bool, list[dict[str, Any]], bool]:
        user = event.user.display_name
        if event.type == "guard":
            planted, done = self._plant_cells(user, 12, "大航海花束")
            return bool(planted), planted, done
        if event.type == "super_chat":
            planted, done = self._plant_cells(user, 8, "SC 祝福花束")
            return bool(planted), planted, done
        if event.type == "gift":
            cny = float(event.payload.price_cny or 0.0)
            cnt = min(10, max(2, int(cny // 2) + 2)) if cny > 0 else 2
            planted, done = self._plant_cells(user, cnt, f"赠送 {event.payload.gift_name or '礼物'}")
            return bool(planted), planted, done
        if event.type != "danmaku":
            return False, [], False

        txt = (event.payload.text or "").strip()
        if not txt:
            return False, [], False

        uid_key = event.user.platform_user_id or user
        now_ms = event.occurred_at or int(time.time() * 1000)
        if now_ms - self._last_user_ms.get(uid_key, 0) < 2500:
            return False, [], False

        hue_pref = None
        note = ""
        matched = False
        for kw, hue in _COLOR_KW_MAP.items():
            if txt.startswith(kw):
                matched = True
                hue_pref = hue
                note = txt[len(kw):].strip(" ：:，,")
                break
        if not matched:
            for kw in ("插花", "种花", "送花", "贴花"):
                if txt.startswith(kw):
                    matched = True
                    note = txt[len(kw):].strip(" ：:，,")
                    break
        if not matched:
            return False, [], False

        self._last_user_ms[uid_key] = now_ms
        planted, done = self._plant_cells(user, 1, note, hue_pref=hue_pref)
        return bool(planted), planted, done
