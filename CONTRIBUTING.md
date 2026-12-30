# 贡献指南（Contributing）

欢迎为 **Chat Arcade（弹幕游乐场）** 贡献代码、小游戏插件或通用主题包！

## 本地开发环境

- **后端（Python 3.11+）**：
  ```bash
  pip install -r requirements-dev.txt
  python -m server.main --no-open
  ```
- **前端（Node.js 20+）**：
  ```bash
  cd web
  npm ci
  npm run dev
  ```
- **运行测试**：
  ```bash
  pytest -v
  ```

## 开发新小游戏或主题包

- **HTML5 小游戏插件**：复制 `games/_template/` 到 `games/<your-game-id>/`，参考 [docs/GAME_PLUGIN_SDK.md](./docs/GAME_PLUGIN_SDK.md)。
- **通用主题包**：复制 `themes/_example_pack/` 到 `themes/<your-pack-id>/` 并修改 `theme.json`。

## 开源合规要求

- 本仓库采用 **MIT License**。向主干提交代码或文档时，**禁止包含任何第三方未授权角色素材、个人身份标识或硬编码房间号**（`pytest` 中的 `test_oss_core_cleanliness_guard` 会自动拦截）。
