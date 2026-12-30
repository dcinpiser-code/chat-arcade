# 安全政策（Security Policy）

## 本地运行边界与隐私承诺

Chat Arcade 专为**本机直播伴侣**场景设计，核心安全边界如下：

1. **仅监听本机回环地址**：HTTP/WebSocket 服务严格绑定 `127.0.0.1`，不对外网暴露端口。
2. **跨站请求拦截（Origin CSRF Guard）**：所有写操作（`POST` / `PUT` / `DELETE` / `PATCH /api/*`）均校验 `Origin` 头，拒绝非 `127.0.0.1` / `localhost` / `::1` 来源的浏览器跨站请求。
3. **本机集成白名单**：OBS WebSocket（`obs_ws.py`）、VTube Studio（`vts_ws.py`）与 JLiverTool（`jlivertool.py`）均强制校验 `ws://127.0.0.1` 或 `ws://localhost`。
4. **凭证隔离**：B 站扫码 Cookie、开放平台密钥与 OBS/VTS 密码仅保存在本机 `data/secrets.json`，绝不回传前端、写入日志或包含在配置备份与 Release 包中。
5. **插件与主题包沙箱**：`.zip` 导入强制校验路径穿越（`..`）、符号链接、文件数量与解压体积上限。

## 漏洞反馈

如发现安全问题，请勿公开提交包含利用细节的 Issue，请通过 GitHub Security Advisories 私密反馈。
