# 游戏插件开发与 Godot 4 桥接说明（SDK）

Chat Arcade 采用轻量开放规范：**任意 HTML5 网页游戏**或**外部 Godot / Unity / 桌面游戏**均可通过本地 WebSocket 接入归一化直播间事件流。

## 直播间弹幕游戏设计三原则（强烈建议遵循）

1. **对抗 3–8 秒推流延迟**：观众看到画面再打字发弹幕至少滞后数秒。尽量采用**单条短指令闭环**（如 `抓3`、`钓鱼`、`掷骰`）+ **画面可见排队/多人同屏**，避免依赖毫秒级微操。
2. **让粉丝“被看见”**：在浮漂、机械爪、棋子或 MVP 栏上展示观众昵称，给主播创造口头点名、感谢与玩梗的钩子。
3. **日常聊天也能玩**：支持高频自然弹幕（如 `666`、`哈哈`、`贴贴`）顺带触发轻反馈，并严格使用 `textContent` 防 XSS。

## 方式一：HTML5 本地插件（`games/<id>/`）

1. 复制 `games/_template/` 为 `games/my-game/`，编辑 `manifest.json`（含 `id`、`name`、`version`、`entry`、`commands`）。
2. 在页面中连接 `ws://${location.host}/ws/game`，消费 `msg.type === 'event'`。
3. 压缩为 `.zip` 后可在控制台「互动游乐场 → 导入游戏 ZIP」一键安装。

## 方式二：Godot 4.x 外部游戏桥接

直接将仓库自带的 [`bridges/godot4/chat_arcade_bridge.gd`](../bridges/godot4/chat_arcade_bridge.gd) 设为 Godot Autoload（名称 `ChatArcadeBridge`），即可直接连接信号：

```gdscript
func _ready() -> void:
    ChatArcadeBridge.danmaku_received.connect(_on_danmaku)
    ChatArcadeBridge.gift_received.connect(_on_gift)

func _on_danmaku(user_name: String, text: String, _uid: String, _guard: int, _medal: int) -> void:
    if text == "跳跃":
        player.jump(user_name)
```
