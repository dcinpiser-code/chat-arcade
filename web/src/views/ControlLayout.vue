<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { state, wsConnected, api, copyText, showToast } from '../api'
import SimulatorDrawer from '../components/SimulatorDrawer.vue'
import OnboardingGuide from '../components/OnboardingGuide.vue'
import CommandPalette from '../components/CommandPalette.vue'
import StudioIcon from '../components/StudioIcon.vue'
import RollingNumber from '../components/RollingNumber.vue'
import PreFlightModal from '../components/PreFlightModal.vue'

const route = useRoute()
const simOpen = ref(false)
const guideOpen = ref(localStorage.getItem('chat_arcade_onboarded_v4') !== '1' && new URLSearchParams(location.search).get('guide') !== '0')
const paletteOpen = ref(false)
const preflightOpen = ref(false)
const pageHelpOpen = ref(false)
const dockMode = ref(new URLSearchParams(location.search).get('dock') === '1')
const desktopMode = ref(false)

const PAGE_HELP: Record<string, { title: string; role: string; cmds: string; tip: string; tab: string }> = {
  '/': { title: '开播总控台', role: '连接直播间事件源、一键切换 5 大开播场景并预览 OBS 画面。', cmds: '无（控制台主控）', tip: '首次使用建议先用「内置模拟器」或「试玩」验证画面，再直连正式直播间。', tab: 'start' },
  '/celebration': { title: '冬日与庆典剧场', role: '控制许愿树、盲盒、堆雪人、生日蛋糕、祝福墙、奖状与永生花画框。', cmds: '挂愿望 内容 / 滚雪球 / 生日快乐 / 插花 蓝花', tip: '在 OBS 添加 /overlay/celebration 或直接切到总画面即可同步展示。', tab: 'features' },
  '/games': { title: '互动游乐场', role: '浏览、筛选、投送并试玩 13 款内置弹幕小游戏，支持导入第三方 ZIP 插件。', cmds: '抓1~5 / 1~7 / 丢1~5 / 钓鱼 / 打 / 掷骰等', tip: '猜猜哪杯甜与弹幕助力赛跑可在下方卡片直接远程结算或切换话题。', tab: 'games' },
  '/widgets': { title: 'OBS 氛围挂件', role: '配置舰长/礼物目标进度条与开播倒计时/番茄钟/暂离 BRB。', cmds: '上舰/送礼自动累计目标', tip: '独立源地址为 /overlay/goal 与 /overlay/timer。', tab: 'obs' },
  '/songs': { title: '歌回点歌姬', role: '管理拿手曲库、点歌队列、舰长优先与自动播报。', cmds: '点歌 歌名 / 取消点歌', tip: '开启后观众发「点歌 歌名」自动排队，舰长自动排在前面。', tab: 'features' },
  '/marshmallow': { title: '观众棉花糖箱', role: '收集弹幕提问与外站导入的棉花糖，一键投送 OBS 朗读卡片。', cmds: '提问 内容 / 棉花糖 内容 / 点单 内容', tip: '点击任意提问的「上屏」即可在 OBS 弹出朗读卡片，读完点「已读」。', tab: 'features' },
  '/raffle': { title: '公平弹幕抽奖', role: '设置抽奖关键词、中奖人数与倒计时，使用加密随机数公平开奖。', cmds: '抽奖（或自定义关键词）', tip: '支持重抽避开已中奖者，并可导出 CSV 中奖记录。', tab: 'features' },
  '/poll': { title: '实时弹幕投票', role: '发起多选项投票并在 OBS 实时展示动态进度条。', cmds: '1 / 2 / 3（或选项关键词）', tip: '可设置是否允许观众改票。', tab: 'features' },
  '/draw': { title: '随机抽签与分组', role: '用于惩罚转盘、随机点将或水友赛分组。', cmds: '纯主播控制台操作', tip: '内置「深夜电台小互动」「今晚玩什么」预设签筒。', tab: 'features' },
  '/queue': { title: '弹幕排队', role: '水友赛/连麦排号，支持置顶与叫号下一位。', cmds: '排队 / 排队 备注', tip: '观众发「排队」自动领号。', tab: 'features' },
  '/gifts': { title: '礼物特效规则', role: '自定义收到指定礼物、SC 或上舰时的 OBS 弹条、贴纸与音效。', cmds: '送礼 / 发 SC / 上舰', tip: '可点击每条规则旁的「预览」直接测试 OBS 弹窗效果。', tab: 'features' },
  '/checkin': { title: '签到与播报', role: '每日陪伴签到、5 阶头衔与进房/关注答谢播报。', cmds: '签到', tip: '纯娱乐陪伴纪念，不涉及任何现金或概率加成。', tab: 'features' },
  '/impression': { title: '数据与复盘', role: '查看本场弹幕词云、互动陪伴榜，导出 Markdown 战报与剪映 .srt 打点。', cmds: '印象 词', tip: '直播中按 Ctrl+Shift+M 随时打点，下播一键导出 .srt。', tab: 'settings' },
  '/integrations': { title: 'OBS / VTS 联动', role: '获取 /dock 停靠栏地址、OBS WebSocket 一键装源与 VTS 热键绑定。', cmds: '无', tip: '强烈推荐把 /dock 嵌进 OBS 自定义浏览器停靠窗口。', tab: 'obs' },
  '/history': { title: '历史记录', role: '查看本场弹幕、礼物与历史抽奖开奖记录。', cmds: '无', tip: '可在「外观与设置」一键清空观众历史记录。', tab: 'settings' },
  '/settings': { title: '外观与设置', role: '切换主题包、OBS 质感、音效音量、屏蔽词与官方开放平台凭证。', cmds: '无', tip: '支持导入 .zip 主题包与导出脱敏配置备份。', tab: 'settings' },
  '/guide': { title: '完整图文教程', role: '系统化查阅开播准备、OBS 配置、8 大功能、13 款游戏与自检清单。', cmds: '无', tip: '可随时通过顶部「? 说明」或 Ctrl+K 回到这里。', tab: 'start' },
}
const currentHelp = computed(() => PAGE_HELP[route.path] || PAGE_HELP['/'])

const navGroups = [
  {
    label: '开播台',
    items: [
      { to: '/', label: '开播总控', icon: 'dashboard', badge: () => 0 },
      { to: '/celebration', label: '冬日与庆典', icon: 'celebration', badge: () => state.celebration?.wishes?.length || 0 },
      { to: '/games', label: '互动游乐场', icon: 'games', badge: () => state.games?.length || 0 },
      { to: '/widgets', label: 'OBS 挂件', icon: 'widgets', badge: () => 0 },
    ],
  },
  {
    label: '观众互动',
    items: [
      { to: '/songs', label: '歌回点歌', icon: 'songs', badge: () => state.songs?.queue?.length || 0 },
      { to: '/marshmallow', label: '棉花糖箱', icon: 'marshmallow', badge: () => state.marshmallow?.items?.length || 0 },
      { to: '/raffle', label: '弹幕抽奖', icon: 'raffle', badge: () => (state.raffle?.state === 'collecting' ? state.raffle?.participant_count || 0 : 0) },
      { to: '/poll', label: '弹幕投票', icon: 'poll', badge: () => (state.poll?.state === 'active' ? state.poll?.total_votes || 0 : 0) },
      { to: '/draw', label: '随机抽签', icon: 'draw', badge: () => 0 },
      { to: '/scratch', label: '弹幕刮刮乐', icon: 'celebration', badge: () => (state.scratch?.active ? 1 : 0) },
      { to: '/review', label: '滑卡评鉴', icon: 'stamp', badge: () => (state.review?.queue?.length || 0) + (state.review?.current ? 1 : 0) },
      { to: '/queue', label: '弹幕排队', icon: 'queue', badge: () => state.queue?.total || 0 },
    ],
  },
  {
    label: '氛围与复盘',
    items: [
      { to: '/gifts', label: '礼物特效', icon: 'gifts', badge: () => 0 },
      { to: '/checkin', label: '签到与播报', icon: 'checkin', badge: () => 0 },
      { to: '/impression', label: '数据与复盘', icon: 'impression', badge: () => 0 },
    ],
  },
  {
    label: '连接与系统',
    items: [
      { to: '/integrations', label: 'OBS/VTS 联动', icon: 'integrations', badge: () => 0 },
      { to: '/history', label: '历史记录', icon: 'history', badge: () => 0 },
      { to: '/settings', label: '外观与设置', icon: 'settings', badge: () => 0 },
      { to: '/guide', label: '完整教程', icon: 'guide', badge: () => 0 },
    ],
  },
]

const SOURCE_LABELS: Record<string, string> = {
  simulator: '模拟器',
  blivedm_web: 'B站直连',
  jlivertool: 'JLiverTool',
  bilibili_official: '官方平台',
}

const connBadge = computed(() => {
  const st = state.connection?.state
  const src = SOURCE_LABELS[state.connection?.source] || state.connection?.source || '未连接'
  const rid = state.connection?.room_id
  const roomSuffix = rid && rid !== 'sim-local' && rid !== 'jlivertool' ? ` · ${rid}` : ''
  if (st === 'connected') return { cls: 'badge-ok', text: `${src}${roomSuffix}` }
  if (st === 'connecting') return { cls: 'badge-warn', text: '连接中…' }
  if (st === 'error') return { cls: 'badge-err', text: '连接异常' }
  return { cls: 'badge-warn', text: '未连接' }
})

async function toggleMode() {
  const next = state.settings?.color_mode === 'light' ? 'dark' : 'light'
  try {
    await api('/api/settings', { method: 'PUT', body: JSON.stringify({ color_mode: next }) })
  } catch (e: any) {
    showToast(e.message)
  }
}

function copyOverlay() {
  copyText(`${location.origin}/overlay`, '已复制 OBS 总 Overlay 地址！')
}

function openOverlay() {
  window.open(`${location.origin}/overlay`, '_blank')
}

async function togglePanic() {
  try {
    if (state.panic_active) {
      await api('/api/safety/resume', { method: 'POST', body: '{}' })
      showToast('已恢复 OBS 画面显示')
    } else {
      await api('/api/safety/panic', { method: 'POST', body: '{}' })
      showToast('已紧急清屏并暂停观众上屏！')
    }
  } catch (e: any) { showToast(e.message) }
}

async function toggleQuiet() {
  try {
    const res = await api<{ asmr_quiet_mode: boolean }>('/api/safety/quiet', { method: 'POST', body: '{}' })
    showToast(res.asmr_quiet_mode ? '已开启助眠静音模式' : '已关闭助眠静音模式')
  } catch (e: any) { showToast(e.message) }
}

async function quickHighlight() {
  try {
    const item = await api<{ offset_str: string }>('/api/session/highlight', { method: 'POST', body: JSON.stringify({ label: '主播快捷打点' }) })
    showToast(`已记录高能打点 @ ${item.offset_str}`)
  } catch (e: any) { showToast(e.message) }
}

async function setLayout(layout: string) {
  try {
    await api('/api/settings', { method: 'PUT', body: JSON.stringify({ ui_layout: layout }) })
  } catch (e: any) { showToast(e.message) }
}

function onGlobalKey(e: KeyboardEvent) {
  if (e.ctrlKey && !e.shiftKey && e.key.toLowerCase() === 'k') {
    e.preventDefault()
    paletteOpen.value = !paletteOpen.value
  } else if (e.ctrlKey && e.shiftKey && e.key.toUpperCase() === 'X') {
    e.preventDefault()
    togglePanic()
  } else if (e.ctrlKey && e.shiftKey && e.key.toUpperCase() === 'M') {
    e.preventDefault()
    quickHighlight()
  }
}

const realmStyle = computed(() => {
  const realms = state.theme_pack?.realms || []
  const rid = state.settings?.theme_realm
  const found = realms.find((r: any) => r.id === rid) || realms[0]
  const pal = found?.palette || state.theme_pack?.palette || {}
  const style: Record<string, string> = {}
  if (pal.accent) style['--accent'] = pal.accent
  if (pal.accent_soft) style['--accent-soft'] = pal.accent_soft
  if (pal.accent_alt) style['--accent-alt'] = pal.accent_alt
  if (pal.gold) style['--gold'] = pal.gold
  return style
})

const activeRealmLabel = computed(() => {
  const realms = state.theme_pack?.realms || []
  if (realms.length <= 1) return ''
  const rid = state.settings?.theme_realm
  const found = realms.find((r: any) => r.id === rid) || realms[0]
  return found?.name || ''
})

async function cycleThemeRealm() {
  const realms = state.theme_pack?.realms || []
  if (realms.length <= 1) return
  const curId = state.settings?.theme_realm || realms[0]?.id
  const idx = realms.findIndex((r: any) => r.id === curId)
  const nxt = realms[(idx + 1) % realms.length]
  try {
    await api('/api/settings', { method: 'PUT', body: JSON.stringify({ theme_realm: nxt.id }) })
    showToast(`已切换主题域：${nxt.name}`)
  } catch (e: any) { showToast(e.message) }
}

async function cycleRenderTier() {
  const order = ['eco', 'balanced', 'cinema']
  const cur = state.settings?.render_tier || 'balanced'
  const nxt = order[(order.indexOf(cur) + 1) % order.length]
  try {
    await api('/api/settings', { method: 'PUT', body: JSON.stringify({ render_tier: nxt }) })
    const lbl = { eco: '核显轻量', balanced: '均衡画质', cinema: '旗舰光效' }[nxt]
    showToast(`已切换渲染档位：${lbl}`)
  } catch (e: any) { showToast(e.message) }
}

function onShellPointerMove(e: PointerEvent) {
  const card = (e.target as HTMLElement | null)?.closest('.spotlight-card') as HTMLElement | null
  if (!card) return
  const r = card.getBoundingClientRect()
  card.style.setProperty('--mx', `${e.clientX - r.left}px`)
  card.style.setProperty('--my', `${e.clientY - r.top}px`)
}

async function quitDesktop() {
  if (!window.confirm('确认完全退出 Chat Arcade 桌面程序并停止本地服务吗？')) return
  try {
    await api('/api/desktop/quit', { method: 'POST', body: '{}' })
  } catch {}
}

onMounted(async () => {
  window.addEventListener('keydown', onGlobalKey)
  try {
    const res = await fetch('/api/health')
    const data = await res.json()
    desktopMode.value = Boolean(data?.desktop_mode)
  } catch {}
})
onUnmounted(() => window.removeEventListener('keydown', onGlobalKey))
</script>

<template>
  <div class="shell" :class="{ compact: dockMode }" :style="realmStyle" @pointermove="onShellPointerMove">
    <aside class="sidebar">
      <div class="brand">
        <div class="brand-dot" aria-hidden="true">
          <svg width="22" height="22" viewBox="0 0 24 24" fill="none">
            <path d="M12 2L14.4 9.6L22 12L14.4 14.4L12 22L9.6 14.4L2 12L9.6 9.6L12 2Z" fill="white" fill-opacity="0.95"/>
          </svg>
        </div>
        <div v-if="!dockMode">
          <div class="brand-title">Chat Arcade</div>
          <div class="brand-sub">v{{ state.version }} · 弹幕游乐场</div>
        </div>
      </div>

      <nav class="nav">
        <template v-for="grp in navGroups" :key="grp.label">
          <div v-if="!dockMode" class="nav-group-label">{{ grp.label }}</div>
          <router-link
            v-for="item in grp.items"
            :key="item.to"
            :to="item.to"
            class="nav-item"
            :class="{ active: route.path === item.to }"
            :title="item.label"
          >
            <StudioIcon :name="item.icon" :size="17" />
            <span v-if="!dockMode">{{ item.label }}</span>
            <span v-if="!dockMode && item.badge() > 0" class="nav-pill tabular">{{ item.badge() }}</span>
          </router-link>
        </template>
      </nav>

      <div v-if="!dockMode" class="sidebar-foot">
        <div class="row" style="gap:4px; margin-bottom:8px;">
          <button v-for="l in [{id:'workspace',n:'工作台'},{id:'apple',n:'轻盈'},{id:'compact',n:'紧凑'}]" :key="l.id" class="btn btn-sm" :class="state.settings?.ui_layout === l.id ? 'btn-primary' : ''" style="flex:1;padding:4px 6px;font-size:11px;" @click="setLayout(l.id)">{{ l.n }}</button>
        </div>
        <div class="row" style="gap:6px; margin-bottom:8px;">
          <button class="btn btn-sm" style="flex:1;" @click="guideOpen = true"><StudioIcon name="guide" :size="13" /> 新手引导</button>
          <button class="btn btn-sm" @click="toggleMode" title="切换深浅色">
            <StudioIcon :name="state.settings?.color_mode === 'dark' ? 'sun' : 'moon'" :size="13" />
          </button>
        </div>
        <div class="row" style="gap:6px;">
          <button class="btn btn-sm btn-primary" style="flex:1;" @click="copyOverlay">
            <StudioIcon name="copy" :size="13" /> 复制 OBS 源
          </button>
          <button class="btn btn-sm" @click="openOverlay" title="新标签预览 OBS 画面">
            <StudioIcon name="external" :size="13" />
          </button>
        </div>
      </div>
    </aside>

    <div class="main-col">
      <header class="topbar">
        <div class="row">
          <button class="btn btn-sm" @click="dockMode = !dockMode" title="切换 OBS 停靠栏紧凑模式">
            <StudioIcon name="panel" :size="14" />
          </button>
          <span class="badge" :class="wsConnected ? 'badge-ok' : 'badge-err'">
            <span class="pulse-dot" />
            {{ wsConnected ? '实时同步' : '连接断开' }}
          </span>
          <span class="badge" :class="connBadge.cls">{{ connBadge.text }}</span>
          <span v-if="desktopMode" class="badge badge-ok" title="原生桌面内核运行中">桌面内核</span>
          <span class="badge" :class="state.hype?.fever ? 'badge-warn holo-foil' : 'badge-info'">
            <StudioIcon name="fire" :size="13" /> 热度 <RollingNumber :value="state.hype?.score || 0" />
          </span>
          <span class="muted tabular">事件 <RollingNumber :value="state.stats?.total_events || 0" /></span>
        </div>
        <div class="spacer" />
        <div class="row" style="gap:6px;">
          <button class="btn btn-sm" @click="paletteOpen = true" title="全局快捷搜索 (Ctrl+K)">
            <StudioIcon name="search" :size="14" /> 搜索 <code style="font-size:10px;opacity:0.7;">Ctrl+K</code>
          </button>
          <button class="btn btn-sm" @click="preflightOpen = true" title="开播前 10 秒全链路自检">
            <StudioIcon name="checkin" :size="14" /> 自检
          </button>
          <button v-if="activeRealmLabel" class="btn btn-sm" @click="cycleThemeRealm" title="点击切换主题双域配色">
            🎨 {{ activeRealmLabel }}
          </button>
          <button class="btn btn-sm" @click="cycleRenderTier" title="点击切换渲染画质档位（核显/均衡/旗舰）">
            {{ state.settings?.render_tier === 'cinema' ? '✨ 旗舰' : state.settings?.render_tier === 'eco' ? '🍃 核显' : '⚡ 均衡' }}
          </button>
          <button class="btn btn-sm" @click="quickHighlight" title="记录高能切片时间戳 (Ctrl+Shift+M)">
            <StudioIcon name="highlight" :size="14" /> 打点
          </button>
          <button
            class="btn btn-sm"
            :class="state.settings?.asmr_quiet_mode ? 'btn-primary' : ''"
            @click="toggleQuiet"
            title="助眠静音模式：全局静音提示音与温和动效"
          >
            <StudioIcon name="quiet" :size="14" /> {{ state.settings?.asmr_quiet_mode ? '静音中' : '静音' }}
          </button>
          <button
            class="btn btn-sm"
            :style="state.panic_active ? 'background:#ef4444;color:#fff;border-color:#ef4444;' : 'color:#f87171;border-color:rgba(248,113,113,0.4);'"
            @click="togglePanic"
            title="0.1秒清空 OBS 观众文字并暂停上屏 (Ctrl+Shift+X)"
          >
            <StudioIcon name="panic" :size="14" /> {{ state.panic_active ? '恢复' : '清屏' }}
          </button>
          <button class="btn btn-sm" @click="pageHelpOpen = !pageHelpOpen" title="查看本页使用说明">
            <StudioIcon name="help" :size="14" /> 说明
          </button>
          <button class="btn btn-sm" @click="simOpen = !simOpen">
            <StudioIcon name="sim" :size="14" /> 试玩
          </button>
          <button v-if="desktopMode" class="btn btn-sm" style="color:#f87171;" @click="quitDesktop" title="完全退出桌面程序">
            <StudioIcon name="power" :size="14" /> 退出
          </button>
        </div>
      </header>

      <main class="content">
        <div v-if="state.panic_active" class="card" style="margin-bottom:14px; border-color:#ef4444; background:rgba(239,68,68,0.14); display:flex; align-items:center; justify-content:space-between; padding:12px 16px;">
          <div><strong>🚨 当前处于紧急清屏保护中</strong> · OBS 所有观众画面已清空暂停，防止恶意弹幕上屏</div>
          <button class="btn btn-sm btn-primary" @click="togglePanic">恢复 OBS 显示</button>
        </div>
        <div v-if="pageHelpOpen" class="card" style="margin-bottom:14px; border-color:var(--brand-blue); background:rgba(92,200,255,0.08); padding:12px 16px;">
          <div class="row" style="justify-content:space-between; margin-bottom:6px;">
            <strong>📖 本页说明 · {{ currentHelp.title }}</strong>
            <div class="row" style="gap:6px;">
              <router-link :to="`/guide?tab=${currentHelp.tab}`" class="btn btn-sm btn-primary" @click="pageHelpOpen = false">打开完整图文教程 →</router-link>
              <button class="btn btn-sm" @click="pageHelpOpen = false">收起</button>
            </div>
          </div>
          <div class="muted" style="font-size:12.5px; line-height:1.55;">
            <div><b>用途：</b>{{ currentHelp.role }}</div>
            <div><b>观众弹幕：</b><code>{{ currentHelp.cmds }}</code> · <b>提示：</b>{{ currentHelp.tip }}</div>
          </div>
        </div>
        <router-view v-slot="{ Component }">
          <transition name="page-spring" mode="out-in">
            <component :is="Component" />
          </transition>
        </router-view>
      </main>
    </div>

    <SimulatorDrawer :open="simOpen" @close="simOpen = false" />
    <OnboardingGuide :open="guideOpen" @close="guideOpen = false" />
    <CommandPalette :open="paletteOpen" @close="paletteOpen = false" @open-guide="guideOpen = true" />
    <PreFlightModal :open="preflightOpen" @close="preflightOpen = false" />
  </div>
</template>

<style scoped>
.shell {
  display: flex;
  min-height: 100vh;
}
.sidebar {
  width: 224px;
  flex-shrink: 0;
  position: sticky;
  top: 0;
  height: 100vh;
  overflow-y: auto;
  background: var(--bg-soft);
  border-right: 1px solid var(--border);
  padding: 16px 12px;
  display: flex;
  flex-direction: column;
  gap: 12px;
  transition: width 0.16s ease;
}
.shell.compact .sidebar {
  width: 68px;
  padding: 14px 8px;
  align-items: center;
}
.brand {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 4px 6px;
}
.brand-avatar {
  width: 42px;
  height: 42px;
  border-radius: 14px;
  object-fit: contain;
  background: rgba(255, 255, 255, 0.92);
  border: 2px solid var(--brand-sky);
  padding: 2px;
}
.brand-dot {
  width: 40px;
  height: 40px;
  border-radius: 12px;
  background: linear-gradient(135deg, var(--brand-blue), var(--brand-iris));
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 20px;
}
.brand-title {
  font-size: 15.5px;
  font-weight: 900;
}
.brand-sub {
  font-size: 11px;
  color: var(--text-muted);
}
.nav {
  display: flex;
  flex-direction: column;
  gap: 3px;
  flex: 1;
}
.nav-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 9px 12px;
  border-radius: 12px;
  color: var(--text-muted);
  text-decoration: none;
  font-size: 13px;
  font-weight: 700;
  transition: background 0.14s, color 0.14s;
}
.shell.compact .nav-item {
  justify-content: center;
  padding: 10px;
}
.nav-item:hover {
  background: var(--card);
  color: var(--text);
}
.nav-item.active {
  background: linear-gradient(135deg, rgba(92, 200, 255, 0.2), rgba(243, 208, 139, 0.14));
  color: var(--text);
  border: 1px solid rgba(155, 228, 255, 0.35);
}
.nav-pill {
  margin-left: auto;
  padding: 1px 7px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 800;
  background: rgba(92, 200, 255, 0.18);
  color: var(--brand-sky);
  border: 1px solid rgba(92, 200, 255, 0.3);
}
.sidebar-foot {
  padding: 11px;
  border-radius: 14px;
  background: var(--card);
  border: 1px solid var(--border);
}
.main-col {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
}
.topbar {
  height: 58px;
  padding: 0 20px;
  border-bottom: 1px solid var(--border);
  background: var(--bg-soft);
  display: flex;
  align-items: center;
  gap: 10px;
}
.content {
  flex: 1;
  padding: 20px;
  max-width: 1440px;
  width: 100%;
  margin: 0 auto;
}
@media (max-width: 780px) {
  .shell {
    flex-direction: column;
  }
  .sidebar {
    width: 100% !important;
  }
  .nav {
    flex-direction: row;
    flex-wrap: wrap;
  }
}
</style>
