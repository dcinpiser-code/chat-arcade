# 第三方开源组件与素材声明（THIRD_PARTY_NOTICES）

本仓库原创源代码、文档与自研素材采用 [MIT + NO CLAUDE License (`MITNC-1.0`)](./LICENSE)。以下第三方组件与参考项目保留其原有版权与许可声明（MIT、Apache-2.0、ISC 等）：

## 1. 直接内置的开源依赖

### `xfgryujk/blivedm`（MIT License）
- 路径：`server/vendor/blivedm_pinned/`
- 固定提交：`3bf17fe862b8c2fc6bc04c81c3f0c5db95de93d6`
- 许可证：MIT（原文见 `server/vendor/blivedm_pinned/LICENSE`）
- 来源说明：见 `server/vendor/blivedm_pinned/PROVENANCE.json`
- 用途：B 站直播间 WebSocket 弹幕接入（Web 端及开放平台官方协议客户端）。

### 运行时依赖（见 `requirements.txt`）
- `aiohttp` — Apache-2.0
- `Brotli` — MIT
- `pure-protobuf` — MIT
- `yarl` — Apache-2.0
- `qrcode` — BSD-3-Clause
- `Pillow`（可选，仅用于生成二维码图片/资源校验）— HPND

### 前端依赖（见 `web/package.json`）
- `vue` — MIT
- `vue-router` — MIT
- `lucide-vue-next` — ISC
- `vite` / `typescript` / `vue-tsc` — MIT / Apache-2.0

## 2. 协议与产品设计参考（未整树复制源码）

- `powerlive-io/JLiverTool`（MIT）：参考其插件 WebSocket 事件协议（`ws://127.0.0.1:8081`）实现兼容适配器 `JLiverToolAdapter`。
- `Akokk0/bilibili-notify`（MIT）：参考其匿名连接、事件归一化与多渠道架构思路。
- `ChaceQC/bilibili_live_stream_code`（Apache-2.0）：参考房间状态管理思路（首发不主动代管推流/开播）。
- `ArsiIksait/Bilibili_LiveGame`（MIT）：参考弹幕小游戏交互思路。
- `copyliu/bililive_dm`（WTFPL）：历史协议参考。
- **未复制代码的仓库**：`BanqiJane/Bilibili_Danmuji`（GPL-3.0）、`Mr-Salticidae/livelink`（无 LICENSE）、`zxc7563598/bilibili-live-assistant`（README 禁商）、`zxc7563598/php-bilibili-danmu`（README 声明冲突）。

## 3. 自定义主题包（`themes/<pack_id>/`）

- 本开源仓库仅包含通用默认主题（`themes/default/`、`themes/aurora/` 与示例模板 `themes/_example_pack/`），不含任何第三方角色或主播个人素材。
- 主播或创作者自行安装的第三方主题包（`.zip`）由对应作者独立授权，二次分发前请确认素材授权范围。
