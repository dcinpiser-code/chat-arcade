# Chat Arcade（弹幕游乐场）v8.0.0 架构说明

## 1. 系统分层

- **事件源适配器（`server/adapters/`）**：
  - `BlivedmWebAdapter`：免装直连 B 站直播间，支持真实 WSS 握手确认、匿名/扫码 Cookie 与 `COMBO_SEND` 去重。
  - `JLiverToolAdapter`：复用本机 `ws://127.0.0.1:8081` 插件事件流。
  - `BilibiliOfficialAdapter`：对接 B 站官方开放平台 `OpenLiveClient`。
  - `SimulatorAdapter`：内置 13+ 场景压测器，无需开播即可完整预演。
- **核心引擎（`server/core/` & `server/modules/`）**：
  - 统一事件路由、抽奖（`secrets.SystemRandom` 加密随机）、随机抽签、投票、排队、歌回点歌姬、观众棉花糖箱、印象词云、陪伴签到、礼物特效规则、冬日/生日庆典与永生花画框（2 秒节流落盘）。
- **外部联动（`server/integrations/`）**：
  - `ObsWsController`（OBS WebSocket v5 一键建源与场景切换）与 `VtsController`（VTube Studio 热键联动）。
- **前端与透明叠加层（`web/src/`）**：
  - Vue 3 + TypeScript + Vite 控制台、OBS 侧边停靠栏（`/dock`）与 11 个透明浏览器源（`/overlay*`）。
- **可插拔小游戏（`games/`）**：
  - 13 款内置纯弹幕互动小游戏，统一接入 `games/_shared/art/` 水彩素材与 `games/_shared/sfx.js` 原声音效，支持 `.zip` 热安装与 Godot 4 桥接（`bridges/godot4/chat_arcade_bridge.gd`）。
- **主题包（`themes/`）**：
  - 开源核心仅含 `default`、`aurora` 与 `_example_pack`，支持通过 `.zip` 热插拔自定义主播主题包。
