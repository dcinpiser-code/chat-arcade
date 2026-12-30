"""Unit tests for Chat Arcade v8.0 core models, adapters, modules, and security guards."""

from __future__ import annotations

import io
from pathlib import Path
import zipfile

import pytest

from server.adapters.jlivertool import map_jlivertool_event
from server.core.event_router import EventRouter
from server.core.games_manager import GamesManager
from server.core.models import LiveEvent, LivePayload, LiveUser
from server.core.storage import LocalStore
from server.modules.checkin import CheckInAnnouncerModule
from server.modules.gift_rules import GiftRulesEngine
from server.modules.impression import ImpressionAnalyticsModule
from server.modules.poll import PollModule
from server.modules.queue import QueueModule
from server.modules.quiz import QuizModule
from server.modules.raffle import RaffleModule
from server.modules.random_draw import RandomDrawModule
from server.modules.songs import SongRequestModule


def _dm(uid: str | None, name: str, text: str, medal: int = 0, guard: int | None = None, eid: str | None = None) -> LiveEvent:
    return LiveEvent(
        type="danmaku",
        room_id="100",
        user=LiveUser(platform_user_id=uid, display_name=name, medal_level=medal, guard_level=guard),
        payload=LivePayload(text=text),
        source="simulator",
        event_id=eid or f"e-{uid}-{name}-{text}",
    )


@pytest.mark.asyncio
async def test_event_router_dedupe_and_room_reset():
    router = EventRouter(max_dedupe=10)
    seen = []
    router.subscribe(lambda ev: seen.append(ev.event_id))

    e1 = _dm("1", "A", "hi", eid="dup1")
    e2 = _dm("1", "A", "hi", eid="dup1")
    assert await router.publish(e1) is True
    assert await router.publish(e2) is False
    assert router.dropped_duplicates == 1
    assert seen == ["dup1"]

    router.reset_room("200")
    e3 = _dm("1", "A", "hi", eid="dup1")
    e3.room_id = "200"
    assert await router.publish(e3) is True


def test_jlivertool_mapping():
    dm = map_jlivertool_event(
        {"type": "NewDanmu", "data": {"uid": 42, "uname": "小泉粉", "msg": "抽奖", "medal_level": 10, "timestamp": 1700000000}},
        "12345",
    )
    assert dm is not None and dm.type == "danmaku" and dm.user.platform_user_id == "42" and dm.payload.text == "抽奖"

    gf = map_jlivertool_event(
        {"type": "NewGift", "data": {"uid": 42, "uname": "小泉粉", "gift_name": "小心心", "num": 3, "coin_type": "gold", "price_milli_yuan": 300}},
        "12345",
    )
    assert gf is not None and gf.type == "gift" and gf.payload.gift_id is None and gf.payload.paid is True and gf.payload.price_cny == 0.3

    ls = map_jlivertool_event({"type": "LiveStart"}, "12345")
    assert ls is not None and ls.type == "live_start"


def test_raffle_lifecycle_and_fairness(tmp_path: Path):
    store = LocalStore(tmp_path)
    rf = RaffleModule(store)
    rf.start({"title": "测试抽奖", "keyword": "抽奖", "match_mode": "exact", "winner_count": 2, "exclude_names": ["房管"], "no_repeat_winners": True})

    assert rf.handle_event(_dm("1", "甲", "抽奖")) is True
    assert rf.handle_event(_dm("1", "甲", "抽奖")) is False
    assert rf.handle_event(_dm("2", "乙", "抽奖呀")) is False
    assert rf.handle_event(_dm("3", "房管", "抽奖")) is False
    assert rf.handle_event(_dm("4", "丙", "抽奖", guard=3)) is True
    assert rf.handle_event(_dm(None, "无UID观众", "抽奖")) is True
    assert rf.identity_warning is not None

    state = rf.draw()
    assert state["state"] == "completed"
    assert len(state["winners"]) == 2
    assert len(store.get_raffle_history()) == 1

    state2 = rf.draw(reroll_reason="中奖者不在")
    assert len(state2["reroll_logs"]) == 1
    assert state2["reroll_logs"][0]["reason"] == "中奖者不在"

    csv_text = rf.export_history_csv()
    assert "测试抽奖" in csv_text and "中奖者不在" in csv_text

    rf.reset()
    rf.start({"keyword": "无", "winner_count": 3})
    empty_state = rf.draw()
    assert empty_state["winners"] == []


def test_random_draw_and_presets(tmp_path: Path):
    store = LocalStore(tmp_path)
    draw = RandomDrawModule(store)
    res = draw.pick("点名", ["A", "B", "C", "D"], count=2)
    assert len(res["results"]) == 2 and len(set(res["results"])) == 2

    grp = draw.split_groups("分组", ["A", "B", "C", "D", "E"], group_count=2)
    assert len(grp["groups"]) == 2
    assert sorted(sum(grp["groups"], [])) == ["A", "B", "C", "D", "E"]

    presets = draw.save_preset("我的预设", ["1", "2"])
    assert any(p["name"] == "我的预设" for p in presets)


def test_poll_and_change_vote():
    poll = PollModule()
    with pytest.raises(ValueError):
        poll.start("太少", ["只有一个"])
    poll.start("选啥", ["歌回", "游戏"], allow_change_vote=True)
    assert poll.handle_event(_dm("1", "A", "1")) is True
    assert poll.handle_event(_dm("1", "A", "2")) is True
    st = poll.get_state()
    assert st["options"][0]["count"] == 0 and st["options"][1]["count"] == 1

    poll.start("锁票", ["A", "B"], allow_change_vote=False)
    assert poll.handle_event(_dm("1", "X", "1")) is True
    assert poll.handle_event(_dm("1", "X", "2")) is False


def test_queue_module():
    q = QueueModule()
    q.configure(enabled=True, keyword="排队")
    assert q.handle_event(_dm("1", "A", "排队 点歌")) is True
    assert q.handle_event(_dm("1", "A", "排队 重复")) is False
    assert q.handle_event(_dm("2", "B", "排队 开黑", guard=3)) is True
    q.move_to_front(1)
    assert q.get_state()["items"][0]["display_name"] == "B"
    q.pop_next()
    assert q.get_state()["done_count"] == 1


def test_song_request_guard_priority_and_cancel(tmp_path: Path):
    store = LocalStore(tmp_path)
    songs = SongRequestModule(store)
    songs.update_config({"enabled": True, "guard_priority": True, "cooldown_sec": 0, "blacklist": ["禁曲"]})

    assert songs.handle_event(_dm("1", "普通观众", "点歌 晴天")) is True
    assert songs.handle_event(_dm("2", "普通观众2", "点歌 晴天")) is False  # duplicate song
    assert songs.handle_event(_dm("3", "捣乱君", "点歌 禁曲测试")) is False  # blacklist
    assert songs.handle_event(_dm("9", "舰长大人", "点歌 恋爱循环", guard=3)) is True

    st = songs.get_state()
    assert [s["title"] for s in st["queue"]] == ["恋爱循环", "晴天"]
    assert st["queue"][0]["priority"] is True

    # Viewer cancels own song
    assert songs.handle_event(_dm("1", "普通观众", "取消点歌")) is True
    assert len(songs.get_state()["queue"]) == 1

    # Advance to stage
    st2 = songs.play_next()
    assert st2["current_song"]["title"] == "恋爱循环"
    assert st2["queue"] == []


def test_impression_wordcloud_and_analytics():
    imp = ImpressionAnalyticsModule()
    assert imp.handle_event(_dm("1", "粉丝甲", "印象 歌回神仙")) is True
    # Duplicate same tag from same user shouldn't inflate explicit weight
    assert imp.handle_event(_dm("1", "粉丝甲", "印象 歌回神仙")) is True
    assert imp.handle_event(_dm("2", "粉丝乙", "声音超甜")) is True
    assert imp.handle_event(_dm("3", "粉丝丙", "抽奖")) is True  # stop-word ignored in cloud

    st = imp.get_state()
    assert st["metrics"]["danmaku_count"] == 4
    assert st["metrics"]["active_viewers"] == 3
    words = {w["text"]: w for w in st["words"]}
    assert "歌回神仙" in words and words["歌回神仙"]["explicit"] is True and words["歌回神仙"]["weight"] == 3
    assert "声音超甜" in words
    assert "抽奖" not in words


def test_checkin_and_welcome_announcer(tmp_path: Path):
    store = LocalStore(tmp_path)
    chk = CheckInAnnouncerModule(store)
    chk.update_config({"checkin_enabled": True, "welcome_enabled": True, "welcome_min_medal": 10, "cooldown_ms": 500})

    n1 = chk.handle_event(_dm("10", "早起鸟", "签到"))
    assert n1 is not None and n1["kind"] == "checkin" and "早起鸟" in n1["text"]
    # Second check-in same day returns None
    assert chk.handle_event(_dm("10", "早起鸟", "签到")) is None
    assert chk.get_state()["total_users"] == 1

    # Enter below medal level ignored; high medal welcomed
    low_enter = LiveEvent(type="enter", room_id="1", user=LiveUser(platform_user_id="11", display_name="路人", medal_level=2))
    high_enter = LiveEvent(type="enter", room_id="1", user=LiveUser(platform_user_id="12", display_name="老粉", medal_level=15))
    assert chk.handle_event(low_enter) is None
    w = chk.handle_event(high_enter)
    assert w is not None and w["kind"] == "welcome" and "老粉" in w["text"]


def test_gift_rules_match_and_cooldown(tmp_path: Path):
    store = LocalStore(tmp_path)
    engine = GiftRulesEngine(store)
    engine.save_rules([
        {
            "id": "r1",
            "name": "小心心",
            "enabled": True,
            "match_type": "gift_name",
            "gift_name": "小心心",
            "effect": "sakura",
            "banner_text": "{user} x{count}",
            "cooldown_ms": 5000,
            "merge_window_ms": 5000,
            "max_per_minute": 10,
        }
    ])
    ev = LiveEvent(
        type="gift",
        room_id="1",
        user=LiveUser(platform_user_id="1", display_name="小明"),
        payload=LivePayload(gift_name="小心心", gift_count=2, paid=True, price_cny=0.2),
    )
    fired1 = engine.evaluate(ev)
    fired2 = engine.evaluate(ev)
    assert len(fired1) == 1 and fired1[0]["text"] == "小明 x2"
    assert fired2 == []


def test_v10_guard_tier_and_gift_specificity(tmp_path: Path):
    store = LocalStore(tmp_path)
    engine = GiftRulesEngine(store)
    # Default rules have 10 enabled presets
    assert len(engine.get_rules()) == 10

    # Guard level 1 (总督) triggers only royal_governor
    ev_gov = LiveEvent(
        type="guard",
        room_id="1",
        user=LiveUser(platform_user_id="10", display_name="大总督"),
        payload=LivePayload(guard_level=1, paid=True, price_cny=19998.0),
    )
    fired_gov = engine.evaluate(ev_gov)
    assert len(fired_gov) == 1 and fired_gov[0]["effect"] == "royal_governor"

    # Specific gift (小电视飞船) triggers space_ark only and skips 'any' combo_toast
    ev_ark = LiveEvent(
        type="gift",
        room_id="1",
        user=LiveUser(platform_user_id="11", display_name="舰长甲"),
        payload=LivePayload(gift_name="小电视飞船", gift_count=1, paid=True, price_cny=1245.0),
    )
    fired_ark = engine.evaluate(ev_ark)
    assert len(fired_ark) == 1 and fired_ark[0]["effect"] == "space_ark"

    # Unlisted gift (小心心) falls back to combo_toast and accumulates count
    ev_heart = LiveEvent(
        type="gift",
        room_id="1",
        user=LiveUser(platform_user_id="12", display_name="路人乙"),
        payload=LivePayload(gift_name="小心心", gift_count=5, paid=True, price_cny=0.5),
    )
    fired_h = engine.evaluate(ev_heart)
    assert len(fired_h) == 1 and fired_h[0]["effect"] == "combo_toast" and fired_h[0]["count"] == 5


def test_quiz_module(tmp_path: Path):
    store = LocalStore(tmp_path)
    quiz = QuizModule(store)
    quiz.save_bank([{"question": "头上的蓝色发饰是什么？", "answers": ["蝴蝶", "蓝蝶"], "hint": "两个字"}])
    quiz.start(0, max_winners=2, fuzzy_match=True)
    # Wrong guess appears in recent_guesses for OBS interaction
    assert quiz.handle_event(_dm("1", "甲", "小猫咪")) is True
    assert quiz.get_state()["recent_guesses"][-1]["text"] == "小猫咪"
    # First winner (fuzzy contains match) -> 3 pts, round continues for 2nd place
    assert quiz.handle_event(_dm("2", "乙", "是蓝蝶呀")) is True
    assert quiz.get_state()["state"] == "active"
    # Second winner -> 2 pts, round reveals automatically
    assert quiz.handle_event(_dm("3", "丙", "蝴蝶")) is True
    st = quiz.get_state()
    assert st["state"] == "revealed" and st["winner_name"] == "乙"
    assert st["scoreboard"][0] == {"name": "乙", "score": 3}
    assert st["scoreboard"][1] == {"name": "丙", "score": 2}


def test_secrets_not_leaked_in_flags(tmp_path: Path):
    store = LocalStore(tmp_path)
    store.update_secrets({
        "sessdata": "super-secret-cookie",
        "official_access_key": "ak-secret",
        "official_access_secret": "sk-secret",
        "official_app_id": "123",
        "official_auth_code": "auth-secret",
    })
    flags = store.get_secret_flags()
    text = str(flags)
    assert "super-secret-cookie" not in text
    assert "ak-secret" not in text
    assert "sk-secret" not in text
    assert "auth-secret" not in text
    assert flags["has_bilibili_login"] is True
    assert flags["has_official_credentials"] is True


def test_games_manager_zip_safety(tmp_path: Path):
    gm = GamesManager(tmp_path / "games")

    bad_buf = io.BytesIO()
    with zipfile.ZipFile(bad_buf, "w") as zf:
        zf.writestr("../evil.txt", "boom")
        zf.writestr("manifest.json", '{"id":"evil","name":"Evil","entry":"index.html"}')
        zf.writestr("index.html", "<h1>bad</h1>")
    with pytest.raises(ValueError):
        gm.install_zip_bytes(bad_buf.getvalue())

    ok_buf = io.BytesIO()
    with zipfile.ZipFile(ok_buf, "w") as zf:
        zf.writestr("demo-pkg/manifest.json", '{"id":"demo-game","name":"Demo","entry":"index.html"}')
        zf.writestr("demo-pkg/index.html", "<h1>ok</h1>")
    installed = gm.install_zip_bytes(ok_buf.getvalue())
    assert installed["id"] == "demo-game"
    assert gm.resolve_asset("demo-game", "../../secret") is None
    assert gm.uninstall("demo-game") is True


def test_v201_audit_fixes(tmp_path: Path):
    from server.adapters.jlivertool import map_jlivertool_event
    from server.modules.poll import PollModule
    from server.modules.songs import SongRequestModule

    store = LocalStore(tmp_path)
    store.update_settings({"exclude_users": ["GlobalBanned"]})

    # 1. Poll full-width & "投票1" matching + ends_at
    poll = PollModule()
    st = poll.start("测试", ["A", "B"], duration_sec=30)
    assert st["ends_at"] is not None
    assert poll.handle_event(_dm("1", "U1", "投票1")) is True
    assert poll.handle_event(_dm("2", "U2", "２")) is True
    assert poll.options[0]["count"] == 1 and poll.options[1]["count"] == 1

    # 2. Raffle reroll avoids previous winner + respects global exclude_users
    raffle = RaffleModule(store)
    raffle.start({"keyword": "抽奖", "winner_count": 1, "duration_sec": 0, "no_repeat_winners": True})
    assert raffle.handle_event(_dm("99", "GlobalBanned", "抽奖")) is False
    assert raffle.handle_event(_dm("10", "Alice", "抽奖")) is True
    assert raffle.handle_event(_dm("11", "Bob", "抽奖")) is True
    w1 = raffle.draw()["winners"][0]["display_name"]
    w2 = raffle.draw(reroll_reason="test")["winners"][0]["display_name"]
    assert w1 != w2

    # 3. SongRequest full-width space, book-title brackets, and targeted cancel
    songs = SongRequestModule(store)
    songs.update_config({"enabled": True})
    assert songs.handle_event(_dm("20", "Singer", "点歌\u3000《晴天》")) is True
    assert songs.queue[0]["title"] == "晴天"
    assert songs.handle_event(_dm("20", "Singer", "取消点歌 晴天")) is True
    assert len(songs.queue) == 0

    # 4. JLiverTool price_milli_yuan population
    gev = map_jlivertool_event({"type": "NewGift", "data": {"uid": 1, "uname": "G", "gift_name": "小心心", "num": 2, "coin_type": "gold", "price_cny": 0.2, "timestamp": 1700000000}}, "100")
    assert gev is not None and gev.payload.price_milli_yuan == 200

    # 5. blivedm linear retry policy signature & BlivedmWebAdapter instantiation
    from server.adapters.blivedm_web import BlivedmWebAdapter
    from server.vendor.blivedm_pinned.blivedm import utils as blivedm_utils

    policy = blivedm_utils.make_linear_retry_policy(2, 2, 10)
    assert [policy(i, i) for i in range(1, 7)] == [2, 4, 6, 8, 10, 10]
    ad = BlivedmWebAdapter(lambda e: None, lambda s: None, store)
    assert ad.status.source == "blivedm_web"

    # 6. MarshmallowModule & Impression emote-bracket stripping & OBS WS v5 auth hash
    from server.integrations.obs_ws import compute_obs_auth
    from server.modules.marshmallow import MarshmallowModule

    mm = MarshmallowModule(store)
    assert mm.handle_event(_dm("50", "Cotton", "棉花糖 明天几点开播？")) is True
    assert len(mm.items) == 1
    assert mm.handle_event(_dm("51", "Spam", "提问 违禁词测试"), blocked_words=["违禁词"]) is False

    imp = ImpressionAnalyticsModule()
    imp.handle_event(_dm("52", "Viewer", "[区宝宝日常_大头] 声音超甜"))
    words = [w["text"] for w in imp.get_state()["words"]]
    assert "区宝宝日常_大头" not in words and "声音超甜" in words

    auth_hash = compute_obs_auth("secret", "salt", "challenge")
    assert isinstance(auth_hash, str) and len(auth_hash) > 20
