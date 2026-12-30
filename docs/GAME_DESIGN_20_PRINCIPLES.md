# Chat Arcade 游戏设计规范（20 条游戏设计原则 × 原创美术风格）

本项目 `v14.0.0` 将 13 款内置弹幕小游戏与通用运行时 `games/_shared/juice.js`、`games/_shared/arcade.css` 全面重构，系统性融入 **20 条电子游戏设计原则** 与 **4 套原创视觉风格**：

## 1. 20 条原则在 13 款弹幕小游戏中的落地矩阵

| 原则 | 核心机制 | 代表落地游戏 |
| --- | --- | --- |
| #1 Risk & Reward | 稳健路线 vs 高风险高回报路线同屏可见 | `teatrick`（金杯 ×3）、`claw`（5号金冠轨 3×）、`race`（`冲1~3` 冒险冲刺） |
| #2 Press Your Luck | 可随时 `收` / `存` 落袋的连胜奖池，失手清零 | `teatrick`、`fishing`（`深潜`）、`monopoly`（`存`） |
| #3 The Combo Meter | 限时衰减连击槽 + 防止单人刷屏的 Variety Guard | `bossraid`、`merge`、`plinko`、`pet`、`bonk` |
| #4 Perfect Timing | 可视化黄金判定环，命中 3× 爆发，普通时机仍可用 | `claw`（`锁`）、`fishing`（`拉`）、`merge`（黄金通道）、`pet`（节奏完美） |
| #5 Pick One of Three | 局间暂停 6 秒，观众发 `选1/2/3` 共选 3 选 1 祝福 | `bossraid`、`monopoly` |
| #6 Synergy | 元素标签相乘协同（`油 + 火` = 4× 爆燃、`风 + 火` 分裂双球） | `bossraid`、`plinko`、`bonk`、`floral` |
| #7 Hard Counters | 显性克制护盾与应对指令 | `bossraid`（火盾怕冰/重甲怕雷） |
| #8 One Resource, Two Uses | 单一团队能量槽同时供给 `盾`(40%) 与 `大招`(80%) | `bossraid` |
| #9 Telegraphed Danger | 蓄力预警 → 快速打击 → 过热破防窗口三段式 | `bossraid` |
| #10 The Power Spike | 10 秒无敌/磁力/反击爆发时刻 + 倒计时提示 | `bossraid`、`claw`、`bonk`、`avatars` |
| #11 The Comeback | 按落后名次动态发放追赶道具，缩小差距后自然衰减 | `race`（火箭/护盾/香蕉） |
| #12 The Closing Space | 倒计时末段或高分段收紧安全区 | `teatrick`、`merge`、`quiz` |
| #13 So Close | 失败时单条展示本轮进度与最佳纪录标线 | `bossraid`、`teatrick`、`merge`、`quiz` |
| #14 Instant Retry | 无需切页或确认框，内存级 <1s 极速重开 | `teatrick`、`merge`、`race` |
| #15 The Surprise Reward | 永不空手 + 稀有 5× 大奖 + 15 次保底机制 | `claw`、`fishing`、`plinko`、`floral` |
| #16 Race Your Ghost | 本地持久化幽灵最佳纪录标尺实时对比 | `race`、`merge`、`fishing` |
| #17 The Hidden Shortcut | 隐藏线索彩蛋指令（`闻香` / `摇机` / `捷径` / `抄近道` / `流星` / `招蝶`） | `teatrick`、`claw`、`race`、`monopoly`、`avatars`、`floral` |
| #18 Tension & Release | 紧张波次与舒缓选牌/休整期交替 | `bossraid`、`fishing`、`pet`、`floral` |
| #19 Tools That Open the World | 局内累计解锁永久装备/法器/深水区 | `fishing`、`pet`、`monopoly` |
| #20 Systems That Collide | 物理碰撞与系统规则自然涌现连锁反应 | `plinko`、`merge`、`avatars`、`bonk` |

## 2. 4 套原创视觉风格（`games/_shared/arcade.css`）
- **赤墨重彩（`.style-crimson-ink`）**：`bossraid`（`#181016` 墨底 + `#D9342B` 赤红 + `#E8A940` 暖金 + `#31B889` 翠玉）。
- **暖灯木案（`.style-warm-lantern`）**：`teatrick`、`fishing`（`#261E19` 深木 + `#E8AE4C` 灯火金）。
- **青雾水彩（`.style-mist-watercolor`）**：`pet`（`#F2ECE1` 棉纸白 + `#6AA8D8` 雾青 + `#D98C96` 樱粉）。
- **柔彩棱镜（`.style-pastel-prism`）**：`plinko`（`#48A8B0` 瓷青 + `#7E78C7` 暮紫 + `#DF6574` 珊瑚粉）。
