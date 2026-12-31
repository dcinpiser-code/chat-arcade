"""Integration tests for Chat Arcade v8.0 REST API, 13 built-in games, security boundaries, and WebSockets."""

from __future__ import annotations

from pathlib import Path

from aiohttp import FormData
from aiohttp.test_utils import TestClient, TestServer
import pytest

from server.app import create_app


@pytest.mark.asyncio
async def test_api_lifecycle_and_security(tmp_path: Path):
    root = Path(__file__).resolve().parent.parent
    app = create_app(root_dir=root, data_dir=tmp_path)

    async with TestClient(TestServer(app)) as client:
        # Health & version
        r = await client.get("/api/health")
        assert r.status == 200
        j = await r.json()
        assert j["ok"] is True and j["version"] == "15.0.0"

        # All 13 built-in games listed & served
        r = await client.get("/api/games")
        assert r.status == 200
        ids = {g["id"] for g in (await r.json())["data"]}
        expected_games = {
            "race", "fishing", "quiz", "claw", "pet", "monopoly", "bonk",
            "teatrick", "bossraid", "merge", "plinko", "avatars", "floral",
        }
        assert expected_games.issubset(ids)
        for gid in expected_games:
            assert (await client.get(f"/games/{gid}/index.html")).status == 200

        # Traversal blocked (both raw & URL-encoded)
        assert (await client.get("/games/race/../../server/app.py")).status in (400, 403, 404)
        assert (await client.get("/games/race/%2e%2e/%2e%2e/server/app.py")).status in (400, 403, 404)

        # Scene preset apply (singing enables songs & sets active_view)
        r = await client.post("/api/presets/apply", json={"preset": "singing"})
        assert r.status == 200
        assert (await r.json())["data"]["active_view"] == "songs"

        # Song request via simulator danmaku
        await client.post("/api/simulator/emit", json={"kind": "danmaku", "data": {"uid": 801, "uname": "歌迷甲", "text": "点歌 恋爱循环"}})
        snap = (await (await client.get("/api/state")).json())["data"]
        assert len(snap["songs"]["queue"]) == 1
        assert snap["songs"]["queue"][0]["title"] == "恋爱循环"

        # Impression & Check-in via simulator
        await client.post("/api/simulator/emit", json={"kind": "danmaku", "data": {"uid": 802, "uname": "陪伴星人", "text": "签到"}})
        await client.post("/api/simulator/emit", json={"kind": "danmaku", "data": {"uid": 802, "uname": "陪伴星人", "text": "印象 声音超甜"}})
        snap2 = (await (await client.get("/api/state")).json())["data"]
        assert snap2["checkin"]["total_users"] == 1
        assert any(w["text"] == "声音超甜" for w in snap2["impression"]["words"])

        # Cyber Pet persistence
        r = await client.put("/api/pet/state", json={"level": 3, "hunger": 95})
        assert r.status == 200 and (await r.json())["data"]["level"] == 3

        # Raffle full flow
        r = await client.post("/api/raffle/start", json={"keyword": "冲冲冲", "winner_count": 1, "duration_sec": 0})
        assert r.status == 200
        await client.post("/api/simulator/emit", json={"kind": "danmaku", "data": {"uid": 901, "uname": "小可爱", "text": "冲冲冲"}})
        r = await client.post("/api/raffle/draw", json={})
        assert r.status == 200
        winners = (await r.json())["data"]["winners"]
        assert winners == [{"display_name": "小可爱", "guard_level": None}]

        # Official creds save never echoes secrets back
        r = await client.post("/api/auth/official", json={
            "official_access_key": "MY_AK_VAL",
            "official_access_secret": "MY_SK_VAL",
            "official_app_id": "123456",
            "official_auth_code": "MY_CODE_VAL",
        })
        txt = await r.text()
        assert "MY_AK_VAL" not in txt and "MY_SK_VAL" not in txt and "MY_CODE_VAL" not in txt

        # Upload rejects dangerous file extension
        form = FormData()
        form.add_field("file", b"malicious", filename="bad.exe", content_type="application/octet-stream")
        r = await client.post("/api/media/upload", data=form)
        assert r.status == 400

        # Marshmallow Q&A box flow
        await client.post("/api/simulator/emit", json={"kind": "danmaku", "data": {"uid": 803, "uname": "小棉花", "text": "提问 今晚会聊什么话题呀？"}})
        ms = (await (await client.get("/api/state")).json())["data"]["marshmallow"]
        assert len(ms["items"]) == 1
        mid = ms["items"][0]["id"]
        r_pin = await client.post("/api/marshmallow/pin", json={"id": mid})
        assert r_pin.status == 200 and (await r_pin.json())["data"]["active_card"]["id"] == mid
        await client.post("/api/marshmallow/dismiss")

        # Integrations config (loopback-only, secrets never echoed)
        r_obs = await client.post("/api/integrations/obs/config", json={"obs_ws_url": "ws://127.0.0.1:4455", "obs_ws_password": "OBS_SECRET_PASS"})
        assert r_obs.status == 200 and "OBS_SECRET_PASS" not in (await r_obs.text())
        assert (await r_obs.json())["data"]["has_obs_password"] is True

        # WebSocket delivers initial v3.5.0 state snapshot
        async with client.ws_connect("/ws") as ws:
            msg = await ws.receive_json()
            assert msg["type"] == "state"
            assert msg["data"]["version"] == "15.0.0"

        # v7.0.0 regression guards: trigger next_song, GET CSRF blocked, privacy purge, floral mode
        r_ns = await client.post("/api/trigger/next_song")
        assert r_ns.status == 200
        r_get_trig = await client.get("/api/trigger/panic")
        assert r_get_trig.status in (404, 405)
        r_purge = await client.post("/api/privacy/purge")
        assert r_purge.status == 200
        r_fl = await client.post("/api/celebration/mode", json={"mode": "floral"})
        assert r_fl.status == 200 and (await r_fl.json())["data"]["stage_mode"] == "floral"
        assert (await client.get("/games/_shared/sfx.js")).status == 200
        assert (await client.get("/games/_shared/audio/woodfish_real.wav")).status == 200
        assert (await client.get("/games/_shared/art/fruit_0.png")).status == 200

        # v14.0.0 Guard Lounge & danmaku outfit customization
        r_demo = await client.post("/api/fleet/demo", json={})
        assert r_demo.status == 200
        assert len((await r_demo.json())["data"]["members"]) == 4
        await client.post("/api/simulator/emit", json={"kind": "danmaku", "data": {"uid": 9901, "uname": "白银舰长", "guard_level": 3, "text": "换装 船长 樱花粉 小皇冠 漂浮奶茶"}})
        snap_fleet = (await (await client.get("/api/state")).json())["data"]["fleet"]
        cap = next((m for m in snap_fleet["members"] if m["display_name"] == "白银舰长"), None)
        assert cap is not None
        assert cap["avatar"]["archetype"] == "commander"
        assert cap["avatar"]["palette"] == "sakura"
        assert cap["avatar"]["halo"] == "gold_crown"
        assert cap["avatar"]["companion"] == "milktea_pet"
        assert (await client.get("/games/_shared/juice.js")).status == 200
        assert (await client.get("/games/_shared/arcade.css")).status == 200
        assert (await client.get("/fleet_art/commander.png")).status == 200
        assert (await client.get("/games/_shared/art/teacup_open.png")).status == 200
        async with client.ws_connect("/ws/game") as gws:
            msg = await gws.receive_json()
            assert msg["type"] == "welcome"
            assert msg["version"] == "15.0.0"
            await client.put("/api/settings", json={"theme": "default"})
            tmsg = await gws.receive_json()
            assert tmsg["type"] == "theme" and tmsg["theme"] == "default"
            r_cmd = await client.post("/api/games/race/command", json={"cmd": "switch_topic"})
            assert r_cmd.status == 200
            cmsg = await gws.receive_json()
            assert cmsg["type"] == "game_cmd" and cmsg["game_id"] == "race" and cmsg["cmd"] == "switch_topic"

        # v12.0.0 Origin CSRF guard & session report check
        r_csrf = await client.post("/api/safety/panic", headers={"Origin": "https://evil.example"})
        assert r_csrf.status == 403
        r_ok_orig = await client.post("/api/safety/resume", headers={"Origin": "http://127.0.0.1:17888"})
        assert r_ok_orig.status == 200
        await client.post("/api/songs/next")
        r_rep = await client.get("/api/session/report/markdown")
        assert r_rep.status == 200
        rep_txt = await r_rep.text()
        assert "恋爱循环" in rep_txt and "歌迷甲" in rep_txt

        # Malformed JSON returns 400 cleanly
        r_bad = await client.put("/api/settings", data="{bad-json", headers={"Content-Type": "application/json"})
        assert r_bad.status == 400

        # v4.0.0 Safety Panic / Resume / Quiet / Privacy / Config Export
        r_p = await client.post("/api/safety/panic")
        assert r_p.status == 200 and (await r_p.json())["data"]["panic_active"] is True
        r_res = await client.post("/api/safety/resume")
        assert r_res.status == 200 and (await r_res.json())["data"]["panic_active"] is False
        r_q = await client.post("/api/safety/quiet", json={"enabled": True})
        assert r_q.status == 200 and (await r_q.json())["data"]["asmr_quiet_mode"] is True

        # Config export must NEVER leak secrets
        r_exp = await client.get("/api/config/export")
        assert r_exp.status == 200
        exp_text = await r_exp.text()
        assert "MY_AK_VAL" not in exp_text and "OBS_SECRET_PASS" not in exp_text

        # Marshmallow batch import + Widgets + Session highlight + Trigger
        r_mi = await client.post("/api/marshmallow/import", json={"text": "问题1\n问题2", "source_label": "Popi", "mode": "line"})
        assert r_mi.status == 200 and (await r_mi.json())["data"]["added"] == 2

        # v12.0.0: 5000-char multi-paragraph Marshmallow + edit + display + settings clamping
        long_letter = ("第一段：感谢陪伴！\n" + "星光" * 400) + "\n\n" + ("第二段：祝越来越好！\n" + "开心" * 400)
        r_ml = await client.post("/api/marshmallow/add", json={"user_name": "长信观众", "text": long_letter})
        assert r_ml.status == 200
        items = (await r_ml.json())["data"]["items"]
        last_item = items[-1]
        assert len(last_item["text"]) > 1600 and "\n\n" in last_item["text"]
        r_me = await client.post("/api/marshmallow/edit", json={"id": last_item["id"], "text": "已编辑的长信\n\n第二段"})
        assert r_me.status == 200
        r_md = await client.post("/api/marshmallow/display", json={"font_size": 30, "auto_scroll": True, "fill_viewport": True})
        assert r_md.status == 200 and (await r_md.json())["data"]["display"]["font_size"] == 30
        r_sv9 = await client.put("/api/settings", json={"overlay_card_width": 9999, "overlay_list_limit": 99, "overlay_position": "top-right", "overlay_game_fill": "wide", "close_to_tray": False})
        assert r_sv9.status == 200
        s9 = (await r_sv9.json())["data"]
        assert s9["overlay_card_width"] == 1600 and s9["overlay_list_limit"] == 20 and s9["overlay_position"] == "top-right" and s9["close_to_tray"] is False

        # v12.0.0: Bilibili presets & 36-candle cake
        r_bp = await client.post("/api/gifts/presets/bilibili", json={})
        assert r_bp.status == 200 and len((await r_bp.json())["data"]) == 10
        for i in range(30):
            r_ck = await client.post("/api/celebration/cake/light", json={"user": f"U{i}"})
            assert r_ck.status == 200
        assert len((await r_ck.json())["data"]["cake"]["candles"]) == 30
        r_wg = await client.post("/api/widgets/goal", json={"action": "delta", "delta": 2})
        assert r_wg.status == 200 and (await r_wg.json())["data"]["goal"]["current"] == 2
        r_tr = await client.post("/api/trigger/highlight")
        assert r_tr.status == 200
        r_srt = await client.get("/api/session/highlights/srt")
        assert r_srt.status == 200 and "00:00:" in (await r_srt.text())

        # v4.5.0 Celebration & Keepsake tests
        await client.post("/api/simulator/emit", json={"kind": "danmaku", "data": {"uid": 804, "uname": "冬日旅人", "text": "挂愿望 圣诞快乐"}})
        await client.post("/api/simulator/emit", json={"kind": "danmaku", "data": {"uid": 805, "uname": "寿星粉", "text": "生日快乐 永远开心"}})
        await client.post("/api/simulator/emit", json={"kind": "danmaku", "data": {"uid": 806, "uname": "雪人控", "text": "滚雪球"}})
        snap_c = (await (await client.get("/api/state")).json())["data"]["celebration"]
        assert len(snap_c["tree"]["ornaments"]) == 1
        assert len(snap_c["cake"]["candles"]) == 31
        assert snap_c["snowman"]["progress"] == 1
        assert (await client.post("/api/trigger/blow_candles")).status == 200
        assert (await client.post("/api/trigger/snow_toggle")).status == 200
        r_keep = await client.get("/api/celebration/keepsake/html")
        assert r_keep.status == 200 and "<!DOCTYPE html>" in (await r_keep.text())

        # v4.6.0 Floral Shadowbox Frame tests
        await client.post("/api/simulator/emit", json={"kind": "danmaku", "data": {"uid": 807, "uname": "花艺粉", "text": "插花 圣诞快乐"}})
        await client.post("/api/simulator/emit", json={"kind": "danmaku", "data": {"uid": 808, "uname": "蓝花控", "text": "蓝花"}})
        r_fl = await client.get("/api/floral/state")
        assert r_fl.status == 200 and (await r_fl.json())["data"]["planted_count"] >= 2
        assert (await client.post("/api/floral/seal", json={"sealed": True})).status == 200

        # v12.0.0: Marshmallow stamp, Hype pulse, Guard boarding pass serial, Lottie .json upload
        r_st = await client.post("/api/marshmallow/stamp", json={"id": "good", "label": "好问题", "style": "pink"})
        assert r_st.status == 200 and (await r_st.json())["data"]["active_stamp"]["label"] == "好问题"
        r_stc = await client.post("/api/marshmallow/stamp/clear", json={})
        assert r_stc.status == 200 and (await r_stc.json())["data"]["active_stamp"] is None

        r_hp = await client.post("/api/hype/pulse", json={"weight": 85, "emote_key": "love"})
        assert r_hp.status == 200 and (await r_hp.json())["data"]["fever"] is True

        r_gp = await client.post("/api/gifts/preview/rule-guard-3", json={})
        assert r_gp.status == 200
        g_trig = (await r_gp.json())["data"][0]
        assert g_trig["captain_serial"] == 18 and g_trig["medal_level"] == 24

        lottie_form = FormData()
        lottie_form.add_field("file", b'{"v":"5.5.7","fr":30,"ip":0,"op":10,"w":100,"h":100}', filename="fx.json", content_type="application/json")
        r_lot = await client.post("/api/media/upload", data=lottie_form)
        assert r_lot.status == 200 and (await r_lot.json())["data"]["filename"].endswith(".json")

        # v12.0.0: PreFlight, ScratchCard, SwipeReview, Mascot Prop & render_tier
        r_pf = await client.get("/api/preflight")
        assert r_pf.status == 200 and (await r_pf.json())["data"]["version"] == "15.0.0"

        # v15.0.0 Multi-Persona AI Audience Playtester
        r_pt = await client.post("/api/simulator/playtest", json={"persona": "tactical_party", "target": "teatrick"})
        assert r_pt.status == 200 and (await r_pt.json())["data"]["emitted"] == 18

        r_sc_start = await client.post("/api/scratch/start", json={"title": "测试刮刮乐", "prize_text": "神秘大奖"})
        assert r_sc_start.status == 200 and (await r_sc_start.json())["data"]["active"] is True
        await client.post("/api/simulator/emit", json={"kind": "danmaku", "data": {"uid": 951, "uname": "刮奖侠", "text": "刮1"}})
        r_sc_rev = await client.post("/api/scratch/reveal", json={})
        assert r_sc_rev.status == 200 and (await r_sc_rev.json())["data"]["revealed"] is True

        r_rv_add = await client.post("/api/review/add", json={"title": "手绘贺图", "author": "画师A", "text": "超可爱！"})
        assert r_rv_add.status == 200 and (await r_rv_add.json())["data"]["current"]["title"] == "手绘贺图"
        await client.post("/api/simulator/emit", json={"kind": "danmaku", "data": {"uid": 952, "uname": "评委1", "text": "右"}})
        r_rv_sw = await client.post("/api/review/swipe", json={"direction": "right"})
        assert r_rv_sw.status == 200 and len((await r_rv_sw.json())["data"]["approved"]) == 1

        r_tier = await client.put("/api/settings", json={"render_tier": "cinema", "mascot_camera": "bust"})
        assert r_tier.status == 200 and (await r_tier.json())["data"]["render_tier"] == "cinema" and (await r_tier.json())["data"]["mascot_camera"] == "bust"
        assert (await client.post("/api/mascot/prop", json={"kind": "milktea", "text": "干杯"})).status == 200


def test_oss_core_cleanliness_guard():
    """Ensure core OSS files contain zero hardcoded personal identifiers or room IDs."""
    root = Path(__file__).resolve().parent.parent
    forbidden = ("星间泉", "25481267", "1688280199", "哈基泉", "恒星制梦馆", "小棉花", "织梦", "izumi", "qq秀", "qq-show", "纪念碑谷")
    targets = (
        list((root / "server").rglob("*.py"))
        + list((root / "web" / "src").rglob("*.vue"))
        + list((root / "web" / "src").rglob("*.ts"))
        + list((root / "games").rglob("*.html"))
        + list((root / "games").rglob("*.json"))
        + list((root / "games").rglob("*.js"))
        + list((root / "docs").glob("*.md"))
    )
    targets += [
        root / "themes" / "default" / "theme.json",
        root / "themes" / "aurora" / "theme.json",
        root / "themes" / "_example_pack" / "theme.json",
        root / "LICENSE",
        root / "README.md",
        root / "CHANGELOG.md",
        root / "DESIGN.md",
        root / "site" / "index.html",
        root / "THIRD_PARTY_NOTICES.md",
        root / "pyproject.toml",
        root / "web" / "package.json",
    ]
    for p in targets:
        if not p.is_file():
            continue
        text = p.read_text(encoding="utf-8", errors="ignore").lower()
        for token in forbidden:
            assert token.lower() not in text, f"OSS leak detected: {token!r} in {p}"
