<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  BookOpen,
  CheckCircle2,
  CheckSquare,
  Copy,
  Gamepad2,
  Layers,
  MonitorPlay,
  Radio,
  Search,
  Settings,
  Sparkles,
  Square,
} from 'lucide-vue-next'
import { api, copyText, showToast, state } from '../api'

const route = useRoute()
const router = useRouter()
const origin = location.origin

type TabId = 'start' | 'obs' | 'features' | 'games' | 'settings' | 'checklist'
const VALID_TABS = new Set<TabId>(['start', 'obs', 'features', 'games', 'settings', 'checklist'])
const activeTab = ref<TabId>(
  VALID_TABS.has(route.query.tab as TabId) ? (route.query.tab as TabId) : 'start',
)
const gameQuery = ref('')
const gameCat = ref<'all' | 'physics' | 'strategy' | 'idle' | 'celebration'>('all')
const checks = ref<boolean[]>([false, false, false, false, false])

watch(
  () => route.query.tab,
  (t) => {
    if (VALID_TABS.has(t as TabId)) activeTab.value = t as TabId
  },
)

function setTab(id: TabId) {
  activeTab.value = id
  router.replace({ path: '/guide', query: { tab: id } })
}

const tabs = [
  { id: 'start' as TabId, label: '1. 开播准备与事件源', icon: Radio },
  { id: 'obs' as TabId, label: '2. OBS 与 /dock 停靠栏', icon: MonitorPlay },
  { id: 'features' as TabId, label: '3. 8 大直播互动功能', icon: Sparkles },
  { id: 'games' as TabId, label: '4. 13 款小游戏全图鉴', icon: Gamepad2 },
  { id: 'settings' as TabId, label: '5. 安全护航与快捷键', icon: Settings },
  { id: 'checklist' as TabId, label: '6. 开播前自检清单', icon: CheckSquare },
]

const PHYSICS_IDS = new Set(['claw', 'merge', 'plinko', 'bonk'])
const STRATEGY_IDS = new Set(['teatrick', 'bossraid', 'race', 'monopoly', 'quiz'])
const IDLE_IDS = new Set(['avatars', 'pet', 'fishing'])
const CELEB_IDS = new Set(['floral'])

const filteredGames = computed(() => {
  const q = gameQuery.value.trim().toLowerCase()
  return (state.games || []).filter((g: any) => {
    if (gameCat.value === 'physics' && !PHYSICS_IDS.has(g.id)) return false
    if (gameCat.value === 'strategy' && !STRATEGY_IDS.has(g.id)) return false
    if (gameCat.value === 'idle' && !IDLE_IDS.has(g.id)) return false
    if (gameCat.value === 'celebration' && !CELEB_IDS.has(g.id)) return false
    if (!q) return true
    return (
      g.name.toLowerCase().includes(q) ||
      g.description.toLowerCase().includes(q) ||
      (g.commands || []).some((c: string) => c.toLowerCase().includes(q))
    )
  })
})

const featureGuides = [
  {
    title: '🎤 歌回点歌姬',
    to: '/songs',
    when: '歌回 / 杂谈点唱',
    cmd: '点歌 歌名 / 取消点歌',
    how: '支持舰长自动优先排前、单人上限与黑名单过滤；主播可一键切歌、置顶或管理拿手曲库。',
  },
  {
    title: '✉️ 观众棉花糖箱',
    to: '/marshmallow',
    when: '杂谈 / 读信 / Q&A',
    cmd: '提问 内容 / 棉花糖 内容 / 点单 内容',
    how: '弹幕自动收录进提问箱，支持批量导入外站棉花糖，主播点击「上屏」即可在 OBS 弹出朗读卡片。',
  },
  {
    title: '🎁 公平弹幕抽奖',
    to: '/raffle',
    when: '福利回 / 粉丝互动',
    cmd: '抽奖（或自定义关键词）',
    how: '使用加密随机数（SystemRandom）与 UID 去重，支持重抽避开已中奖者、导出 CSV 记录。',
  },
  {
    title: '📊 实时弹幕投票',
    to: '/poll',
    when: '二选一 / 决定今晚玩什么',
    cmd: '1 / 2 / 3（或选项关键词）',
    how: '支持是否允许改票与倒计时，OBS 画面实时展示各选项动态进度条。',
  },
  {
    title: '🎲 随机抽签 & 分组',
    to: '/draw',
    when: '惩罚转盘 / 水友赛分组',
    cmd: '纯主播控制台操作',
    how: '内置「深夜电台小互动」「今晚玩什么」预设签筒，也支持自定义名单随机分组。',
  },
  {
    title: '📋 弹幕排队上车',
    to: '/queue',
    when: '水友赛 / 联机排号',
    cmd: '排队 / 排队 备注',
    how: '观众发弹幕自助领号，主播可一键叫号下一位、置顶或移除。',
  },
  {
    title: '✨ 礼物 / SC / 上舰特效',
    to: '/gifts',
    when: '全时段礼物答谢',
    cmd: '送礼 / 发 SC / 开通大航海',
    how: '可按礼物名称、金额门槛定制弹条文案、贴纸、本地图片/WebM 动画与独立提示音。',
  },
  {
    title: '🎄 庆典剧场 & 永生花画框',
    to: '/celebration',
    when: '圣诞 / 生日 / 纪念日',
    cmd: '挂愿望 内容 / 滚雪球 / 生日快乐 / 插花 蓝花',
    how: '7 大独立舞台（许愿树、盲盒、堆雪人、生日蛋糕、祝福墙、纪念奖状、永生花画框），支持导出高清 PNG 与 HTML 纪念页。',
  },
]

const checklistItems = [
  '已连接 B 站直播间（或已开启内置模拟器测试）',
  'OBS 已添加 /overlay（1920×1080）或已通过 OBS WebSocket 一键导入',
  '已发送一条模拟弹幕，确认 OBS 画面与游戏正常响应',
  '已确认音量滑块与 ASMR 助眠静音状态符合当前直播需求',
  '已记住紧急清屏快捷键 Ctrl+Shift+X 与高能打点 Ctrl+Shift+M',
]

const allChecked = computed(() => checks.value.every(Boolean))

async function pushGame(gid: string, name: string) {
  try {
    await api('/api/settings', {
      method: 'PUT',
      body: JSON.stringify({ active_view: `game:${gid}`, active_game_id: gid }),
    })
    showToast(`OBS 已切换至：${name}`)
  } catch (e: any) {
    showToast(e.message)
  }
}
</script>

<template>
  <div class="guide-layout">
    <!-- Left sticky chapter nav -->
    <aside class="card guide-nav">
      <div class="card-title" style="margin-bottom:8px;">
        <BookOpen :size="17" /> 完整图文教程
      </div>
      <div class="muted" style="font-size:12px; margin-bottom:10px;">
        新手 3 分钟向导之外的完整功能手册，随时可查。
      </div>
      <div class="col" style="gap:6px;">
        <button
          v-for="t in tabs"
          :key="t.id"
          class="gnav-btn"
          :class="{ active: activeTab === t.id }"
          @click="setTab(t.id)"
        >
          <component :is="t.icon" :size="15" />
          <span>{{ t.label }}</span>
        </button>
      </div>
    </aside>

    <!-- Right content -->
    <div class="col" style="flex:1; min-width:0; gap:14px;">
      <!-- Tab 1: Start & Adapters -->
      <section v-if="activeTab === 'start'" class="card">
        <div class="card-title"><Radio :size="18" /> 1. 开播准备与 4 种事件源详解</div>
        <div class="grid-2" style="gap:10px;">
          <div class="sub-box">
            <strong>① 直连 B 站直播间（最推荐）</strong>
            <p class="muted">免装任何第三方软件，输入房间号或直播间链接即可接收弹幕、礼物、SC 与上舰。匿名模式下 B 站风控会将部分昵称脱敏为 <code>X***</code>，可选在控制台扫码登录解锁完整昵称与 UID 去重。</p>
          </div>
          <div class="sub-box">
            <strong>② JLiverTool 桥接</strong>
            <p class="muted">如果你已经在用 JLiverTool，只需保持其插件 WebSocket（<code>ws://127.0.0.1:8081</code>）开启，Chat Arcade 即可直接复用事件流，无需重复登录。</p>
          </div>
          <div class="sub-box">
            <strong>③ 官方开放平台</strong>
            <p class="muted">适合已申请 B 站开放平台开发者资质的主播，在「外观与设置」填入 AccessKey / Secret / AppID 与主播身份码即可稳定直连。</p>
          </div>
          <div class="sub-box">
            <strong>④ 内置模拟器（不开播预演）</strong>
            <p class="muted">随时点击右上角「试玩」或进入对应游戏测试，可一键发送 13 款小游戏与礼物/SC/上舰模拟事件，开播前先调好画面再上播。</p>
          </div>
        </div>
        <div class="row" style="margin-top:12px;">
          <button class="btn btn-primary btn-sm" @click="router.push('/')">前往开播总控台 →</button>
        </div>
      </section>

      <!-- Tab 2: OBS & Dock -->
      <section v-else-if="activeTab === 'obs'" class="card">
        <div class="card-title"><MonitorPlay :size="18" /> 2. OBS Studio / 直播姬 & /dock 停靠栏全攻略</div>
        <div class="sub-box" style="margin-bottom:10px;">
          <strong>方式 A：像原生插件一样把遥控面板嵌进 OBS（强烈推荐）</strong>
          <p class="muted">
            在 OBS 顶部菜单打开 <b>停靠窗口 → 自定义浏览器停靠窗口</b>，填入地址 <code>{{ origin }}/dock</code>，拖入 OBS 侧边即可单手切换 13 款游戏、发起抽奖、紧急清屏与查看实时弹幕。
          </p>
          <button class="btn btn-sm btn-primary" @click="copyText(`${origin}/dock`, '已复制 /dock 地址')">
            <Copy :size="13" /> 复制 /dock 地址
          </button>
        </div>
        <div class="sub-box" style="margin-bottom:10px;">
          <strong>方式 B：OBS WebSocket v5 一键导入 11 个透明源</strong>
          <p class="muted">
            在 OBS 开启 <b>工具 → WebSocket 服务器设置</b>（默认端口 <code>4455</code>），进入 Chat Arcade「OBS/VTS 联动」页即可一键向当前场景导入总画面（<code>1920×1080</code>，自动接管音频）、弹幕浮层、歌单、棉花糖等 11 个透明源。
          </p>
          <div class="row" style="gap:8px; margin-top:6px;">
            <button class="btn btn-sm" @click="copyText(`${origin}/overlay`, '已复制 /overlay 总画面地址')">
              <Copy :size="13" /> 复制 /overlay 地址
            </button>
            <button class="btn btn-sm btn-primary" @click="router.push('/integrations')">前往 OBS/VTS 联动 →</button>
          </div>
        </div>
        <div class="sub-box">
          <strong>多软件和平共处说明</strong>
          <p class="muted">Chat Arcade 仅监听本机 <code>127.0.0.1:17888</code>，不占用推流端口与声卡通道，可与 OBS、B站直播姬、VTube Studio、BLiveChat、VoiceMeeter 同时稳定运行。</p>
        </div>
      </section>

      <!-- Tab 3: 8 Core Features -->
      <section v-else-if="activeTab === 'features'" class="card">
        <div class="card-title"><Sparkles :size="18" /> 3. 8 大直播互动功能实操指南</div>
        <div class="grid-2" style="gap:10px;">
          <div v-for="f in featureGuides" :key="f.title" class="sub-box col" style="gap:6px;">
            <div class="row" style="justify-content:space-between;">
              <strong>{{ f.title }}</strong>
              <span class="badge badge-info">{{ f.when }}</span>
            </div>
            <div style="font-size:12px;">观众指令：<code>{{ f.cmd }}</code></div>
            <div class="muted" style="font-size:12.5px; line-height:1.5;">{{ f.how }}</div>
            <button class="btn btn-sm" style="align-self:flex-start; margin-top:auto;" @click="router.push(f.to)">
              立即前往 →
            </button>
          </div>
        </div>
      </section>

      <!-- Tab 4: 13 Games -->
      <section v-else-if="activeTab === 'games'" class="card">
        <div class="row" style="justify-content:space-between; margin-bottom:10px; flex-wrap:wrap; gap:8px;">
          <div class="card-title" style="margin:0;"><Gamepad2 :size="18" /> 4. 13 款弹幕小游戏全图鉴</div>
          <div class="row" style="gap:6px;">
            <div class="row" style="background:var(--input-bg); border:1px solid var(--border); border-radius:8px; padding:4px 8px;">
              <Search :size="13" style="opacity:0.6;" />
              <input v-model="gameQuery" placeholder="搜索游戏或指令…" style="background:transparent;border:0;outline:none;color:var(--text);font-size:12px;width:130px;" />
            </div>
          </div>
        </div>
        <div class="row" style="gap:6px; margin-bottom:12px;">
          <button
            v-for="c in [['all','全部'],['physics','物理乐子'],['strategy','对战博弈'],['idle','挂机陪伴'],['celebration','共创手作']]"
            :key="c[0]"
            class="btn btn-sm"
            :class="{ 'btn-primary': gameCat === c[0] }"
            @click="gameCat = c[0] as any"
          >
            {{ c[1] }}
          </button>
        </div>
        <div class="grid-2" style="gap:10px;">
          <div v-for="g in filteredGames" :key="g.id" class="sub-box col" style="gap:6px;">
            <div class="row" style="justify-content:space-between;">
              <strong>{{ g.name }}</strong>
              <span class="badge">v{{ g.version }}</span>
            </div>
            <div class="muted" style="font-size:12.5px;">{{ g.description }}</div>
            <div class="row" style="gap:4px; flex-wrap:wrap;">
              <span v-for="cmd in (g.commands || [])" :key="cmd" class="badge badge-info">{{ cmd }}</span>
            </div>
            <div class="row" style="gap:6px; margin-top:auto;">
              <button class="btn btn-sm btn-primary" @click="pushGame(g.id, g.name)">投送 OBS</button>
              <button class="btn btn-sm" @click="router.push('/games')">去游乐场试玩</button>
            </div>
          </div>
        </div>
      </section>

      <!-- Tab 5: Settings & Safety -->
      <section v-else-if="activeTab === 'settings'" class="card">
        <div class="card-title"><Layers :size="18" /> 5. 外观主题、安全护航与快捷键大全</div>
        <div class="grid-2" style="gap:10px;">
          <div class="sub-box">
            <strong>🚨 紧急清屏（Ctrl + Shift + X）</strong>
            <p class="muted">遇到恶意刷屏时，0.1 秒清空 OBS 上所有观众文字、悬浮弹条与小游戏画面并暂停上屏，确认安全后点击「恢复」即可。</p>
          </div>
          <div class="sub-box">
            <strong>🌙 ASMR 助眠静音模式</strong>
            <p class="muted">一键静音所有游戏音效、礼物提示音与浏览器语音播报（TTS），适合深夜电台与助眠直播间。</p>
          </div>
          <div class="sub-box">
            <strong>📌 高能打点（Ctrl + Shift + M）</strong>
            <p class="muted">直播过程中随时打点记录高能时刻，下播后在「数据与复盘」一键导出 Markdown 战报与剪映/PR 可用的 <code>.srt</code> 时间轴。</p>
          </div>
          <div class="sub-box">
            <strong>🔍 全局搜索（Ctrl + K） & 隐私清理</strong>
            <p class="muted">任意页面按 <code>Ctrl + K</code> 快速跳转功能或切换小游戏；在「外观与设置」支持导入主题包 <code>.zip</code>、导出脱敏配置备份或一键清空观众历史记录。</p>
          </div>
        </div>
      </section>

      <!-- Tab 6: Pre-Stream Checklist -->
      <section v-else class="card">
        <div class="card-title"><CheckSquare :size="18" /> 6. 开播前 5 项交互式自检清单</div>
        <div class="col" style="gap:8px;">
          <button
            v-for="(item, idx) in checklistItems"
            :key="idx"
            class="check-row"
            :class="{ done: checks[idx] }"
            @click="checks[idx] = !checks[idx]"
          >
            <CheckCircle2 v-if="checks[idx]" :size="18" style="color:#34d399; flex-shrink:0;" />
            <Square v-else :size="18" style="opacity:0.55; flex-shrink:0;" />
            <span>{{ item }}</span>
          </button>
        </div>
        <div v-if="allChecked" class="notice" style="margin-top:14px; border-color:#34d399; color:#6ee7b7;">
          🎉 全部自检完成！祝你今晚开播顺利、节目效果拉满！
        </div>
      </section>
    </div>
  </div>
</template>

<style scoped>
.guide-layout { display: flex; gap: 16px; align-items: flex-start; }
.guide-nav { width: 240px; flex-shrink: 0; position: sticky; top: 16px; }
.gnav-btn {
  display: flex; align-items: center; gap: 8px; width: 100%; text-align: left;
  padding: 9px 12px; border-radius: 10px; border: 1px solid transparent;
  background: transparent; color: var(--text); font-size: 13px; font-weight: 700; cursor: pointer;
}
.gnav-btn:hover { background: rgba(92, 200, 255, 0.08); }
.gnav-btn.active { background: rgba(92, 200, 255, 0.16); border-color: var(--brand-blue); color: var(--brand-sky); }
.sub-box {
  padding: 12px 14px; border-radius: 12px;
  background: rgba(255, 255, 255, 0.03); border: 1px solid var(--border);
}
.sub-box p { margin: 6px 0 0; font-size: 12.5px; line-height: 1.55; }
.check-row {
  display: flex; align-items: center; gap: 10px; width: 100%; text-align: left;
  padding: 11px 14px; border-radius: 12px; border: 1px solid var(--border);
  background: rgba(255, 255, 255, 0.03); color: var(--text); font-size: 13.5px; font-weight: 700; cursor: pointer;
}
.check-row.done { border-color: rgba(52, 211, 153, 0.5); background: rgba(16, 185, 129, 0.1); }
@media (max-width: 860px) {
  .guide-layout { flex-direction: column; }
  .guide-nav { width: 100%; position: static; }
}
</style>
