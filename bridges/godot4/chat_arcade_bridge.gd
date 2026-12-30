# Chat Arcade (弹幕游乐场) — Godot 4.x WebSocket Bridge Autoload
# License: MIT
# Usage: Add this script in Project -> Project Settings -> Globals (Autoload) as `ChatArcadeBridge`.
# Connects automatically to `ws://127.0.0.1:17888/ws/game` with exponential backoff.

extends Node

signal connected_to_arcade(version: String)
signal disconnected_from_arcade()
signal danmaku_received(user_name: String, text: String, uid: String, guard_level: int, medal_level: int)
signal gift_received(user_name: String, gift_name: String, count: int, paid: bool, price_cny: float)
signal super_chat_received(user_name: String, message: String, price_cny: float)
signal guard_received(user_name: String, guard_level: int, count: int)
signal raw_live_event(event_dict: Dictionary)

@export var ws_url: String = "ws://127.0.0.1:17888/ws/game"
@export var auto_connect: bool = true

var _ws := WebSocketPeer.new()
var _was_open: bool = false
var _retry_timer: float = 0.0
var _backoff: float = 1.0


func _ready() -> void:
	if auto_connect:
		connect_bridge()


func connect_bridge() -> void:
	_ws = WebSocketPeer.new()
	_ws.connect_to_url(ws_url)


func send_overlay_event(game_id: String, payload: Dictionary) -> void:
	if _ws.get_ready_state() == WebSocketPeer.STATE_OPEN:
		var msg := JSON.stringify({"type": "game_event", "game_id": game_id, "data": payload})
		_ws.send_text(msg)


func _process(delta: float) -> void:
	if not auto_connect:
		return

	_ws.poll()
	var state := _ws.get_ready_state()

	if state == WebSocketPeer.STATE_OPEN:
		if not _was_open:
			_was_open = true
			_backoff = 1.0
		while _ws.get_available_packet_count() > 0:
			var text := _ws.get_packet().get_string_from_utf8()
			_handle_json(text)
	elif state == WebSocketPeer.STATE_CLOSED:
		if _was_open:
			_was_open = false
			disconnected_from_arcade.emit()
		_retry_timer += delta
		if _retry_timer >= _backoff:
			_retry_timer = 0.0
			_backoff = minf(_backoff * 1.6, 5.0)
			connect_bridge()


func _handle_json(raw: String) -> void:
	var parsed = JSON.parse_string(raw)
	if not (parsed is Dictionary):
		return
	var msg_type: String = str(parsed.get("type", ""))
	if msg_type == "welcome":
		connected_to_arcade.emit(str(parsed.get("version", "")))
		return
	if msg_type != "event":
		return

	var ev: Dictionary = parsed.get("data", {})
	raw_live_event.emit(ev)

	var ev_type: String = str(ev.get("type", ""))
	var user: Dictionary = ev.get("user", {})
	var payload: Dictionary = ev.get("payload", {})
	var uname: String = str(user.get("display_name", "观众"))
	var uid: String = str(user.get("platform_user_id", "") if user.get("platform_user_id") != null else "")
	var glevel: int = int(user.get("guard_level") if user.get("guard_level") != null else 0)
	var mlevel: int = int(user.get("medal_level") if user.get("medal_level") != null else 0)

	match ev_type:
		"danmaku":
			danmaku_received.emit(uname, str(payload.get("text", "")), uid, glevel, mlevel)
		"gift":
			gift_received.emit(
				uname,
				str(payload.get("gift_name", "礼物")),
				int(payload.get("gift_count") if payload.get("gift_count") != null else 1),
				bool(payload.get("paid", false)),
				float(payload.get("price_cny") if payload.get("price_cny") != null else 0.0),
			)
		"super_chat":
			super_chat_received.emit(
				uname,
				str(payload.get("super_chat_text", "")),
				float(payload.get("price_cny") if payload.get("price_cny") != null else 0.0),
			)
		"guard":
			guard_received.emit(
				uname,
				int(payload.get("guard_level") if payload.get("guard_level") != null else 3),
				int(payload.get("gift_count") if payload.get("gift_count") != null else 1),
			)
