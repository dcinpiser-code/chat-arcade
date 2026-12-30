# 自定义主题人设包（Theme Pack）制作指南

1. 复制 `_example_pack` 目录，重命名为你的主题英文 ID（如 `my_vup`，仅限字母/数字/`_`/`-`）。
2. 修改 `theme.json` 中的 `id`、`name`、`labels`、`checkin_titles`、`game_overrides` 等字段。
3. 如需专属表情贴纸，在目录内新建 `stickers/` 文件夹并放入透明背景 PNG/GIF/WebP 图片（推荐 2~10 张）。
4. 将整个文件夹压缩为 `.zip`（确保 `theme.json` 在压缩包根目录或第一层子目录），在控制台「设置 → 主题包 → 导入主题包 (.zip)」一键安装即可！
