<script setup lang="ts">
import { onUnmounted, ref, computed, watch } from 'vue'
import { api, copyText, showToast, state } from '../api'
import StudioIcon from '../components/StudioIcon.vue'
import RollingNumber from '../components/RollingNumber.vue'

const adapterChoice = ref<string>(state.settings?.adapter || 'simulator')
const roomId = ref<string>(state.settings?.room_id || '')
const jliverUrl = ref<string>(state.settings?.jlivertool_ws_url || 'ws://127.0.0.1:8081')
const busy = ref(false)
const connOpen = ref(false)
let hydrated = false

watch(
  () => state.settings,
  (s) => {
    if (!hydrated && s && (s.room_id || s.adapter !== 'simulator' || s.jlivertool_ws_url !== 'ws://127.0.0.1:8081')) {
      adapterChoice.value = s.adapter || 'simulator'
      roomId.value = s.room_id || ''
      jliverUrl.value = s.jlivertool_ws_url || 'ws://127.0.0.1:8081'
      hydrated = true
    }
  },
  { deep: true },
)

const qrOpen = ref(false)
const qrImage = ref('')
const qrMessage = ref('')
let pollTimer: number | undefined

const origin = computed(() => location.origin)
const monitorPath = ref<'/overlay?preview_bg=1' | '/overlay/mascot?preview_bg=1' | '/overlay/alerts?preview_bg=1'>('/overlay?preview_bg=1')
const monitorKey = ref(0)
const deckTab = ref<'marshmallow' | 'songs' | 'games' | 'vfx' | 'raffle' | 'scratch' | 'review' | 'asmr'>('marshmallow')

const adapterOptions = [
  { id: 'simulator', title: '内置模拟器', desc: '不开播也能完整预演 13 款小游戏与直播互动' },
  { id: 'blivedm_web', title: '直连 B 站直播间', desc: '输入房间号即匿名接收，可选扫码获取完整 UID' },
  { id: 'jlivertool', title: 'JLiverTool 桥接', desc: '直连本机 ws://127.0.0.1:8081 复用已有登录' },
  { id: 'bilibili_official', title: '官方开放平台', desc: '在设置填写开发者密钥与主播身份码后直连' },
]

const streamDeckPads = [
  { id: 'christmas', icon: 'celebration', title: '冬日圣诞', sub: '心愿树/飘雪' },
  { id: 'birthday', icon: 'celebration', title: '星光生日', sub: '36支蜡烛蛋糕' },
  { id: 'singing', icon: 'songs', title: '歌回舞台', sub: '黑胶点歌单' },
  { id: 'arcade', icon: 'games', title: '游乐场', sub: '13款弹幕游戏' },
  { id: 'marshmallow', icon: 'marshmallow', title: '棉花糖', sub: '朗读与盖章', view: 'marshmallow' },
  { id: 'asmr', icon: 'quiet', title: '深夜助眠', sub: '护耳/触发音' },
  { id: 'radio', icon: 'mascot', title: '3D 桌宠', sub: '陪伴待机' },
]

const liveStamps = [
  { id: 'good', label: '好问题', style: 'pink', emoteKey: 'spark' },
  { id: 'cry', label: '破防了', style: 'sky', emoteKey: 'shy' },
  { id: 'note', label: '记小本本', style: 'gold', emoteKey: 'sign' },
  { id: 'hug', label: '贴贴', style: 'rose', emoteKey: 'hug' },
  { id: 'genius', label: '天才', style: 'violet', emoteKey: 'like' },
  { id: 'next', label: '下次一定', style: 'mint', emoteKey: 'milktea' },
]

const flagshipGames = computed(() => {
  const want = ['claw', 'merge', 'plinko', 'teatrick', 'floral']
  const list = state.games || []
  return want.map((id) => list.find((g: any) => g.id === id)).filter(Boolean)
})

const topOverlayUrls = [
  { label: '3D VRM 互动桌宠独立源（推荐 1920×1080）', path: '/overlay/mascot' },
  { label: '全屏礼物 / 大航海 / SC 特效独立源', path: '/overlay/alerts' },
  { label: '总画面（自动切换游戏/庆典/抽奖/点歌）', path: '/overlay' },
  { label: 'VUP 弹幕 + SC 置顶浮层', path: '/overlay/chat' },
]

const moreOverlayUrls = [
  { label: '歌回流体节拍舞台（Fluid + Vinyl）', path: '/overlay/stage' },
  { label: '深夜助眠状态签（ASMR 护耳）', path: '/overlay/asmr' },
  { label: '全员弹幕刮刮乐独立源', path: '/overlay/scratch' },
  { label: '投稿左右滑卡评鉴独立源', path: '/overlay/review' },
  { label: '顶层透明氛围特效（飘雪 / 彩带）', path: '/overlay/atmosphere' },
  { label: '冬日圣诞 / 生日庆典独立舞台', path: '/overlay/celebration' },
  { label: '弹幕永生花相框独立舞台', path: '/overlay/floral' },
  { label: '歌回点歌单挂件', path: '/overlay/songs' },
  { label: '观众棉花糖朗读卡片', path: '/overlay/marshmallow' },
  { label: 'OBS 自定义停靠栏控制台', path: '/dock' },
]

async function applyPad(pad: any) {
  try {
    if (pad.view) {
      await api('/api/settings', { method: 'PUT', body: JSON.stringify({ active_view: pad.view, scene_preset: pad.id }) })
    } else {
      await api('/api/presets/apply', { method: 'POST', body: JSON.stringify({ preset: pad.id }) })
    }
    showToast(`已切至「${pad.title}」`)
  } catch (e: any) {
    showToast(e.message)
  }
}

async function connectSource() {
  busy.value = true
  try {
    const res = await api('/api/connection/connect', {
      method: 'POST',
      body: JSON.stringify({
        adapter: adapterChoice.value,
        room_id: roomId.value,
        jlivertool_ws_url: jliverUrl.value,
      }),
    })
    hydrated = true
    if (res?.state === 'error') {
      showToast(res.last_error || '连接失败')
    } else {
      showToast('事件源已切换并连接')
      connOpen.value = false
    }
  } catch (e: any) {
    showToast(e.message)
  } finally {
    busy.value = false
  }
}

async function disconnectSource() {
  try {
    await api('/api/connection/disconnect', { method: 'POST' })
    showToast('已断开当前连接')
  } catch (e: any) {
    showToast(e.message)
  }
}

async function startQrLogin() {
  qrOpen.value = true
  qrImage.value = ''
  qrMessage.value = '正在生成官方二维码…'
  try {
    const data = await api('/api/auth/qr/generate', { method: 'POST' })
    qrImage.value = data.image_data_url
    qrMessage.value = '请打开手机 B 站扫码登录（凭证仅保存在本机 data/secrets.json）'
    if (pollTimer) window.clearInterval(pollTimer)
    pollTimer = window.setInterval(async () => {
      try {
        const res = await api('/api/auth/qr/poll')
        qrMessage.value = res.message
        if (res.status === 'confirmed') {
          window.clearInterval(pollTimer)
          showToast(`登录成功：${res.account_name}`)
          qrOpen.value = false
        } else if (res.status === 'expired' || res.status === 'error') {
          window.clearInterval(pollTimer)
        }
      } catch (e: any) {
        qrMessage.value = e.message
      }
    }, 2200)
  } catch (e: any) {
    qrMessage.value = e.message
  }
}

async function logoutBili() {
  try {
    await api('/api/auth/logout', { method: 'POST' })
    showToast('已清除本机 B 站登录态')
  } catch (e: any) {
    showToast(e.message)
  }
}

async function sendStamp(st: { id: string; label: string; style: string; emoteKey: string }) {
  const pack = state.theme_pack || {}
  const ef = pack.emote_map?.[st.emoteKey]
  const emoteUrl = ef && pack.emotes_base_url ? `${pack.emotes_base_url}/${ef}` : ''
  try {
    await api('/api/marshmallow/stamp', {
      method: 'POST',
      body: JSON.stringify({ id: st.id, label: st.label, style: st.style, emote_url: emoteUrl }),
    })
    showToast(`已盖章「${st.label}」`)
  } catch (e: any) {
    showToast(e.message)
  }
}

async function clearStamp() {
  try {
    await api('/api/marshmallow/stamp/clear', { method: 'POST', body: '{}' })
  } catch (e: any) {
    showToast(e.message)
  }
}

async function pinMm(id: string) {
  try {
    await api('/api/marshmallow/pin', { method: 'POST', body: JSON.stringify({ id }) })
  } catch (e: any) {
    showToast(e.message)
  }
}

async function dismissMm() {
  try {
    await api('/api/marshmallow/dismiss', { method: 'POST', body: '{}' })
  } catch (e: any) {
    showToast(e.message)
  }
}

async function nextSong() {
  try {
    await api('/api/songs/next', { method: 'POST', body: '{}' })
    showToast('已切至下一首')
  } catch (e: any) {
    showToast(e.message)
  }
}

async function pushGame(gid: string) {
  try {
    await api('/api/settings', { method: 'PUT', body: JSON.stringify({ active_view: `game:${gid}`, active_game_id: gid }) })
    showToast('已投送游戏到 OBS')
  } catch (e: any) {
    showToast(e.message)
  }
}

async function previewRule(rid: string) {
  try {
    await api(`/api/gifts/preview/${rid}`, { method: 'POST', body: '{}' })
    showToast('已触发特效试播')
  } catch (e: any) {
    showToast(e.message)
  }
}

async function pulseHype(emoteKey = 'love', text = '星光气氛拉满 ✨') {
  try {
    await api('/api/hype/pulse', { method: 'POST', body: JSON.stringify({ weight: 30, emote_key: emoteKey, text }) })
  } catch (e: any) {
    showToast(e.message)
  }
}

async function quickRaffle(action: 'start' | 'draw' | 'reset') {
  try {
    const body = action === 'start' ? { keyword: '抽奖', winner_count: 1, duration_sec: 0 } : {}
    await api(`/api/raffle/${action}`, { method: 'POST', body: JSON.stringify(body) })
    showToast(action === 'start' ? '已开启弹幕抽奖' : action === 'draw' ? '已开奖！' : '已重置抽奖')
  } catch (e: any) {
    showToast(e.message)
  }
}

async function setMascotCam(preset: 'full' | 'bust' | 'peek') {
  try {
    await api('/api/settings', { method: 'PUT', body: JSON.stringify({ mascot_camera: preset }) })
    showToast(`3D 桌宠机位：${preset === 'full' ? '全身' : preset === 'bust' ? '半身特写' : '探头'}`)
  } catch (e: any) { showToast(e.message) }
}

async function quickScratch(action: 'start' | 'reveal' | 'reset') {
  try {
    await api(`/api/scratch/${action}`, { method: 'POST', body: '{}' })
    showToast(action === 'start' ? '已开启弹幕刮刮乐' : action === 'reveal' ? '已揭晓大奖' : '已重置')
  } catch (e: any) { showToast(e.message) }
}

async function quickSwipe(dir: 'left' | 'right') {
  try {
    await api('/api/review/swipe', { method: 'POST', body: JSON.stringify({ direction: dir }) })
  } catch (e: any) { showToast(e.message) }
}

async function danmakuToMarshmallow(ev: any) {
  try {
    await api('/api/marshmallow/add', {
      method: 'POST',
      body: JSON.stringify({ user_name: ev.user?.display_name || '观众', text: ev.payload?.text || '' }),
    })
    showToast('已收入棉花糖队列')
  } catch (e: any) {
    showToast(e.message)
  }
}

onUnmounted(() => {
  if (pollTimer) window.clearInterval(pollTimer)
})
</script>

<template>
  <div class="cockpit-wrap">
    <!-- Top Telemetry & Quick Connection Bar -->
    <section class="card spotlight-card telemetry-bar">
      <div class="telemetry-row">
        <div class="row" style="gap:10px;">
          <StudioIcon name="dashboard" :size="22" />
          <div>
            <div style="font-size:17px; font-weight:900;">
              一屏开播导播舱 <span class="muted" style="font-weight:700;">v{{ state.version }}</span>
            </div>
            <div class="muted" style="font-size:12px;">
              {{ state.connection?.room_title ? `直播间：${state.connection.room_title}` : '单屏零切换操控 · 左侧实时监看 · 中间互动导播 · 右侧弹幕流' }}
            </div>
          </div>
        </div>

        <div class="metrics-strip tabular">
          <span>💬 弹幕 <strong><RollingNumber :value="state.impression?.metrics?.danmaku_count || 0" /></strong></span>
          <span>👥 观众 <strong><RollingNumber :value="state.impression?.metrics?.active_viewers || 0" /></strong></span>
          <span>🎁 礼物 <strong><RollingNumber :value="state.impression?.metrics?.gift_count || 0" /></strong></span>
          <span>🎵 待唱 <strong><RollingNumber :value="state.songs?.queue?.length || 0" /></strong></span>
          <span :class="{ 'holo-foil': state.hype?.fever }" style="border-color:rgba(251,191,36,0.45);">
            🔥 热度 <strong><RollingNumber :value="state.hype?.score || 0" /></strong>
          </span>
        </div>

        <div class="row" style="gap:8px;">
          <button class="btn btn-sm" @click="connOpen = !connOpen">
            <StudioIcon name="integrations" :size="14" /> {{ connOpen ? '收起连接' : '连接直播间' }}
          </button>
          <button class="btn btn-sm btn-primary" @click="copyText(`${origin}/overlay`, '已复制 OBS 总画面地址！')">
            <StudioIcon name="copy" :size="14" /> 复制 OBS 总源
          </button>
        </div>
      </div>

      <div v-if="connOpen" class="conn-drawer">
        <div class="grid-4" style="margin-bottom:10px;">
          <button
            v-for="opt in adapterOptions"
            :key="opt.id"
            class="adapter-card"
            :class="{ selected: adapterChoice === opt.id }"
            @click="adapterChoice = opt.id"
          >
            <strong>{{ opt.title }}</strong>
            <div class="muted" style="text-align:left; margin-top:4px;">{{ opt.desc }}</div>
          </button>
        </div>
        <div class="row" style="justify-content:space-between; flex-wrap:wrap; gap:10px;">
          <div v-if="adapterChoice === 'blivedm_web'" style="flex:1; min-width:260px;">
            <input v-model="roomId" class="input" placeholder="输入 B 站房间号或 live.bilibili.com 链接" />
          </div>
          <div v-else-if="adapterChoice === 'jlivertool'" style="flex:1; min-width:260px;">
            <input v-model="jliverUrl" class="input" placeholder="ws://127.0.0.1:8081" />
          </div>
          <div v-else class="muted">{{ state.adapters?.[adapterChoice]?.capabilities?.note || '点击连接即可开始接收事件。' }}</div>
          <div class="row" style="gap:8px;">
            <button v-if="adapterChoice === 'blivedm_web' && !state.secret_flags?.has_bilibili_login" class="btn btn-sm" @click="startQrLogin">扫码登录</button>
            <button v-if="adapterChoice === 'blivedm_web' && state.secret_flags?.has_bilibili_login" class="btn btn-sm" @click="logoutBili">退出 {{ state.secret_flags.account_name }}</button>
            <button class="btn btn-sm btn-primary" :disabled="busy" @click="connectSource">{{ busy ? '连接中…' : '连接' }}</button>
            <button class="btn btn-sm btn-danger" @click="disconnectSource">断开</button>
          </div>
        </div>
      </div>
    </section>

    <!-- 3-Column Zero-Switch Director Cockpit -->
    <div class="cockpit-grid">
      <!-- LEFT: Live 16:9 Stage Monitor + Stream Deck Pads -->
      <section class="card spotlight-card col-panel">
        <div class="row" style="justify-content:space-between; margin-bottom:8px;">
          <div class="card-title" style="margin:0;"><StudioIcon name="panel" :size="16" /> OBS 实时监看</div>
          <div class="row" style="gap:4px;">
            <button class="btn btn-sm" :class="monitorPath === '/overlay?preview_bg=1' ? 'btn-primary' : ''" @click="monitorPath = '/overlay?preview_bg=1'">总画面</button>
            <button class="btn btn-sm" :class="monitorPath === '/overlay/mascot?preview_bg=1' ? 'btn-primary' : ''" @click="monitorPath = '/overlay/mascot?preview_bg=1'">3D桌宠</button>
            <button class="btn btn-sm" :class="monitorPath === '/overlay/alerts?preview_bg=1' ? 'btn-primary' : ''" @click="monitorPath = '/overlay/alerts?preview_bg=1'">特效层</button>
          </div>
        </div>

        <div class="monitor-box">
          <iframe :key="monitorPath + monitorKey" :src="`${origin}${monitorPath}`" class="monitor-frame" title="OBS 实时监看" />
        </div>

        <div class="row" style="justify-content:space-between; margin-top:8px;">
          <span class="muted" style="font-size:11.5px;">3D 桌宠机位</span>
          <div class="row" style="gap:4px;">
            <button v-for="c in [['full','全身'],['bust','半身'],['peek','探头']]" :key="c[0]" class="btn btn-sm" :class="state.settings?.mascot_camera === c[0] ? 'btn-primary' : ''" @click="setMascotCam(c[0] as any)">{{ c[1] }}</button>
          </div>
        </div>

        <div v-if="(state.theme_pack?.vrm_models || []).length > 0" class="row" style="justify-content:space-between; margin-top:6px; flex-wrap:wrap; gap:4px;">
          <span class="muted" style="font-size:11.5px;">3D 换装</span>
          <div class="row" style="gap:4px; flex-wrap:wrap;">
            <button
              v-for="m in state.theme_pack.vrm_models"
              :key="m.id"
              class="btn btn-sm"
              :class="(state.settings?.mascot_vrm_id || state.theme_pack.vrm_models[0]?.id) === m.id ? 'btn-primary' : ''"
              @click="api('/api/settings', { method: 'PUT', body: JSON.stringify({ mascot_vrm_id: m.id }) }).then(() => showToast('已切换模型：' + m.name))"
            >{{ m.name }}</button>
          </div>
        </div>

        <div v-if="(state.theme_pack?.vrm_models || []).length > 0" class="row" style="justify-content:space-between; margin-top:6px; flex-wrap:wrap; gap:4px;">
          <span class="muted" style="font-size:11.5px;">桌宠互动</span>
          <div class="row" style="gap:4px; flex-wrap:wrap;">
            <button class="btn btn-sm" @click="api('/api/mascot/prop', { method: 'POST', body: JSON.stringify({ prop: 'milktea', bubble: '谢谢投喂奶茶！干杯 ✨' }) })">🧋 投喂奶茶</button>
            <button class="btn btn-sm" @click="api('/api/mascot/prop', { method: 'POST', body: JSON.stringify({ prop: 'star', bubble: '应援棒挥起来！✨' }) })">🌟 应援棒</button>
            <button class="btn btn-sm" @click="api('/api/mascot/prop', { method: 'POST', body: JSON.stringify({ prop: 'heart', bubble: '贴贴摸摸头 ~' }) })">💕 摸摸头</button>
          </div>
        </div>

        <div class="card-title" style="margin:14px 0 8px;"><StudioIcon name="celebration" :size="16" /> Stream Deck 场景键</div>
        <div class="deck-pads">
          <button
            v-for="p in streamDeckPads"
            :key="p.id"
            class="deck-pad"
            :class="{ 'border-beam active': state.settings?.scene_preset === p.id }"
            @click="applyPad(p)"
          >
            <StudioIcon :name="p.icon" :size="20" />
            <div style="text-align:left;">
              <div style="font-size:12.5px; font-weight:800;">{{ p.title }}</div>
              <div class="muted" style="font-size:10.5px;">{{ p.sub }}</div>
            </div>
          </button>
        </div>
      </section>

      <!-- CENTER: Zero-Switch Mid-Stream Control Deck -->
      <section class="card spotlight-card col-panel">
        <div class="deck-tabs">
          <button class="btn btn-sm" :class="deckTab === 'marshmallow' ? 'btn-primary' : ''" @click="deckTab = 'marshmallow'">
            <StudioIcon name="marshmallow" :size="14" /> 棉花糖&印章
          </button>
          <button class="btn btn-sm" :class="deckTab === 'songs' ? 'btn-primary' : ''" @click="deckTab = 'songs'">
            <StudioIcon name="songs" :size="14" /> 歌回切歌
          </button>
          <button class="btn btn-sm" :class="deckTab === 'games' ? 'btn-primary' : ''" @click="deckTab = 'games'">
            <StudioIcon name="games" :size="14" /> 王牌游戏
          </button>
          <button class="btn btn-sm" :class="deckTab === 'vfx' ? 'btn-primary' : ''" @click="deckTab = 'vfx'">
            <StudioIcon name="gifts" :size="14" /> 特效&气氛
          </button>
          <button class="btn btn-sm" :class="deckTab === 'raffle' ? 'btn-primary' : ''" @click="deckTab = 'raffle'">
            <StudioIcon name="raffle" :size="14" /> 快捷抽奖
          </button>
          <button class="btn btn-sm" :class="deckTab === 'scratch' ? 'btn-primary' : ''" @click="deckTab = 'scratch'">
            <StudioIcon name="celebration" :size="14" /> 刮刮乐
          </button>
          <button class="btn btn-sm" :class="deckTab === 'review' ? 'btn-primary' : ''" @click="deckTab = 'review'">
            <StudioIcon name="stamp" :size="14" /> 滑卡评鉴
          </button>
          <button class="btn btn-sm" :class="deckTab === 'asmr' ? 'btn-primary' : ''" @click="deckTab = 'asmr'">
            <StudioIcon name="quiet" :size="14" /> 助眠工坊
          </button>
        </div>

        <!-- Tab: Marshmallow + 6 Live Stamps -->
        <div v-if="deckTab === 'marshmallow'" class="col" style="gap:10px; margin-top:12px;">
          <div v-if="state.marshmallow?.active_card" class="active-mm">
            <div class="row" style="justify-content:space-between; margin-bottom:6px;">
              <span class="badge badge-ok">正在朗读 · {{ state.marshmallow.active_card.user_name }}</span>
              <button class="btn btn-sm btn-primary" @click="dismissMm">读完了，下一条</button>
            </div>
            <div style="font-size:13.5px; line-height:1.55; max-height:92px; overflow-y:auto; white-space:pre-wrap;">
              {{ state.marshmallow.active_card.text }}
            </div>
          </div>
          <div v-else class="muted" style="padding:10px; border-radius:10px; background:var(--input-bg);">
            当前没有上屏的棉花糖，点击下方待读列表即可一键上屏 ✨
          </div>

          <div class="row" style="justify-content:space-between;">
            <strong style="font-size:12.5px;"><StudioIcon name="stamp" :size="14" /> 实时盖章互动（直接砸向 OBS 信纸）</strong>
            <button v-if="state.marshmallow?.active_stamp" class="btn btn-sm" @click="clearStamp">清除印章</button>
          </div>
          <div class="stamp-grid">
            <button v-for="st in liveStamps" :key="st.id" class="btn btn-sm stamp-btn" @click="sendStamp(st)">
              {{ st.label }}
            </button>
          </div>

          <div class="list-scroll">
            <div v-for="it in (state.marshmallow?.items || []).slice(0, 8)" :key="it.id" class="mini-row">
              <div style="min-width:0; flex:1;">
                <div class="muted" style="font-size:11px;">{{ it.user_name }}</div>
                <div style="font-size:12.5px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">{{ it.text }}</div>
              </div>
              <button class="btn btn-sm btn-primary" @click="pinMm(it.id)">上屏</button>
            </div>
          </div>
        </div>

        <!-- Tab: Songs -->
        <div v-else-if="deckTab === 'songs'" class="col" style="gap:10px; margin-top:12px;">
          <div class="row" style="justify-content:space-between;">
            <div>
              <div class="muted" style="font-size:11px;">正在演唱</div>
              <div style="font-size:16px; font-weight:900;">
                {{ state.songs?.current_song?.title || '暂无正在演唱曲目' }}
              </div>
            </div>
            <button class="btn btn-sm btn-primary" @click="nextSong">切下一首 →</button>
          </div>
          <div class="list-scroll">
            <div v-for="s in (state.songs?.queue || []).slice(0, 10)" :key="s.id" class="mini-row">
              <span><strong>{{ s.priority ? '⚓' : '#' + s.index }}</strong> {{ s.title }}</span>
              <span class="muted">{{ s.requester }}</span>
            </div>
            <div v-if="!(state.songs?.queue || []).length" class="muted">点歌队列为空，观众发「点歌 歌名」自动排队</div>
          </div>
        </div>

        <!-- Tab: Top 5 Flagship Games -->
        <div v-else-if="deckTab === 'games'" class="col" style="gap:8px; margin-top:12px;">
          <div v-for="g in flagshipGames" :key="g.id" class="mini-row">
            <div style="min-width:0;">
              <strong style="font-size:13px;">{{ g.name }}</strong>
              <div class="muted" style="font-size:11px;">{{ (g.commands || []).join(' / ') }}</div>
            </div>
            <button class="btn btn-sm btn-primary" @click="pushGame(g.id)">投送 OBS</button>
          </div>
        </div>

        <!-- Tab: VFX & Hype -->
        <div v-else-if="deckTab === 'vfx'" class="col" style="gap:10px; margin-top:12px;">
          <div class="grid-2" style="gap:8px;">
            <button class="btn btn-sm btn-gold" @click="previewRule('rule-guard-1')">👑 试播总督登舰</button>
            <button class="btn btn-sm btn-pink" @click="previewRule('rule-guard-2')">⚓ 试播提督登舰</button>
            <button class="btn btn-sm btn-primary" @click="previewRule('rule-guard-3')">⚓ 试播舰长登舰</button>
            <button class="btn btn-sm" @click="previewRule('rule-sc')">✨ 试播 UR 醒目留言</button>
          </div>
          <div class="row" style="gap:8px; flex-wrap:wrap;">
            <button class="btn btn-sm" @click="pulseHype('love', '可爱暴击！')">💕 发射喜爱气泡</button>
            <button class="btn btn-sm" @click="pulseHype('clap', '神仙唱功！')">👏 发射鼓掌气泡</button>
            <button class="btn btn-sm btn-pink" @click="pulseHype('spark', '热度 Fever 冲呀！')">🔥 拉满热度 Fever</button>
          </div>
        </div>

        <!-- Tab: ScratchCard -->
        <div v-else-if="deckTab === 'scratch'" class="col" style="gap:10px; margin-top:12px;">
          <div class="row" style="justify-content:space-between;">
            <span class="badge badge-info">已刮开 {{ state.scratch?.cleared_pct || 0 }}%</span>
            <div class="row" style="gap:6px;">
              <button class="btn btn-sm btn-primary" @click="quickScratch('start')">开启刮刮乐</button>
              <button class="btn btn-sm btn-gold" @click="quickScratch('reveal')">直接揭晓</button>
              <button class="btn btn-sm" @click="quickScratch('reset')">重置</button>
            </div>
          </div>
          <div class="muted">{{ state.scratch?.prize_text }}</div>
        </div>

        <!-- Tab: SwipeReview -->
        <div v-else-if="deckTab === 'review'" class="col" style="gap:10px; margin-top:12px;">
          <div v-if="state.review?.current" class="active-mm">
            <strong>{{ state.review.current.title }}</strong>
            <div class="muted" style="margin:4px 0;">左 {{ state.review.votes_left }} 票 · 右 {{ state.review.votes_right }} 票</div>
            <div class="row" style="gap:8px; margin-top:6px;">
              <button class="btn btn-sm" @click="quickSwipe('left')">← 下次一定</button>
              <button class="btn btn-sm btn-pink" @click="quickSwipe('right')">神作入库 →</button>
            </div>
          </div>
          <div v-else class="muted">暂无待评鉴投稿，前往左侧「滑卡评鉴」添加 ✨</div>
        </div>

        <!-- Tab: ASMR Sanctuary Workshop -->
        <div v-else-if="deckTab === 'asmr'" class="col" style="gap:10px; margin-top:12px;">
          <div class="row" style="justify-content:space-between;">
            <span class="badge" :class="state.widgets?.asmr?.enabled ? 'badge-ok' : 'badge-warn'">
              {{ state.widgets?.asmr?.enabled ? '🎧 助眠工坊已开启（弹幕可点单）' : '未开启助眠点单' }}
            </span>
            <div class="row" style="gap:6px;">
              <button class="btn btn-sm btn-primary" @click="api('/api/widgets/asmr', { method: 'POST', body: JSON.stringify({ action: 'toggle' }) })">
                {{ state.widgets?.asmr?.enabled ? '关闭点单' : '开启点单' }}
              </button>
              <button class="btn btn-sm" @click="api('/api/presets/apply', { method: 'POST', body: JSON.stringify({ preset: 'asmr' }) }).then(() => showToast('已切至深夜助眠护耳模式'))">
                🌙 一键护耳模式
              </button>
            </div>
          </div>
          <div class="row" style="gap:6px; flex-wrap:wrap;">
            <button
              v-for="p in (state.widgets?.asmr?.presets || [])"
              :key="p"
              class="btn btn-sm"
              :class="state.widgets?.asmr?.current_trigger === p ? 'btn-primary' : ''"
              @click="api('/api/widgets/asmr', { method: 'POST', body: JSON.stringify({ action: 'configure', current_trigger: p }) })"
            >{{ p }}</button>
          </div>
          <div class="row" style="justify-content:space-between; margin-top:4px;">
            <span class="muted" style="font-size:12px;">观众点单队列（{{ (state.widgets?.asmr?.queue || []).length }}）</span>
            <button v-if="(state.widgets?.asmr?.queue || []).length > 0" class="btn btn-sm btn-gold" @click="api('/api/widgets/asmr', { method: 'POST', body: JSON.stringify({ action: 'next' }) })">
              切换下一个点单
            </button>
          </div>
        </div>

        <!-- Tab: Quick Raffle -->
        <div v-else class="col" style="gap:10px; margin-top:12px;">
          <div class="row" style="justify-content:space-between;">
            <span class="badge badge-info">状态：{{ state.raffle?.state }} · 参与 {{ state.raffle?.participant_count || 0 }} 人</span>
            <div class="row" style="gap:6px;">
              <button class="btn btn-sm btn-primary" @click="quickRaffle('start')">发起抽奖</button>
              <button class="btn btn-sm btn-gold" @click="quickRaffle('draw')">开奖</button>
              <button class="btn btn-sm" @click="quickRaffle('reset')">重置</button>
            </div>
          </div>
          <div v-if="state.raffle?.winners?.length" class="notice">
            🎉 中奖名单：{{ state.raffle.winners.map((w: any) => w.display_name).join('、') }}
          </div>
        </div>
      </section>

      <!-- RIGHT: Live Danmaku Feed + Quick OBS Sources -->
      <section class="card spotlight-card col-panel">
        <div class="card-title" style="margin-bottom:8px;"><StudioIcon name="impression" :size="16" /> 实时事件流</div>
        <div v-if="!state.recent_events?.length" class="muted">暂无事件，点击右上角「试玩」即可体验！</div>
        <div v-else class="feed">
          <div v-for="ev in [...state.recent_events].reverse().slice(0, 12)" :key="ev.event_id" class="feed-item">
            <span class="badge" :class="ev.type === 'danmaku' ? 'badge-info' : ev.type === 'gift' ? 'badge-ok' : 'badge-warn'">
              {{ ev.type }}
            </span>
            <div style="min-width:0; flex:1;">
              <strong>{{ ev.user?.display_name }}</strong>
              <span class="muted" style="margin-left:4px;">
                {{ ev.payload?.text || (ev.payload?.gift_name ? `${ev.payload.gift_name} ×${ev.payload.gift_count || 1}` : ev.payload?.super_chat_text || '') }}
              </span>
            </div>
            <button v-if="ev.type === 'danmaku' && ev.payload?.text" class="btn btn-sm" style="padding:2px 7px;font-size:11px;" @click="danmakuToMarshmallow(ev)" title="收入棉花糖箱">✉️</button>
          </div>
        </div>

        <div class="card-title" style="margin:12px 0 8px;"><StudioIcon name="copy" :size="16" /> OBS 透明源</div>
        <div class="url-list">
          <div class="url-row" v-for="u in topOverlayUrls" :key="u.path">
            <div style="min-width:0; font-size:12px;">
              <strong>{{ u.label }}</strong>
              <div class="muted" style="overflow:hidden; text-overflow:ellipsis;">{{ origin }}{{ u.path }}</div>
            </div>
            <button class="btn btn-sm" @click="copyText(`${origin}${u.path}`, `已复制「${u.label}」`)">复制</button>
          </div>
        </div>
        <details style="margin-top:8px;">
          <summary class="muted" style="cursor:pointer; font-size:12px;">展开更多独立源（{{ moreOverlayUrls.length }} 个）</summary>
          <div class="url-list" style="margin-top:6px;">
            <div class="url-row" v-for="u in moreOverlayUrls" :key="u.path">
              <div style="min-width:0; font-size:12px;">{{ u.label }}</div>
              <button class="btn btn-sm" @click="copyText(`${origin}${u.path}`, `已复制「${u.label}」`)">复制</button>
            </div>
          </div>
        </details>
      </section>
    </div>

    <div v-if="qrOpen" class="modal-backdrop" @click.self="qrOpen = false">
      <div class="card modal-box">
        <div class="card-title">B 站扫码登录（可选）</div>
        <div v-if="qrImage" style="text-align:center;">
          <img :src="qrImage" style="width:210px;height:210px;border-radius:14px;background:#fff;padding:8px;" alt="登录二维码" />
        </div>
        <p class="muted" style="text-align:center;">{{ qrMessage }}</p>
        <div class="row" style="justify-content:center;">
          <button class="btn btn-sm" @click="qrOpen = false">关闭</button>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.cockpit-wrap { display: flex; flex-direction: column; gap: 14px; }
.telemetry-bar { padding: 14px 18px; }
.telemetry-row { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; }
.metrics-strip { display: flex; flex-wrap: wrap; gap: 8px; font-size: 12px; }
.metrics-strip span { padding: 4px 10px; border-radius: 999px; background: rgba(14, 28, 54, 0.45); border: 1px solid var(--border); }
[data-mode='light'] .metrics-strip span { background: rgba(255, 255, 255, 0.85); }
.conn-drawer { margin-top: 12px; padding-top: 12px; border-top: 1px solid var(--border); }
.cockpit-grid { display: grid; grid-template-columns: 360px minmax(0, 1fr) 330px; gap: 14px; align-items: start; }
@media (max-width: 1180px) { .cockpit-grid { grid-template-columns: 1fr; } }
.col-panel { padding: 16px; }
.monitor-box { border-radius: 14px; overflow: hidden; border: 1px solid var(--border-strong); background: radial-gradient(circle at 30% 20%, rgba(92, 200, 255, 0.16), #060a14); aspect-ratio: 16 / 9; }
.monitor-frame { width: 100%; height: 100%; border: 0; background: transparent; }
.deck-pads { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; }
.deck-pad {
  display: flex; align-items: center; gap: 9px; padding: 10px 11px; border-radius: 13px;
  border: 1px solid var(--border); background: var(--input-bg); color: var(--text); cursor: pointer;
  transition: transform 160ms cubic-bezier(0.22, 1, 0.36, 1), border-color 160ms ease;
}
.deck-pad:hover { transform: translateY(-1px); border-color: var(--brand-sky); }
.deck-pad.active { border-color: var(--brand-sky); background: rgba(59, 167, 240, 0.14); }
.deck-tabs { display: flex; flex-wrap: wrap; gap: 6px; padding-bottom: 10px; border-bottom: 1px solid var(--border); }
.active-mm { padding: 12px; border-radius: 12px; background: rgba(92, 200, 255, 0.10); border: 1px solid rgba(92, 200, 255, 0.32); }
.stamp-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 6px; }
.stamp-btn { justify-content: center; font-weight: 800; }
.list-scroll { display: flex; flex-direction: column; gap: 6px; max-height: 250px; overflow-y: auto; }
.mini-row { display: flex; align-items: center; justify-content: space-between; gap: 8px; padding: 8px 10px; border-radius: 10px; background: var(--input-bg); border: 1px solid var(--border); }
.adapter-card { display: flex; flex-direction: column; align-items: flex-start; padding: 10px 12px; border-radius: 12px; border: 1.5px solid var(--border); background: var(--input-bg); color: var(--text); cursor: pointer; }
.adapter-card.selected { border-color: var(--brand-sky); background: rgba(59, 167, 240, 0.14); }
.url-list { display: flex; flex-direction: column; gap: 6px; }
.url-row { display: flex; justify-content: space-between; align-items: center; gap: 8px; padding: 7px 10px; border-radius: 10px; background: var(--input-bg); border: 1px solid var(--border); }
.url-row .btn { white-space: nowrap; flex-shrink: 0; }
.feed { display: flex; flex-direction: column; gap: 6px; max-height: 270px; overflow-y: auto; }
.feed-item { display: flex; align-items: center; gap: 6px; font-size: 12px; padding: 6px 8px; border-radius: 10px; background: var(--input-bg); }
.modal-backdrop { position: fixed; inset: 0; background: rgba(6, 12, 26, 0.72); display: flex; align-items: center; justify-content: center; z-index: 1000; }
.modal-box { width: 340px; max-width: 92vw; }
</style>
