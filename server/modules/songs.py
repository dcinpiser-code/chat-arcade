"""Song Request (歌回点歌姬) module inspired by bili-music-player & ordersong plugins."""

from __future__ import annotations

import time
from typing import Any
import uuid

from ..core.models import LiveEvent
from ..core.storage import LocalStore


class SongRequestModule:
    def __init__(self, store: LocalStore) -> None:
        self._store = store
        self.current_song: dict[str, Any] | None = None
        self.queue: list[dict[str, Any]] = []
        self.sung_history: list[dict[str, Any]] = []
        self._last_request_at: dict[str, float] = {}
        self.last_notice: str = ""

    def get_config(self) -> dict[str, Any]:
        return self._store.get_songs_config()

    def update_config(self, patch: dict[str, Any]) -> dict[str, Any]:
        clean = dict(patch)
        if "blacklist" in clean and isinstance(clean["blacklist"], str):
            clean["blacklist"] = [x.strip() for x in clean["blacklist"].splitlines() if x.strip()]
        if "max_per_user" in clean:
            clean["max_per_user"] = max(1, min(int(clean["max_per_user"]), 10))
        if "max_queue" in clean:
            clean["max_queue"] = max(1, min(int(clean["max_queue"]), 150))
        if "min_medal_level" in clean:
            clean["min_medal_level"] = max(0, int(clean["min_medal_level"]))
        if "cooldown_sec" in clean:
            clean["cooldown_sec"] = max(0, min(int(clean["cooldown_sec"]), 600))
        self._store.save_songs_config(clean)
        return self.get_state()

    def get_repertoire(self) -> list[dict[str, Any]]:
        return self._store.get_songs_repertoire()

    def save_repertoire(self, items: list[dict[str, Any]]) -> list[dict[str, Any]]:
        cleaned: list[dict[str, Any]] = []
        for it in items:
            title = str(it.get("title") or "").strip()
            if not title:
                continue
            artist = str(it.get("artist") or "").strip()
            raw_tags = it.get("tags") or []
            if isinstance(raw_tags, str):
                tags = [t.strip() for t in raw_tags.split(",") if t.strip()]
            else:
                tags = [str(t).strip() for t in raw_tags if str(t).strip()]
            cleaned.append({"title": title, "artist": artist, "tags": tags[:6]})
        self._store.save_songs_repertoire(cleaned)
        return cleaned

    def _find_in_repertoire(self, query: str) -> dict[str, Any] | None:
        q = query.strip().casefold()
        if not q:
            return None
        rep = self.get_repertoire()
        for s in rep:
            if s["title"].casefold() == q:
                return s
        for s in rep:
            if q in s["title"].casefold():
                return s
        return None

    def handle_event(self, event: LiveEvent) -> bool:
        cfg = self.get_config()
        if not cfg.get("enabled") or event.type != "danmaku":
            return False
        text = (event.payload.text or "").replace("\u3000", " ").strip()
        if not text:
            return False

        user_key = event.user.stable_id or f"name:{event.user.display_name.casefold()}"
        cancel_kw = str(cfg.get("cancel_keyword") or "取消点歌").strip()
        if cancel_kw and text.casefold().startswith(cancel_kw.casefold()):
            rest = text[len(cancel_kw):].lstrip(" :：").strip().strip("《》「」").casefold()
            if text.casefold() == cancel_kw.casefold() or rest:
                for idx in range(len(self.queue) - 1, -1, -1):
                    if self.queue[idx]["user_key"] == user_key:
                        if not rest or rest in self.queue[idx]["title"].casefold():
                            removed = self.queue.pop(idx)
                            self.last_notice = f"{event.user.display_name} 取消了点歌《{removed['title']}》"
                            return True
                return False

        kw = str(cfg.get("keyword") or "点歌").strip()
        lower = text.casefold()
        kw_lower = kw.casefold()
        if not (lower.startswith(kw_lower + " ") or (len(lower) > len(kw_lower) and lower.startswith(kw_lower) and text[len(kw)] in " :：《「")):
            return False

        raw_song = text[len(kw):].lstrip(" :：").strip().strip("《》「」").strip()[:100]
        if not raw_song:
            return False

        # Blacklist filter
        bl = [str(b).casefold() for b in (cfg.get("blacklist") or []) if str(b).strip()]
        if any(b in raw_song.casefold() for b in bl):
            return False

        # Medal gate
        min_medal = int(cfg.get("min_medal_level") or 0)
        if min_medal > 0 and not event.user.guard_level:
            if (event.user.medal_level or 0) < min_medal:
                return False

        # Queue full check
        if len(self.queue) >= int(cfg.get("max_queue") or 30):
            return False

        # Per-user active limit
        user_active = sum(1 for item in self.queue if item["user_key"] == user_key)
        if user_active >= int(cfg.get("max_per_user") or 2):
            return False

        # Cooldown check
        now_s = time.monotonic()
        cd = int(cfg.get("cooldown_sec") or 0)
        if cd > 0 and (now_s - self._last_request_at.get(user_key, -9999.0)) < cd:
            return False

        matched = self._find_in_repertoire(raw_song)
        if matched is None and not cfg.get("allow_outside_repertoire", True):
            return False

        canonical_title = matched["title"] if matched else raw_song
        artist = matched.get("artist", "") if matched else ""

        # Duplicate check in active queue / current song
        if any(it["title"].casefold() == canonical_title.casefold() for it in self.queue):
            return False
        if self.current_song and self.current_song["title"].casefold() == canonical_title.casefold():
            return False

        is_guard = bool(event.user.guard_level)
        entry = {
            "id": uuid.uuid4().hex[:10],
            "title": canonical_title,
            "artist": artist,
            "in_repertoire": matched is not None,
            "requester": event.user.display_name,
            "user_key": user_key,
            "guard_level": event.user.guard_level,
            "medal_level": event.user.medal_level,
            "priority": is_guard and bool(cfg.get("guard_priority", True)),
            "requested_at": event.occurred_at,
        }

        if entry["priority"]:
            insert_at = 0
            while insert_at < len(self.queue) and self.queue[insert_at].get("priority"):
                insert_at += 1
            self.queue.insert(insert_at, entry)
        else:
            self.queue.append(entry)

        self._last_request_at[user_key] = now_s
        self.last_notice = f"🎵 {event.user.display_name} 点了《{canonical_title}》" + ("（舰长优先）" if entry["priority"] else "")
        return True

    def add_manual(self, title: str, requester: str = "主播自选", artist: str = "") -> dict[str, Any]:
        t = title.strip()[:100]
        if not t:
            raise ValueError("歌名不能为空")
        matched = self._find_in_repertoire(t)
        self.queue.append(
            {
                "id": uuid.uuid4().hex[:10],
                "title": matched["title"] if matched else t,
                "artist": artist.strip() or (matched.get("artist", "") if matched else ""),
                "in_repertoire": matched is not None,
                "requester": requester.strip() or "主播自选",
                "user_key": f"manual:{time.monotonic_ns()}",
                "guard_level": None,
                "medal_level": None,
                "priority": False,
                "requested_at": int(time.time() * 1000),
            }
        )
        return self.get_state()

    def play_next(self) -> dict[str, Any]:
        if self.current_song:
            done = dict(self.current_song)
            done["finished_at"] = int(time.time() * 1000)
            self.sung_history.insert(0, done)
            self.sung_history = self.sung_history[:50]
        self.current_song = self.queue.pop(0) if self.queue else None
        return self.get_state()

    def promote(self, song_id: str) -> dict[str, Any]:
        for idx, it in enumerate(self.queue):
            if it["id"] == song_id and idx > 0:
                item = self.queue.pop(idx)
                self.queue.insert(0, item)
                break
        return self.get_state()

    def remove(self, song_id: str) -> dict[str, Any]:
        self.queue = [it for it in self.queue if it["id"] != song_id]
        return self.get_state()

    def clear_queue(self) -> dict[str, Any]:
        self.queue.clear()
        self.current_song = None
        return self.get_state()

    def _public_song(self, item: dict[str, Any] | None, index: int = 0) -> dict[str, Any] | None:
        if not item:
            return None
        return {
            "id": item["id"],
            "index": index,
            "title": item["title"],
            "artist": item["artist"],
            "in_repertoire": item["in_repertoire"],
            "requester": item["requester"],
            "guard_level": item["guard_level"],
            "priority": item["priority"],
            "requested_at": item["requested_at"],
        }

    def get_state(self) -> dict[str, Any]:
        return {
            "config": self.get_config(),
            "current_song": self._public_song(self.current_song, 0),
            "queue": [self._public_song(it, i + 1) for i, it in enumerate(self.queue)],
            "sung_count": len(self.sung_history),
            "sung_history": [self._public_song(it, i + 1) for i, it in enumerate(self.sung_history[:15])],
            "repertoire_count": len(self.get_repertoire()),
            "last_notice": self.last_notice,
        }
