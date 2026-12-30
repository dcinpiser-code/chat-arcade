"""OBS Utility Widgets: Goal Progress Bar & Stream Timer / BRB / Pomodoro."""

from __future__ import annotations

import copy
import time
from typing import Any

from ..core.models import LiveEvent
from ..core.storage import LocalStore

DEFAULT_WIDGETS_CONFIG: dict[str, Any] = {
    "goal": {
        "enabled": True,
        "title": "本月舰长目标",
        "unit": "舰",
        "current": 0,
        "target": 30,
        "auto_source": "guard",  # "none" | "guard" | "gift_cny" | "songs" | "danmaku"
        "milestone_text": "达成解锁特别企划 ✨",
        "accent": "#5CC8FF",
    },
    "timer": {
        "mode": "countdown",  # "countdown" | "brb" | "pomodoro"
        "title": "即将开播",
        "subtitle": "调试设备中，稍等片刻～",
        "running": False,
        "duration_sec": 300,
        "remaining_sec": 300,
        "ends_at": 0.0,
        "pomo_phase": "focus",  # "focus" | "break"
        "focus_min": 25,
        "break_min": 5,
        "target_datetime": "",
        "celebration_text": "🎄 零点时刻到！愿所有美好如期而至 ✨",
        "reached_zero": False,
    },
}


class WidgetsModule:
    def __init__(self, store: LocalStore) -> None:
        self._store = store
        saved = self._store.get_widgets_config()
        self.goal: dict[str, Any] = copy.deepcopy(DEFAULT_WIDGETS_CONFIG["goal"])
        self.timer: dict[str, Any] = copy.deepcopy(DEFAULT_WIDGETS_CONFIG["timer"])
        if isinstance(saved.get("goal"), dict):
            self.goal.update(saved["goal"])
        if isinstance(saved.get("timer"), dict):
            self.timer.update(saved["timer"])
        # Never resume a stale countdown automatically after restart
        self.timer["running"] = False
        self.timer["ends_at"] = 0.0

    def _persist(self) -> None:
        self._store.save_widgets_config({"goal": self.goal, "timer": self.timer})

    def get_state(self) -> dict[str, Any]:
        self.tick()
        return {
            "goal": copy.deepcopy(self.goal),
            "timer": copy.deepcopy(self.timer),
        }

    def update_goal(self, action: str = "update", payload: dict[str, Any] | None = None) -> dict[str, Any]:
        p = payload or {}
        if action == "delta":
            delta = int(p.get("delta", 1))
            self.goal["current"] = max(0, int(self.goal.get("current", 0)) + delta)
        elif action == "reset":
            self.goal["current"] = 0
        else:
            for k in ("enabled", "title", "unit", "auto_source", "milestone_text", "accent"):
                if k in p:
                    self.goal[k] = p[k]
            if "current" in p:
                self.goal["current"] = max(0, int(p["current"]))
            if "target" in p:
                self.goal["target"] = max(1, int(p["target"]))
        self._persist()
        return self.get_state()

    def on_event(self, event: LiveEvent) -> bool:
        src = self.goal.get("auto_source", "none")
        if src == "none":
            return False
        if src == "guard" and event.type == "guard":
            self.goal["current"] = int(self.goal.get("current", 0)) + 1
            self._persist()
            return True
        if src == "gift_cny" and event.type in ("gift", "super_chat"):
            cny = float(event.payload.price_cny or 0.0)
            if cny >= 1.0:
                self.goal["current"] = int(self.goal.get("current", 0)) + int(round(cny))
                self._persist()
                return True
        if src == "danmaku" and event.type == "danmaku":
            self.goal["current"] = int(self.goal.get("current", 0)) + 1
            self._persist()
            return True
        return False

    def on_song_done(self) -> bool:
        if self.goal.get("auto_source") == "songs":
            self.goal["current"] = int(self.goal.get("current", 0)) + 1
            self._persist()
            return True
        return False

    def update_timer(self, action: str = "configure", payload: dict[str, Any] | None = None) -> dict[str, Any]:
        p = payload or {}
        now = time.time()
        if action == "configure":
            for k in ("mode", "title", "subtitle", "target_datetime", "celebration_text"):
                if k in p:
                    self.timer[k] = str(p[k])
            self.timer["reached_zero"] = False
            if "focus_min" in p:
                self.timer["focus_min"] = max(1, min(int(p["focus_min"]), 180))
            if "break_min" in p:
                self.timer["break_min"] = max(1, min(int(p["break_min"]), 60))
            if "minutes" in p:
                sec = max(10, min(int(float(p["minutes"]) * 60), 7200))
                self.timer["duration_sec"] = sec
                self.timer["remaining_sec"] = sec
                self.timer["running"] = False
                self.timer["ends_at"] = 0.0
            elif self.timer["mode"] == "pomodoro" and not self.timer["running"]:
                sec = int(self.timer["focus_min"]) * 60
                self.timer["pomo_phase"] = "focus"
                self.timer["duration_sec"] = sec
                self.timer["remaining_sec"] = sec
        elif action == "start":
            self.timer["reached_zero"] = False
            tdt = str(self.timer.get("target_datetime") or "").strip()
            if tdt:
                try:
                    import datetime
                    dt = datetime.datetime.fromisoformat(tdt)
                    rem = max(1, int(round(dt.timestamp() - now)))
                    self.timer["duration_sec"] = rem
                    self.timer["remaining_sec"] = rem
                    self.timer["ends_at"] = dt.timestamp()
                    self.timer["running"] = True
                    self._persist()
                    return self.get_state()
                except Exception:
                    pass
            rem = max(1, int(self.timer.get("remaining_sec") or self.timer.get("duration_sec") or 300))
            self.timer["remaining_sec"] = rem
            self.timer["ends_at"] = now + rem
            self.timer["running"] = True
        elif action == "pause":
            self.tick()
            self.timer["running"] = False
            self.timer["ends_at"] = 0.0
        elif action == "reset":
            self.timer["running"] = False
            self.timer["ends_at"] = 0.0
            if self.timer["mode"] == "pomodoro":
                self.timer["pomo_phase"] = "focus"
                self.timer["duration_sec"] = int(self.timer["focus_min"]) * 60
            self.timer["remaining_sec"] = int(self.timer["duration_sec"])
        self._persist()
        return self.get_state()

    def tick(self) -> bool:
        if not self.timer.get("running"):
            return False
        now = time.time()
        rem = max(0, int(round(float(self.timer.get("ends_at", 0.0)) - now)))
        changed = rem != self.timer.get("remaining_sec")
        self.timer["remaining_sec"] = rem
        if rem <= 0:
            if self.timer.get("mode") == "pomodoro":
                next_phase = "break" if self.timer.get("pomo_phase") == "focus" else "focus"
                self.timer["pomo_phase"] = next_phase
                mins = int(self.timer["break_min"] if next_phase == "break" else self.timer["focus_min"])
                sec = mins * 60
                self.timer["duration_sec"] = sec
                self.timer["remaining_sec"] = sec
                self.timer["ends_at"] = now + sec
            else:
                self.timer["running"] = False
                self.timer["ends_at"] = 0.0
                self.timer["reached_zero"] = True
            changed = True
        return changed
