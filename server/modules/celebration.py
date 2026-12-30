"""Winter, Christmas, Birthday & Keepsake Celebration Module."""

from __future__ import annotations

import copy
import datetime
import html
import random
import time
from typing import Any
import uuid

from ..core.models import LiveEvent
from ..core.storage import LocalStore

_ORNAMENT_COLORS = ["#5CC8FF", "#9BE4FF", "#F3D08B", "#F48FB1", "#A78BFA", "#6EE7B7"]


def _default_state() -> dict[str, Any]:
    return {
        "atmosphere": {"effect": "off", "intensity": "medium"},
        "stage_mode": "tree",  # "tree" | "giftbox" | "snowman" | "cake" | "wishes" | "certificate"
        "tree": {
            "title": "圣诞许愿树",
            "target": 12,
            "ornaments": [],
            "spotlight_id": None,
            "miracle_triggered": False,
        },
        "giftbox": {
            "title": "冬日神秘盲盒",
            "pool": [
                "清唱一首冬日/圣诞歌曲 🎵",
                "送出 10 秒专属温柔夸夸 💖",
                "戴上圣诞帽/换造型合影 🎅",
                "念一条观众心愿并比心 ✨",
                "解锁一局弹幕小游戏狂欢 🎮",
                "抽取一位幸运观众送上晚安祝福 🌙",
            ],
            "opening": False,
            "last_reveal": None,
            "history": [],
        },
        "snowman": {
            "title": "一起堆雪人",
            "progress": 0,
            "target": 20,
            "stage": 0,
            "contributors": [],
            "last_action": "",
        },
        "cake": {
            "title": "生日许愿蛋糕",
            "host_wish": "愿岁岁年年，常伴彼此 ✨",
            "candles": [],
            "blown_out": False,
            "blown_at": 0,
        },
        "certificate": {
            "visible": True,
            "recipient": "特别嘉宾",
            "award_title": "年度最暖陪伴之星",
            "message": "感谢你一路以来的温柔相伴与点滴支持，愿星河长明、万事顺遂 ✨",
            "date_str": datetime.date.today().isoformat(),
            "issuer": "直播间全体",
        },
        "wishes": [],
    }


class CelebrationModule:
    def __init__(self, store: LocalStore) -> None:
        self._store = store
        self._dirty = False
        self._last_persist_mono = 0.0
        saved = self._store.get_celebration_state()
        self.state: dict[str, Any] = _default_state()
        for k in ("atmosphere", "stage_mode", "tree", "giftbox", "snowman", "cake", "certificate", "wishes"):
            if k in saved:
                if isinstance(self.state[k], dict) and isinstance(saved[k], dict):
                    self.state[k].update(saved[k])
                else:
                    self.state[k] = saved[k]

    def _persist(self, *, force: bool = True) -> None:
        now = time.monotonic()
        if force or now - self._last_persist_mono >= 2.0:
            self._store.save_celebration_state(self.state)
            self._last_persist_mono = now
            self._dirty = False
        else:
            self._dirty = True

    def flush_if_dirty(self) -> None:
        if self._dirty:
            self._persist(force=True)

    def get_state(self) -> dict[str, Any]:
        return copy.deepcopy(self.state)

    def set_atmosphere(self, effect: str | None = None, intensity: str | None = None) -> dict[str, Any]:
        if effect in ("off", "snow", "christmas_gold", "meteor", "birthday_confetti", "fireworks"):
            self.state["atmosphere"]["effect"] = effect
        if intensity in ("low", "medium", "high"):
            self.state["atmosphere"]["intensity"] = intensity
        self._persist()
        return self.get_state()

    def set_stage_mode(self, mode: str) -> dict[str, Any]:
        if mode in ("tree", "giftbox", "snowman", "cake", "wishes", "certificate", "floral"):
            self.state["stage_mode"] = mode
            self._persist()
        return self.get_state()

    def clear_viewer_wishes(self) -> None:
        self.state["wishes"] = []
        self.state["tree"]["ornaments"] = []
        self.state["snowman"]["contributors"] = []
        self._persist()

    def _add_wish(self, user: str, text: str, source: str) -> None:
        clean = text.strip()[:500]
        if not clean:
            return
        self.state["wishes"].append(
            {
                "id": uuid.uuid4().hex[:10],
                "user": (user or "观众").strip()[:24],
                "text": clean,
                "source": source,
                "at": int(time.time() * 1000),
            }
        )
        if len(self.state["wishes"]) > 300:
            self.state["wishes"] = self.state["wishes"][-300:]

    def _add_tree_ornament(self, user: str, text: str) -> bool:
        tree = self.state["tree"]
        idx = len(tree["ornaments"])
        # Deterministic pleasant placement along triangular tree canopy
        row = (idx % 5)
        y = 22 + row * 13 + (idx % 2) * 3
        spread = 8 + row * 8
        x = 50 + (((idx * 37) % 100) / 100.0 * 2 - 1) * spread
        oid = uuid.uuid4().hex[:8]
        tree["ornaments"].append(
            {
                "id": oid,
                "user": (user or "观众").strip()[:24],
                "text": text.strip()[:240],
                "color": _ORNAMENT_COLORS[idx % len(_ORNAMENT_COLORS)],
                "x": round(max(18.0, min(82.0, x)), 1),
                "y": round(max(18.0, min(78.0, y)), 1),
                "at": int(time.time() * 1000),
            }
        )
        if len(tree["ornaments"]) > 60:
            tree["ornaments"] = tree["ornaments"][-60:]
        self._add_wish(user, text, "tree")
        hit_miracle = False
        if len(tree["ornaments"]) >= int(tree.get("target", 12)) and not tree.get("miracle_triggered"):
            tree["miracle_triggered"] = True
            hit_miracle = True
        self._persist()
        return hit_miracle

    def tree_action(self, action: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        p = payload or {}
        tree = self.state["tree"]
        if action == "spotlight":
            tree["spotlight_id"] = p.get("id")
        elif action == "add":
            self._add_tree_ornament(str(p.get("user") or "主播"), str(p.get("text") or "冬日快乐 ✨"))
        elif action == "config":
            if "title" in p:
                tree["title"] = str(p["title"])[:40]
            if "target" in p:
                tree["target"] = max(3, min(int(p["target"]), 100))
        elif action == "reset":
            tree["ornaments"] = []
            tree["spotlight_id"] = None
            tree["miracle_triggered"] = False
        self._persist()
        return self.get_state()

    def giftbox_action(self, action: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        p = payload or {}
        gb = self.state["giftbox"]
        if action == "pool" and isinstance(p.get("pool"), list):
            gb["pool"] = [str(x).strip()[:240] for x in p["pool"] if str(x).strip()][:30]
        elif action == "open":
            pool = gb.get("pool") or ["神秘惊喜一份 ✨"]
            item = random.choice(pool)
            gb["last_reveal"] = {"text": item, "at": int(time.time() * 1000), "id": uuid.uuid4().hex[:8]}
            gb["history"].insert(0, gb["last_reveal"])
            gb["history"] = gb["history"][:20]
        elif action == "reset":
            gb["last_reveal"] = None
            gb["history"] = []
        self._persist()
        return self.get_state()

    def _advance_snowman(self, user: str, part: str = "添了一把雪") -> None:
        sm = self.state["snowman"]
        sm["progress"] = int(sm.get("progress", 0)) + 1
        tgt = max(4, int(sm.get("target", 20)))
        ratio = sm["progress"] / tgt
        sm["stage"] = 4 if ratio >= 1.0 else 3 if ratio >= 0.75 else 2 if ratio >= 0.5 else 1 if ratio >= 0.25 else 0
        sm["last_action"] = f"⛄ {user} {part}"
        if user not in sm["contributors"]:
            sm["contributors"].append(user)
            if len(sm["contributors"]) > 40:
                sm["contributors"] = sm["contributors"][-40:]
        self._persist()

    def snowman_action(self, action: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        p = payload or {}
        if action == "add":
            self._advance_snowman(str(p.get("user") or "观众"), str(p.get("part") or "添了一把雪"))
        elif action == "reset":
            self.state["snowman"]["progress"] = 0
            self.state["snowman"]["stage"] = 0
            self.state["snowman"]["contributors"] = []
            self.state["snowman"]["last_action"] = ""
            self._persist()
        return self.get_state()

    def _add_candle(self, user: str, wish_text: str = "") -> None:
        cake = self.state["cake"]
        cake["blown_out"] = False
        cake["candles"].append({"id": uuid.uuid4().hex[:8], "user": (user or "观众").strip()[:24], "at": int(time.time() * 1000)})
        if len(cake["candles"]) > 36:
            cake["candles"] = cake["candles"][-36:]
        if wish_text.strip():
            self._add_wish(user, wish_text, "cake")
        else:
            self._add_wish(user, "点亮了一根生日蜡烛 🕯️", "cake")
        self._persist()

    def cake_action(self, action: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        p = payload or {}
        cake = self.state["cake"]
        if action == "blow":
            cake["blown_out"] = True
            cake["blown_at"] = int(time.time() * 1000)
            if p.get("host_wish"):
                cake["host_wish"] = str(p["host_wish"])[:300]
        elif action == "relight":
            cake["blown_out"] = False
        elif action in ("add", "light"):
            self._add_candle(str(p.get("user") or "观众"), str(p.get("text") or ""))
        elif action == "config":
            if "title" in p:
                cake["title"] = str(p["title"])[:40]
            if "host_wish" in p:
                cake["host_wish"] = str(p["host_wish"])[:300]
        self._persist()
        return self.get_state()

    def set_certificate(self, payload: dict[str, Any]) -> dict[str, Any]:
        cert = self.state["certificate"]
        for k in ("visible", "recipient", "award_title", "message", "date_str", "issuer"):
            if k in payload:
                cert[k] = payload[k]
        self._persist()
        return self.get_state()

    def on_event(self, event: LiveEvent) -> tuple[bool, dict[str, Any] | None]:
        if event.type != "danmaku":
            return False, None
        txt = (event.payload.text or "").strip()
        if not txt:
            return False, None
        user = event.user.display_name
        low = txt.casefold()

        for kw in ("挂愿望", "许愿", "圣诞快乐"):
            if low.startswith(kw):
                body = txt[len(kw):].strip(" ：:，,")
                if not body:
                    body = "平安喜乐，万事胜意 ✨"
                miracle = self._add_tree_ornament(user, body)
                if miracle:
                    return True, {"highlight": True, "text": f"🎄 心愿树挂满啦！{user} 触发雪夜奇迹！"}
                return True, None

        for kw, part in (("滚雪球", "滚了一个大雪球"), ("堆雪人", "一起堆雪人"), ("戴围巾", "给雪人戴上暖围巾"), ("戴帽子", "给雪人戴上礼帽"), ("胡萝卜", "安上了胡萝卜鼻子"), ("加皇冠", "戴上了星光皇冠")):
            if kw in txt:
                self._advance_snowman(user, part)
                return True, None

        for kw in ("生日快乐", "点灯", "点蜡烛", "生快"):
            if low.startswith(kw) or txt == kw:
                body = txt[len(kw):].strip(" ：:，,")
                self._add_candle(user, body)
                return True, None

        return False, None

    def export_keepsake_html(self, theme_pack: dict[str, Any] | None = None) -> str:
        pack = theme_pack or {}
        venue = html.escape(str(pack.get("labels", {}).get("venue_name") or "Chat Arcade 直播间"))
        wishes = self.state.get("wishes") or []
        cards = []
        for w in reversed(wishes):
            u = html.escape(str(w.get("user") or "观众"))
            t = html.escape(str(w.get("text") or ""))
            cards.append(f'<div class="card"><div class="u">✨ {u}</div><div class="t">{t}</div></div>')
        cards_html = "\n".join(cards) if cards else '<div class="empty">本场暂未收集到观众祝福～</div>'
        return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<title>{venue} · 祝福纪念册</title>
<style>
  body {{ margin: 0; padding: 36px 24px; background: #070b16; color: #f3f8ff; font-family: 'Microsoft YaHei', 'PingFang SC', sans-serif; }}
  .wrap {{ max-width: 980px; margin: 0 auto; }}
  .head {{ display: flex; justify-content: space-between; align-items: center; padding-bottom: 18px; border-bottom: 1px solid rgba(155,228,255,0.22); margin-bottom: 24px; }}
  h1 {{ margin: 0; font-size: 26px; color: #9be4ff; }}
  .btn {{ padding: 8px 16px; border-radius: 10px; border: 1px solid #5cc8ff; background: rgba(92,200,255,0.16); color: #fff; cursor: pointer; font-weight: 700; }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 14px; }}
  .card {{ padding: 16px; border-radius: 14px; background: rgba(15,24,46,0.85); border: 1px solid rgba(243,208,139,0.28); }}
  .u {{ font-size: 13px; font-weight: 800; color: #f3d08b; margin-bottom: 8px; }}
  .t {{ font-size: 14px; line-height: 1.55; color: #e2e8f0; }}
  @media print {{ .btn {{ display: none; }} body {{ background: #fff; color: #0f172a; }} .card {{ background: #f8fafc; border-color: #cbd5e1; }} .u {{ color: #b45309; }} .t {{ color: #1e293b; }} }}
</style>
</head>
<body>
<div class="wrap">
  <div class="head">
    <div><h1>💌 {venue} · 万众祝福纪念册</h1><div style="opacity:0.75;font-size:13px;margin-top:6px;">共收录 {len(wishes)} 条珍贵祝福 · 导出于 {datetime.datetime.now().strftime("%Y-%m-%d %H:%M")}</div></div>
    <button class="btn" onclick="window.print()">打印 / 另存为 PDF</button>
  </div>
  <div class="grid">{cards_html}</div>
</div>
</body>
</html>"""
