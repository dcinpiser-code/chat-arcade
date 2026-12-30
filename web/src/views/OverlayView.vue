<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import gsap from 'gsap'
import AnimeIcon from '../components/AnimeIcon.vue'
import CelebrationStage from '../components/CelebrationStage.vue'
import VfxCinemaStage from '../components/VfxCinemaStage.vue'
import StudioIcon from '../components/StudioIcon.vue'
import FluidAuroraBg from '../components/FluidAuroraBg.vue'
import ScratchCardStage from '../components/ScratchCardStage.vue'
import SwipeReviewStage from '../components/SwipeReviewStage.vue'
import SpinWheelStage from '../components/SpinWheelStage.vue'
import FleetGameStage from '../components/FleetGameStage.vue'
import { beatState, ensureBeatLoop } from '../vfx/audioBeat'
import {
  chatFeed,
  onActionFeedback,
  onAnnouncerNotice,
  onEmotePop,
  onGiftTrigger,
  onMascotProp,
  onPanicClear,
  playChime,
  scFeed,
  state,
  type AnnouncerNotice,
  type GiftTrigger,
} from '../api'

const props = defineProps<{ mode?: string; gameId?: string }>()

const activeGift = ref<GiftTrigger | null>(null)
const pendingGifts: GiftTrigger[] = []
let giftTimer: number | undefined
let offGift: (() => void) | null = null

const activeNotice = ref<AnnouncerNotice | null>(null)
const pendingNotices: AnnouncerNotice[] = []
let noticeTimer: number | undefined
let offNotice: (() => void) | null = null

const liveFeedback = ref('')
let fbTimer: number | undefined
let offFeedback: (() => void) | null = null

const nowTick = ref(Date.now())
let tickTimer: number | undefined

const scale = computed(() => state.settings?.overlay_scale || 1.0)
const overlayPosition = computed(() => state.settings?.overlay_position || 'center')
const overlayCardWidth = computed(() => Number(state.settings?.overlay_card_width || 820))
const overlayListLimit = computed(() => Math.max(3, Math.min(20, Number(state.settings?.overlay_list_limit || 8))))
const overlayGameFill = computed(() => state.settings?.overlay_game_fill || 'standard')
const mmDisplay = computed(() => state.marshmallow?.display || {
  font_size: 22,
  auto_scroll: false,
  scroll_speed: 28,
  scroll_offset: 0,
  fill_viewport: false,
})
const mmBodyRef = ref<HTMLElement | null>(null)
let mmRaf = 0
let mmLastTs = 0

function stepMmScroll(ts: number) {
  const el = mmBodyRef.value
  if (el && mmDisplay.value.auto_scroll) {
    if (mmLastTs) {
      const dt = (ts - mmLastTs) / 1000
      el.scrollTop += (mmDisplay.value.scroll_speed || 28) * dt
      if (el.scrollTop + el.clientHeight >= el.scrollHeight - 2) {
        el.scrollTop = 0
      }
    }
    mmLastTs = ts
    mmRaf = requestAnimationFrame(stepMmScroll)
  } else {
    mmLastTs = 0
    mmRaf = 0
  }
}

watch(() => mmDisplay.value.auto_scroll, (on) => {
  if (on && !mmRaf) {
    mmLastTs = 0
    mmRaf = requestAnimationFrame(stepMmScroll)
  }
}, { immediate: true })

watch(() => mmDisplay.value.scroll_offset, (off) => {
  if (mmBodyRef.value && !mmDisplay.value.auto_scroll) {
    mmBodyRef.value.scrollTo({ top: Number(off || 0), behavior: 'smooth' })
  }
})
const animOn = computed(() => state.settings?.animations_enabled !== false)
const quietMode = computed(() => Boolean(state.settings?.asmr_quiet_mode))
const stickerBase = computed(() => state.theme_pack?.stickers_base_url || '')
const hasStickers = computed(() => Boolean(stickerBase.value && state.theme_pack?.has_stickers))
const isLightOverlay = computed(() => state.settings?.overlay_style === 'frosted_light')
const isPreviewBg = computed(() => new URLSearchParams(location.search).get('preview_bg') === '1')
const showGiftLayer = computed(() => !props.mode || props.mode === 'auto' || props.mode === 'gifts' || props.mode === 'alerts')
const showNoticeLayer = computed(() => !props.mode || props.mode === 'auto')
let offPanic: (() => void) | null = null
let offEmote: (() => void) | null = null
let offProp: (() => void) | null = null

const mascotCheerSignal = ref(0)
const mascotPetSignal = ref(0)
const mascotPropSignal = ref(0)
const mascotPropKind = ref('milktea')
const mascotBubbleText = ref('')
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
const showDockMascot = computed(() => {
  if (!state.settings?.overlay_mascot_enabled) return false
  if (props.mode && props.mode !== 'auto') return false
  if (effectiveView.value.startsWith('game:avatars') || effectiveView.value.startsWith('game:pet')) return false
  return true
})

const emotePops = ref<Array<{ id: string; key: string; user_name: string; text: string; emote_url: string }>>([])

// Raffle suspense rolling name
const rollingName = ref('')
let rollTimer: number | undefined

// Canvas particle bursts for gifts & raffle wins
const fxCanvas = ref<HTMLCanvasElement | null>(null)
const particles: Array<{ x: number; y: number; vx: number; vy: number; r: number; color: string; life: number }> = []
let fxRaf = 0

const atmCanvas = ref<HTMLCanvasElement | null>(null)
let atmRaf = 0

function startAtmLoop() {
  const c = atmCanvas.value
  if (!c) return
  const ctx = c.getContext('2d')
  if (!ctx) return
  const drops: Array<{ x: number; y: number; vx: number; vy: number; r: number; color: string; a: number }> = []
  const step = () => {
    const nw = window.innerWidth || 1280
    const nh = window.innerHeight || 720
    if (c.width !== nw || c.height !== nh) {
      c.width = nw
      c.height = nh
    }
    const W = c.width
    const H = c.height
    ctx.clearRect(0, 0, W, H)
    const eff = state.celebration?.atmosphere?.effect || 'off'
    const inten = state.celebration?.atmosphere?.intensity || 'medium'
    const cap = eff === 'off' ? 0 : (inten === 'high' ? 95 : inten === 'low' ? 30 : 58)
    const mult = quietMode.value ? 0.5 : 1.0
    while (drops.length < Math.round(cap * mult)) {
      const colors = eff === 'christmas_gold' ? ['#f3d08b', '#fde68a', '#ffffff'] : eff === 'birthday_confetti' ? ['#5cc8ff', '#f48fb1', '#f3d08b', '#a78bfa'] : eff === 'fireworks' ? ['#fbbf24', '#5cc8ff', '#f472b6', '#6ee7b7'] : ['#e0f2fe', '#9be4ff', '#ffffff']
      drops.push({
        x: Math.random() * W,
        y: eff === 'fireworks' ? H * (0.2 + Math.random() * 0.5) : -10 - Math.random() * H * 0.3,
        vx: eff === 'meteor' ? -6 - Math.random() * 4 : (Math.random() - 0.5) * 1.2,
        vy: eff === 'meteor' ? 6 + Math.random() * 4 : eff === 'fireworks' ? (Math.random() - 0.5) * 3 : 0.8 + Math.random() * 1.8,
        r: eff === 'birthday_confetti' ? 4 + Math.random() * 4 : 2 + Math.random() * 3,
        color: colors[Math.floor(Math.random() * colors.length)],
        a: 0.4 + Math.random() * 0.55,
      })
    }
    for (let i = drops.length - 1; i >= 0; i--) {
      const d = drops[i]
      d.x += d.vx * mult
      d.y += d.vy * mult
      ctx.globalAlpha = d.a
      ctx.fillStyle = d.color
      if (eff === 'meteor') {
        ctx.strokeStyle = d.color
        ctx.lineWidth = 2
        ctx.beginPath(); ctx.moveTo(d.x, d.y); ctx.lineTo(d.x + 28, d.y - 28); ctx.stroke()
      } else {
        ctx.beginPath(); ctx.arc(d.x, d.y, d.r, 0, Math.PI * 2); ctx.fill()
      }
      if (d.y > H + 20 || d.x < -40 || d.x > W + 40) drops.splice(i, 1)
    }
    ctx.globalAlpha = 1
    atmRaf = requestAnimationFrame(step)
  }
  atmRaf = requestAnimationFrame(step)
}

function burstParticles(count = 42) {
  if (!animOn.value) return
  const cv = fxCanvas.value
  if (!cv) return
  const colors = ['#5cc8ff', '#f3d08b', '#f48fb1', '#9be4ff', '#ffffff']
  const cx = cv.width / 2
  const cy = cv.height * 0.28
  for (let i = 0; i < count; i++) {
    const ang = Math.random() * Math.PI * 2
    const spd = 2.5 + Math.random() * 6.5
    particles.push({
      x: cx + (Math.random() - 0.5) * 140,
      y: cy + (Math.random() - 0.5) * 40,
      vx: Math.cos(ang) * spd,
      vy: Math.sin(ang) * spd - 2.2,
      r: 2.5 + Math.random() * 3.5,
      color: colors[i % colors.length],
      life: 55 + Math.floor(Math.random() * 30),
    })
  }
}

watch(
  () => state.raffle?.state,
  (st, prev) => {
    if (st === 'drawing') {
      if (rollTimer) window.clearInterval(rollTimer)
      const list = state.raffle?.participants_preview || []
      rollTimer = window.setInterval(() => {
        if (list.length) {
          rollingName.value = list[Math.floor(Math.random() * list.length)].display_name
        }
      }, 75)
    } else {
      if (rollTimer) { window.clearInterval(rollTimer); rollTimer = undefined }
      if (st === 'completed' && prev && prev !== 'completed') {
        burstParticles(56)
        if (state.settings?.sound_enabled && !quietMode.value) playChime(state.settings?.sound_volume ?? 0.6, 'win')
      }
    }
  },
)

const effectiveView = computed(() => {
  const m = props.mode || 'auto'
  if (m === 'game' && props.gameId) return `game:${props.gameId}`
  if (m !== 'auto') return m
  const pref = state.settings?.active_view || 'auto'
  if (pref !== 'auto') return pref
  if (['collecting', 'drawing', 'completed'].includes(state.raffle?.state)) return 'raffle'
  if (['active', 'ended'].includes(state.poll?.state)) return 'poll'
  if (state.scratch?.active) return 'scratch'
  if (state.review?.current) return 'review'
  if (state.marshmallow?.active_card) return 'marshmallow'
  if (state.quiz?.state === 'active' || state.quiz?.state === 'revealed') return 'game:quiz'
  if (state.draw?.results?.length || state.draw?.groups?.length) return 'draw'
  if (state.songs?.current_song || state.songs?.queue?.length) return 'songs'
  if (state.queue?.enabled && state.queue?.items?.length) return 'queue'
  return 'idle'
})

const gameUrl = computed(() => {
  if (!effectiveView.value.startsWith('game:')) return ''
  const gid = effectiveView.value.slice(5)
  const g = (state.games || []).find((x: any) => x.id === gid)
  const base = g?.url || `/games/${gid}/index.html`
  return `${base}?obs=1`
})

const raffleCountdown = computed(() => {
  const ends = state.raffle?.ends_at
  if (state.raffle?.state !== 'collecting' || !ends) return ''
  const sec = Math.max(0, Math.ceil((ends - nowTick.value) / 1000))
  return `${sec}s`
})

const pollCountdown = computed(() => {
  const ends = state.poll?.ends_at
  if (state.poll?.state !== 'active' || !ends) return ''
  const sec = Math.max(0, Math.ceil((ends - nowTick.value) / 1000))
  return `${sec}s`
})

const visibleChatFeed = computed(() => {
  const fadeSec = Number(state.settings?.chat_fade_sec || 0)
  if (!fadeSec || fadeSec <= 0) return chatFeed
  const cutoff = nowTick.value - fadeSec * 1000
  return chatFeed.filter((ev: any) => (ev._receivedAt || ev.occurred_at || nowTick.value) >= cutoff)
})

function wordSize(weight: number) {
  const words = state.impression?.words || []
  const maxW = Math.max(...words.map((w: any) => w.weight), 1)
  return `${Math.round(15 + (weight / maxW) * 20)}px`
}

function scColorClass(price?: number | null) {
  const p = price || 0
  if (p >= 500) return 'sc-crimson'
  if (p >= 100) return 'sc-gold'
  if (p >= 50) return 'sc-pink'
  return 'sc-blue'
}

function speakTts(text: string) {
  if (quietMode.value) return
  if (state.settings?.tts_enabled && 'speechSynthesis' in window) {
    try {
      if (window.speechSynthesis.pending) window.speechSynthesis.cancel()
      const utt = new SpeechSynthesisUtterance(text)
      utt.lang = 'zh-CN'
      utt.volume = state.settings?.sound_volume ?? 0.6
      window.speechSynthesis.speak(utt)
    } catch {}
  }
}

function nextGift() {
  if (activeGift.value || !pendingGifts.length) return
  const trig = pendingGifts.shift()!
  activeGift.value = trig
  if (state.settings?.sound_enabled && !quietMode.value) {
    if (trig.audio_file) {
      const audio = new Audio(`/media/${trig.audio_file}`)
      audio.volume = state.settings?.sound_volume ?? 0.6
      audio.play().catch(() => playChime(state.settings?.sound_volume ?? 0.6, 'gift'))
    } else {
      playChime(state.settings?.sound_volume ?? 0.6, 'gift')
    }
  }
  burstParticles(36)
  speakTts(trig.text)
  giftTimer = window.setTimeout(() => {
    activeGift.value = null
    nextGift()
  }, trig.duration_ms || 3500)
}

function nextNotice() {
  if (activeNotice.value || !pendingNotices.length) return
  const n = pendingNotices.shift()!
  activeNotice.value = n
  speakTts(n.text)
  noticeTimer = window.setTimeout(() => {
    activeNotice.value = null
    nextNotice()
  }, 3200)
}

onMounted(() => {
  document.body.classList.add('overlay-body')
  tickTimer = window.setInterval(() => { nowTick.value = Date.now() }, 500)
  const cv = fxCanvas.value
  if (cv) {
    const syncSize = () => { cv.width = window.innerWidth; cv.height = window.innerHeight }
    syncSize()
    const stepFx = () => {
      if (!document.hidden && particles.length) {
        const ctx = cv.getContext('2d')
        if (ctx) {
          ctx.clearRect(0, 0, cv.width, cv.height)
          for (let i = particles.length - 1; i >= 0; i--) {
            const p = particles[i]
            p.vy += 0.14
            p.x += p.vx
            p.y += p.vy
            p.life -= 1
            if (p.life <= 0) { particles.splice(i, 1); continue }
            ctx.globalAlpha = Math.min(1, p.life / 24)
            ctx.fillStyle = p.color
            ctx.beginPath()
            ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2)
            ctx.fill()
          }
        }
      }
      fxRaf = requestAnimationFrame(stepFx)
    }
    fxRaf = requestAnimationFrame(stepFx)
  }
  offGift = onGiftTrigger((trig) => {
    mascotCheerSignal.value++
    if (!showGiftLayer.value) return
    pendingGifts.push(trig)
    if (pendingGifts.length > 12) pendingGifts.shift()
    nextGift()
  })
  offEmote = onEmotePop((pop) => {
    if (pop.key === 'hug' || pop.key === 'love') mascotPetSignal.value++
    emotePops.value.push(pop)
    if (emotePops.value.length > 4) emotePops.value.shift()
    window.setTimeout(() => {
      emotePops.value = emotePops.value.filter((x) => x.id !== pop.id)
    }, 2800)
  })
  offProp = onMascotProp((prop) => {
    mascotPropKind.value = prop.kind
    mascotBubbleText.value = prop.text
    mascotPropSignal.value++
  })
  ensureBeatLoop(state.settings?.audio_beat_enabled !== false)
  offNotice = onAnnouncerNotice((n) => {
    if (!showNoticeLayer.value) return
    pendingNotices.push(n)
    if (pendingNotices.length > 8) pendingNotices.shift()
    nextNotice()
  })
  offFeedback = onActionFeedback((fb) => {
    if (!showNoticeLayer.value) return
    liveFeedback.value = fb.text
    if (fbTimer) window.clearTimeout(fbTimer)
    fbTimer = window.setTimeout(() => { liveFeedback.value = '' }, 2200)
  })
  offPanic = onPanicClear(() => {
    if (giftTimer) { window.clearTimeout(giftTimer); giftTimer = undefined }
    activeGift.value = null
    pendingGifts.length = 0
    activeNotice.value = null
    pendingNotices.length = 0
    liveFeedback.value = ''
  })
  if (props.mode === 'atmosphere') startAtmLoop()
})

onUnmounted(() => {
  if (atmRaf) cancelAnimationFrame(atmRaf)
  document.body.classList.remove('overlay-body')
  if (offGift) offGift()
  if (offEmote) offEmote()
  if (offProp) offProp()
  if (offNotice) offNotice()
  if (offFeedback) offFeedback()
  if (offPanic) offPanic()
  if (giftTimer) window.clearTimeout(giftTimer)
  if (noticeTimer) window.clearTimeout(noticeTimer)
  if (fbTimer) window.clearTimeout(fbTimer)
  if (tickTimer) window.clearInterval(tickTimer)
  if (rollTimer) window.clearInterval(rollTimer)
  if (fxRaf) cancelAnimationFrame(fxRaf)
})
</script>

<template>
  <!-- Panic Safe Mode: immediately blanks all viewer content on OBS -->
  <div v-if="state.panic_active" class="overlay-root" />

  <!-- Fleet Lounge Stage (/overlay/fleet) -->
  <div v-else-if="mode === 'fleet'" class="overlay-root" :class="{ 'preview-studio-bg': isPreviewBg }" :style="realmStyle">
    <div v-if="isPreviewBg" class="preview-live-badge">LIVE · 大航海观众席</div>
    <FleetGameStage :fleet="state.fleet" :preview-bg="isPreviewBg" :concert-mode="Boolean(state.songs?.current_song)" />
  </div>

  <!-- Archived 3D VRM Mascot Notice (/overlay/mascot) -->
  <div v-else-if="mode === 'mascot'" class="overlay-root" :class="{ 'preview-studio-bg': isPreviewBg }" :style="realmStyle">
    <div class="ov-card" style="max-width:460px;text-align:center;">
      <div class="ov-pill" style="margin-bottom:8px;">已升级为大航海观众席</div>
      <div class="ov-sub">请使用全新底部专属观演席独立源：<code>/overlay/fleet</code></div>
    </div>
  </div>

  <!-- Dedicated VUP Danmaku + SuperChat Stream Overlay (/overlay/chat) -->
  <div v-else-if="mode === 'chat'" class="chat-overlay" :class="{ 'light-ov': isLightOverlay, 'quiet-mode': quietMode, 'preview-studio-bg': isPreviewBg, 'hype-fever-frame': state.hype?.fever }" :style="{ fontSize: (state.settings?.chat_font_size || 16) + 'px' }">
    <div v-if="state.settings?.chat_show_sc_bar !== false && scFeed.length" class="sc-bar">
      <div v-for="sc in scFeed.slice(-4)" :key="sc.event_id" class="sc-pill" :class="scColorClass(sc.payload?.price_cny)">
        <strong>{{ sc.user.display_name }}</strong>
        <span v-if="sc.payload?.price_cny">￥{{ sc.payload.price_cny }}</span>
      </div>
    </div>

    <div class="chat-stream">
      <div v-for="ev in visibleChatFeed" :key="ev.event_id" class="chat-row" :class="[`ev-${ev.type}`, ev.type === 'super_chat' ? scColorClass(ev.payload.price_cny) : '']">
        <template v-if="ev.type === 'danmaku'">
          <span v-if="ev.user.guard_level" class="g-badge">⚓{{ ev.user.guard_level === 1 ? '总督' : ev.user.guard_level === 2 ? '提督' : '舰长' }}</span>
          <span v-if="state.settings?.chat_show_medals !== false && ev.user.medal_level" class="m-badge">
            {{ ev.user.medal_name || '粉丝' }} {{ ev.user.medal_level }}
          </span>
          <span class="c-user">{{ ev.user.display_name }}：</span>
          <span class="c-msg">{{ ev.payload.text }}</span>
        </template>
        <template v-else-if="ev.type === 'gift'">
          <div class="c-card gift">
            🎁 <strong>{{ ev.user.display_name }}</strong> 投喂了 {{ ev.payload.gift_name }} ×{{ ev.payload.gift_count || 1 }}
          </div>
        </template>
        <template v-else-if="ev.type === 'guard'">
          <div class="c-card guard">
            ⚓ 恭喜 <strong>{{ ev.user.display_name }}</strong> 开通大航海！
          </div>
        </template>
        <template v-else-if="ev.type === 'super_chat'">
          <div class="sc-head">
            <strong>✨ {{ ev.user.display_name }}</strong>
            <span v-if="ev.payload.price_cny">￥{{ ev.payload.price_cny }}</span>
          </div>
          <div>{{ ev.payload.super_chat_text }}</div>
        </template>
      </div>
    </div>
  </div>

  <!-- Atmosphere Particle Layer (/overlay/atmosphere) -->
  <div v-else-if="mode === 'atmosphere'" class="overlay-root">
    <canvas ref="atmCanvas" style="position:fixed;inset:0;width:100vw;height:100vh;pointer-events:none;" />
  </div>

  <!-- Preserved Flower Shadowbox (/overlay/floral) -->
  <div v-else-if="mode === 'floral'" class="overlay-root" style="padding:0;">
    <iframe src="/games/floral/index.html?obs=1" style="width:100vw;height:100vh;border:0;background:transparent;" allowtransparency="true" />
  </div>

  <!-- Celebration Stage (/overlay/celebration) -->
  <div v-else-if="mode === 'celebration'" class="overlay-root" :class="[`ov-pos-${overlayPosition}`, { 'light-ov': isLightOverlay, 'preview-studio-bg': isPreviewBg }]" :style="{ '--ov-card-w': overlayCardWidth + 'px' }">
    <CelebrationStage
      :celebration="state.celebration"
      :list-limit="overlayListLimit"
      :has-stickers="hasStickers"
      :sticker-base="stickerBase"
      :stickers="state.stickers"
      :anim-on="animOn"
    />
  </div>

  <!-- ASMR Sanctuary Status Pill (/overlay/asmr) -->
  <div v-else-if="mode === 'asmr'" class="overlay-root" :class="{ 'preview-studio-bg': isPreviewBg }" :style="realmStyle">
    <div v-if="isPreviewBg" class="preview-live-badge">LIVE · 深夜助眠状态签</div>
    <div class="ov-card" style="min-width:480px;max-width:580px;background:rgba(8,12,26,0.78);border:1px solid rgba(155,228,255,0.28);box-shadow:0 12px 36px rgba(92,200,255,0.12);">
      <div class="ov-head" style="justify-content:space-between;">
        <span class="ov-pill" style="background:rgba(92,200,255,0.14);color:#9be4ff;">🎧 {{ state.widgets?.asmr?.mic_label || '双耳收音中' }}</span>
        <span class="ov-timer" style="font-size:12px;color:#94a3b8;">发「点单 触发音」排麦</span>
      </div>
      <div style="font-size:24px;font-weight:800;color:#e2e8f0;margin:8px 0 4px;">
        当前触发音：{{ state.widgets?.asmr?.current_trigger || '温柔轻语' }}
      </div>
      <div style="font-size:13px;color:#93aed3;">{{ state.widgets?.asmr?.mood_note || '调低亮度 · 安心入睡 ✨' }}</div>
      <div v-if="(state.widgets?.asmr?.queue || []).length > 0" style="margin-top:10px;padding-top:8px;border-top:1px solid rgba(255,255,255,0.08);font-size:12.5px;color:#cbd5e1;">
        下一位点单：<strong style="color:#fde68a;">{{ state.widgets.asmr.queue[0].user_name }}</strong> · {{ state.widgets.asmr.queue[0].trigger }}
      </div>
    </div>
  </div>

  <!-- Goal Progress Bar Widget (/overlay/goal) -->
  <div v-else-if="mode === 'goal'" class="overlay-root" :class="{ 'light-ov': isLightOverlay, 'preview-studio-bg': isPreviewBg }" :style="realmStyle">
    <div v-if="isPreviewBg" class="preview-live-badge">LIVE · 阶梯目标进度条</div>
    <div class="ov-card" style="min-width:520px;">
      <div class="ov-head">
        <span class="ov-pill">🎯 {{ state.widgets?.goal?.title || '直播目标' }}</span>
        <span class="ov-timer tabular">{{ state.widgets?.goal?.current || 0 }} / {{ state.widgets?.goal?.target || 30 }} {{ state.widgets?.goal?.unit || '' }}</span>
      </div>
      <div style="height:14px;border-radius:999px;background:rgba(255,255,255,0.12);overflow:hidden;margin:8px 0;">
        <div :style="{ width: Math.min(100, Math.round(((state.widgets?.goal?.current || 0) / Math.max(1, state.widgets?.goal?.target || 1)) * 100)) + '%', height: '100%', borderRadius: '999px', background: 'linear-gradient(90deg, var(--accent, #5CC8FF), var(--accent-alt, #8B8BFF))', transition: 'width 0.35s ease' }" />
      </div>
      <div v-if="(state.widgets?.goal?.milestones || []).length > 0" style="display:flex;gap:8px;flex-wrap:wrap;margin-top:8px;">
        <span
          v-for="m in state.widgets.goal.milestones"
          :key="m.target"
          style="font-size:11.5px;padding:3px 10px;border-radius:999px;border:1px solid rgba(155,228,255,0.28);"
          :style="(state.widgets?.goal?.current || 0) >= m.target ? 'background:rgba(92,200,255,0.22);color:#9be4ff;font-weight:700;' : 'background:rgba(255,255,255,0.05);color:#94a3b8;'"
        >
          {{ (state.widgets?.goal?.current || 0) >= m.target ? '✓ ' : '' }}{{ m.label }}
        </span>
      </div>
      <div v-else-if="state.widgets?.goal?.milestone_text" class="ov-sub">{{ state.widgets.goal.milestone_text }}</div>
    </div>
  </div>

  <!-- Timer / BRB / Pomodoro Widget (/overlay/timer) -->
  <div v-else-if="mode === 'timer'" class="overlay-root" :class="{ 'light-ov': isLightOverlay }">
    <div class="ov-card" style="min-width:360px;text-align:center;">
      <div class="ov-head" style="justify-content:center;">
        <span class="ov-pill">⏱️ {{ state.widgets?.timer?.title || '倒计时' }}</span>
      </div>
      <div class="tabular" :style="{ fontSize: (state.widgets?.timer?.remaining_sec <= 10 && state.widgets?.timer?.running) ? '72px' : '52px', fontWeight: 900, letterSpacing: '2px', margin: '4px 0', color: (state.widgets?.timer?.remaining_sec <= 10 && state.widgets?.timer?.running) ? '#fde68a' : '' }">
        {{ state.widgets?.timer?.reached_zero ? '00:00' : `${String(Math.floor((state.widgets?.timer?.remaining_sec || 0) / 60)).padStart(2, '0')}:${String((state.widgets?.timer?.remaining_sec || 0) % 60).padStart(2, '0')}` }}
      </div>
      <div v-if="state.widgets?.timer?.reached_zero" style="font-size:18px;font-weight:900;color:#fde68a;">🎆 {{ state.widgets?.timer?.celebration_text }}</div>
      <div v-else-if="state.widgets?.timer?.subtitle" class="ov-sub">{{ state.widgets.timer.subtitle }}</div>
    </div>
  </div>

  <!-- Main Stage Overlay (/overlay and per-widget overlays) -->
  <div v-else class="overlay-root" :class="[`ov-pos-${overlayPosition}`, { 'no-anim': !animOn, 'light-ov': isLightOverlay, 'quiet-mode': quietMode, 'preview-studio-bg': isPreviewBg, 'hype-fever-frame': state.hype?.fever }]" :style="{ ...realmStyle, transform: `scale(${scale})`, transformOrigin: 'center center', '--ov-card-w': overlayCardWidth + 'px' }">
    <div v-if="isPreviewBg" class="preview-live-badge">LIVE · OBS 1920×1080 透明叠加预览</div>
    <canvas ref="fxCanvas" class="fx-canvas" />

    <!-- Safe-Edge Keyword Emote Pops -->
    <div class="emote-pop-rack" aria-hidden="true">
      <div v-for="ep in emotePops" :key="ep.id" class="emote-pop-bubble liquid-glass">
        <img v-if="ep.emote_url" :src="ep.emote_url" class="emote-pop-img" alt="" />
        <StudioIcon v-else name="celebration" :size="24" />
        <div class="emote-pop-txt">
          <strong>{{ ep.user_name }}</strong>
          <span>{{ ep.text }}</span>
        </div>
      </div>
    </div>

    <!-- Full-Screen 3D-to-2D Gift / SC / Guard Cinema Layer -->
    <VfxCinemaStage
      :trigger="showGiftLayer ? activeGift : null"
      :anim-on="animOn"
      :quiet-mode="quietMode"
      :sound-volume="state.settings?.sound_volume ?? 0.6"
      :render-tier="state.settings?.render_tier || 'balanced'"
    />

    <!-- Check-in / Welcome / Command Help Toast Layer -->
    <transition name="pop">
      <div v-if="showNoticeLayer && activeNotice && mode !== 'gifts'" class="notice-pill">
        {{ activeNotice.text }}
      </div>
    </transition>

    <!-- Instant Danmaku Participation Feedback Pill -->
    <transition name="pop">
      <div v-if="showNoticeLayer && liveFeedback && !activeNotice && mode !== 'gifts'" class="feedback-pill">
        {{ liveFeedback }}
      </div>
    </transition>

    <template v-if="mode !== 'gifts' && mode !== 'alerts'">
      <!-- ASMR Sanctuary inside Main Overlay -->
      <div v-if="effectiveView === 'asmr'" class="ov-card" style="min-width:480px;max-width:580px;background:rgba(8,12,26,0.78);border:1px solid rgba(155,228,255,0.28);box-shadow:0 12px 36px rgba(92,200,255,0.12);">
        <div class="ov-head" style="justify-content:space-between;">
          <span class="ov-pill" style="background:rgba(92,200,255,0.14);color:#9be4ff;">🎧 {{ state.widgets?.asmr?.mic_label || '双耳收音中' }}</span>
          <span class="ov-timer" style="font-size:12px;color:#94a3b8;">发「点单 触发音」排麦</span>
        </div>
        <div style="font-size:24px;font-weight:800;color:#e2e8f0;margin:8px 0 4px;">
          当前触发音：{{ state.widgets?.asmr?.current_trigger || '温柔轻语' }}
        </div>
        <div style="font-size:13px;color:#93aed3;">{{ state.widgets?.asmr?.mood_note || '调低亮度 · 安心入睡 ✨' }}</div>
      </div>

      <!-- Fleet Lounge inside Main Overlay -->
      <FleetGameStage v-else-if="effectiveView === 'fleet'" :fleet="state.fleet" :preview-bg="isPreviewBg" :concert-mode="Boolean(state.songs?.current_song)" />

      <!-- Celebration Stage inside Main Overlay -->
      <CelebrationStage
        v-else-if="effectiveView === 'celebration'"
        :celebration="state.celebration"
        :list-limit="overlayListLimit"
        :has-stickers="hasStickers"
        :sticker-base="stickerBase"
        :stickers="state.stickers"
        :anim-on="animOn"
      />

      <!-- Raffle -->
      <div v-else-if="effectiveView === 'raffle' && state.raffle?.state !== 'idle'" class="ov-card">
        <div class="ov-head">
          <span class="ov-pill">🎁 {{ state.raffle.config?.title || '弹幕抽奖' }}</span>
          <span v-if="raffleCountdown" class="ov-timer tabular">{{ raffleCountdown }}</span>
        </div>
        <div v-if="state.raffle.state === 'collecting'" class="ov-big">
          发送「<span class="accent">{{ state.raffle.config?.keyword }}</span>」参与抽奖！
        </div>
        <div v-else-if="state.raffle.state === 'drawing'" class="ov-big">
          正在开奖中… <span v-if="rollingName" class="accent">{{ rollingName }}</span>
        </div>
        <div v-else-if="state.raffle.state === 'completed'" class="ov-winners">
          <div class="ov-sub">恭喜中奖！</div>
          <div class="ov-winner-list">
            <span v-for="(w, i) in state.raffle.winners" :key="i" class="ov-winner-chip">
              🎉 {{ w.display_name }}
            </span>
          </div>
        </div>
        <div v-if="state.raffle.state !== 'completed'" class="ov-sub tabular">当前已有 {{ state.raffle.participant_count }} 人参与</div>
      </div>

      <!-- ScratchCard (/overlay/scratch) -->
      <ScratchCardStage
        v-else-if="effectiveView === 'scratch'"
        :scratch="state.scratch"
        :anim-on="animOn"
      />

      <!-- SwipeReview (/overlay/review) -->
      <SwipeReviewStage
        v-else-if="effectiveView === 'review'"
        :review="state.review"
      />

      <!-- Song Request Widget (/overlay/songs & /overlay/stage) -->
      <template v-else-if="effectiveView === 'songs' || effectiveView === 'stage'">
        <FluidAuroraBg
          v-if="state.settings?.fluid_bg_enabled !== false"
          :energy="beatState.energy"
          :fever="Boolean(state.hype?.fever)"
          :render-tier="state.settings?.render_tier || 'balanced'"
        />
        <div class="anime-card border-beam" style="min-width:480px; text-align:left; position:relative; z-index:4;">
          <div class="ov-head" style="justify-content:space-between;">
            <span class="anime-pill"><StudioIcon name="songs" :size="16" /> 歌回点歌单</span>
            <span class="ov-timer tabular">待唱 {{ state.songs?.queue?.length || 0 }}</span>
          </div>
          <div v-if="state.songs?.current_song" class="vinyl-now-row">
            <div class="vinyl-disc" />
            <div style="min-width:0; flex:1;">
              <div class="muted" style="font-size:12px; display:flex; align-items:center; gap:6px;">
                <span class="eq-bars" aria-hidden="true"><i/><i/><i/><i/></span> NOW PLAYING
              </div>
              <div style="font-size:21px; font-weight:900; margin-top:2px;">{{ state.songs.current_song.title }}</div>
              <div class="ov-qnote">点歌：{{ state.songs.current_song.requester }}</div>
              <div v-if="state.settings?.audio_beat_enabled !== false" class="beat-spectrum" aria-hidden="true">
                <i v-for="(b, idx) in beatState.bars" :key="idx" :style="{ height: Math.max(4, Math.round(b * 22)) + 'px' }" />
              </div>
            </div>
            <img v-if="hasStickers && state.stickers?.includes('10.png')" :src="`${stickerBase}/10.png`" style="width:52px;height:52px;object-fit:contain;" alt="" />
          </div>
          <div v-if="state.songs?.queue?.length" class="ov-queue" style="margin-top:10px;">
            <div v-for="s in state.songs.queue.slice(0, overlayListLimit)" :key="s.id" class="ov-qrow">
              <strong>{{ s.priority ? '⚓' : '#' + s.index }}</strong> {{ s.title }}
              <span class="ov-qnote">· {{ s.requester }}</span>
            </div>
          </div>
          <div class="ov-sub" style="text-align:center;">发送「{{ state.songs?.config?.keyword || '点歌' }} 歌名」点歌</div>
        </div>
      </template>

      <!-- Streamer Impression Word Cloud (/overlay/wordcloud) -->
      <div v-else-if="effectiveView === 'wordcloud'" class="ov-card" style="max-width:740px;">
        <div class="ov-head">
          <span class="ov-pill">☁️ 今日主播印象 · 发「印象 词」贴标签</span>
        </div>
        <div v-if="!(state.impression?.words || []).length" class="ov-sub">发弹幕「印象 声音超甜」一起生成印象词云吧 ✨</div>
        <div v-else class="ov-cloud">
          <span
            v-for="w in state.impression.words.slice(0, 24)"
            :key="w.text"
            class="ov-word"
            :class="{ explicit: w.explicit }"
            :style="{ fontSize: wordSize(w.weight) }"
          >
            {{ w.explicit ? '✨' : '' }}{{ w.text }}
          </span>
        </div>
      </div>

      <!-- Poll -->
      <div v-else-if="effectiveView === 'poll' && state.poll?.options?.length" class="ov-card" style="min-width:460px;">
        <div class="ov-head">
          <span class="ov-pill">📊 {{ state.poll.question }}</span>
          <span v-if="pollCountdown" class="ov-timer tabular">{{ pollCountdown }}</span>
          <span class="ov-timer tabular">{{ state.poll.total_votes }} 票</span>
        </div>
        <div class="ov-poll-list">
          <div v-for="o in state.poll.options" :key="o.index" class="ov-poll-row">
            <div class="ov-poll-meta tabular">
              <span><strong>{{ o.index }}.</strong> {{ o.label }}</span>
              <span>{{ o.percent }}%（{{ o.count }}）</span>
            </div>
            <div class="ov-track">
              <div class="ov-fill" :class="{ lead: o.is_leading }" :style="{ width: o.percent + '%' }" />
            </div>
          </div>
        </div>
        <div class="ov-sub">发送数字 1–{{ state.poll.options.length }} 投票</div>
      </div>

      <!-- Marshmallow Q&A Card (/overlay/marshmallow) -->
      <div
        v-else-if="effectiveView === 'marshmallow' && state.marshmallow?.active_card"
        class="anime-card border-beam"
        :style="mmDisplay.fill_viewport ? 'width:94vw; max-width:94vw; max-height:92vh;' : ''"
      >
        <div class="ov-head">
          <span class="anime-pill"><AnimeIcon name="marshmallow" :size="16" /> 观众棉花糖 · 来自 {{ state.marshmallow.active_card.user_name }}</span>
          <span class="ov-timer tabular">{{ (state.marshmallow.active_card.text || '').length }} 字</span>
        </div>
        <transition name="stamp-slam">
          <div v-if="state.marshmallow?.active_stamp" :key="state.marshmallow.active_stamp.at" class="mm-live-stamp" :class="`stamp-${state.marshmallow.active_stamp.style || 'pink'}`">
            <img v-if="state.marshmallow.active_stamp.emote_url" :src="state.marshmallow.active_stamp.emote_url" class="mm-stamp-emote" alt="" />
            <span>{{ state.marshmallow.active_stamp.label }}</span>
          </div>
        </transition>
        <div
          ref="mmBodyRef"
          :style="{
            fontSize: (mmDisplay.font_size || 22) + 'px',
            fontWeight: 700,
            lineHeight: 1.65,
            margin: '10px 0 4px',
            whiteSpace: 'pre-wrap',
            wordBreak: 'break-word',
            maxHeight: mmDisplay.fill_viewport ? '76vh' : '58vh',
            overflowY: 'auto',
            paddingRight: '6px',
          }"
        >
          {{ state.marshmallow.active_card.text }}
        </div>
      </div>

      <!-- Random Draw -->
      <div v-else-if="effectiveView === 'draw' && (state.draw?.results?.length || state.draw?.groups?.length)" class="anime-card border-beam">
        <div class="ov-head">
          <span class="anime-pill"><StudioIcon name="draw" :size="16" /> {{ state.draw.title }}</span>
        </div>
        <div v-if="state.draw.results?.length" class="draw-wheel-stage">
          <SpinWheelStage
            :items="state.draw.last_items?.length ? state.draw.last_items : state.draw.results"
            :winner="state.draw.results[0]"
            :updated-at="state.draw.updated_at"
          />
          <div class="ov-winner-list">
            <span v-for="(r, i) in state.draw.results" :key="i" class="ov-winner-chip holo-foil">{{ r }}</span>
          </div>
        </div>
        <div v-else class="ov-groups">
          <div v-for="(g, i) in state.draw.groups" :key="i" class="ov-group">
            <strong>第 {{ Number(i) + 1 }} 组</strong>：{{ g.join('、') }}
          </div>
        </div>
      </div>

      <!-- Queue -->
      <div v-else-if="effectiveView === 'queue' && state.queue?.items?.length" class="ov-card" style="min-width:360px;">
        <div class="ov-head">
          <span class="ov-pill">📋 弹幕排队中（{{ state.queue.total }}）</span>
        </div>
        <div class="ov-queue">
          <div v-for="it in state.queue.items.slice(0, overlayListLimit)" :key="it.index" class="ov-qrow">
            <strong>#{{ it.index }}</strong> {{ it.display_name }}
            <span v-if="it.note" class="ov-qnote">· {{ it.note }}</span>
          </div>
        </div>
        <div class="ov-sub">发送「{{ state.queue.keyword }}」加入排队</div>
      </div>

      <!-- Embedded Game Plugin -->
      <iframe
        v-else-if="effectiveView.startsWith('game:')"
        :src="gameUrl"
        :class="effectiveView === 'game:avatars' ? 'ov-avatars-bar' : 'ov-game-frame'"
        :style="overlayGameFill === 'full' ? 'width:98vw;height:96vh;' : overlayGameFill === 'wide' ? 'width:min(96vw,1200px);height:min(88vh,740px);' : ''"
        title="互动小游戏"
      />

      <!-- Idle tiny hint -->
      <div v-else-if="effectiveView === 'idle' && state.settings?.overlay_idle_banner" class="ov-idle">
        {{ state.settings.overlay_idle_banner }}
      </div>
    </template>
  </div>
</template>

<style scoped>
.overlay-root {
  position: fixed;
  inset: 0;
  background: transparent;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  pointer-events: none;
  padding: 24px;
}
.fx-canvas {
  position: fixed;
  inset: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
  z-index: 60;
}
.ov-card {
  max-width: 820px;
  padding: 22px 28px;
  border-radius: 22px;
  background: rgba(9, 16, 36, 0.82);
  backdrop-filter: blur(18px);
  -webkit-backdrop-filter: blur(18px);
  color: #f3f8ff;
  border: 1.5px solid rgba(122, 214, 255, 0.42);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.14), 0 18px 42px rgba(4, 9, 24, 0.55);
  text-align: center;
}
.light-ov .ov-card {
  background: rgba(248, 252, 255, 0.88);
  color: #162a4c;
  border-color: rgba(59, 167, 240, 0.55);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.85), 0 14px 32px rgba(22, 42, 76, 0.18);
}
.ov-head {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  margin-bottom: 12px;
}
.ov-pill {
  padding: 5px 14px;
  border-radius: 999px;
  font-size: 15px;
  font-weight: 800;
  background: linear-gradient(90deg, rgba(92, 200, 255, 0.22), rgba(243, 208, 139, 0.18));
  border: 1px solid rgba(155, 228, 255, 0.45);
  color: #f3f8ff;
}
.light-ov .ov-pill {
  background: linear-gradient(90deg, #e7f5ff, #ffeaf1);
  color: #162a4c;
}
.ov-timer {
  padding: 5px 12px;
  border-radius: 999px;
  background: rgba(243, 208, 139, 0.18);
  border: 1px solid rgba(243, 208, 139, 0.45);
  color: #fbe2b9;
  font-size: 14px;
  font-weight: 800;
}
.light-ov .ov-timer {
  background: #162a4c;
  color: #fbe2b9;
}
.ov-big { font-size: 27px; font-weight: 900; margin: 6px 0; }
.accent { color: #9be4ff; }
.light-ov .accent { color: #d64e7a; }
.ov-sub { font-size: 14px; font-weight: 700; color: #9fc0e8; margin-top: 8px; }
.light-ov .ov-sub { color: #36527d; }
.ov-winner-list { display: flex; flex-wrap: wrap; justify-content: center; gap: 10px; margin-top: 8px; }
.ov-winner-chip {
  padding: 10px 18px;
  border-radius: 14px;
  background: linear-gradient(135deg, rgba(243, 208, 139, 0.24), rgba(244, 143, 177, 0.22));
  border: 1.5px solid #f3d08b;
  color: #fff;
  font-size: 21px;
  font-weight: 900;
}
.light-ov .ov-winner-chip { color: #162a4c; background: linear-gradient(135deg, #fff5d9, #ffe4ee); }
.ov-song-now {
  display: flex; align-items: center; justify-content: center; gap: 8px;
  padding: 10px 14px; border-radius: 14px;
  background: linear-gradient(90deg, rgba(92, 200, 255, 0.16), rgba(243, 208, 139, 0.12));
  border: 1px solid rgba(155, 228, 255, 0.38); font-size: 17px;
}
.eq-bars { display: inline-flex; align-items: flex-end; gap: 2.5px; height: 15px; }
.eq-bars i {
  display: block; width: 3px; border-radius: 2px; background: #9be4ff;
  animation: eq 0.8s ease-in-out infinite alternate;
}
.eq-bars i:nth-child(2) { animation-delay: 0.2s; height: 12px; }
.eq-bars i:nth-child(3) { animation-delay: 0.4s; height: 7px; }
.eq-bars i:nth-child(4) { animation-delay: 0.1s; height: 14px; }
@keyframes eq { from { height: 4px; } to { height: 15px; } }
.ov-cloud { display: flex; flex-wrap: wrap; justify-content: center; align-items: center; gap: 10px; }
.ov-word {
  padding: 4px 14px; border-radius: 999px; font-weight: 800;
  background: rgba(92, 200, 255, 0.16); border: 1px solid rgba(155, 228, 255, 0.4); color: #e8f4ff;
}
.light-ov .ov-word { background: #eef7ff; color: #162a4c; }
.ov-word.explicit {
  background: linear-gradient(135deg, rgba(243, 208, 139, 0.26), rgba(244, 143, 177, 0.24));
  border-color: #f3d08b;
}
.ov-poll-list { display: flex; flex-direction: column; gap: 10px; text-align: left; }
.ov-poll-meta { display: flex; justify-content: space-between; font-size: 15.5px; font-weight: 800; margin-bottom: 4px; }
.ov-track { height: 16px; border-radius: 999px; background: rgba(255, 255, 255, 0.08); border: 1px solid rgba(145, 214, 255, 0.3); overflow: hidden; }
.light-ov .ov-track { background: #eef4fb; border-color: #162a4c; }
.ov-fill { height: 100%; background: linear-gradient(90deg, #5cc8ff, #9be4ff); transition: width 0.25s ease; }
.ov-fill.lead { background: linear-gradient(90deg, #f3d08b, #f48fb1); }
.ov-groups { display: flex; flex-direction: column; gap: 8px; font-size: 16px; text-align: left; }
.ov-queue { display: flex; flex-direction: column; gap: 6px; font-size: 16px; text-align: left; }
.ov-qnote { color: #9ab8df; font-size: 13.5px; }
.light-ov .ov-qnote { color: #4a6285; }
.ov-game-frame { width: 100%; max-width: 1060px; height: 610px; border: 0; background: transparent; }
.ov-idle {
  padding: 8px 18px; border-radius: 999px;
  background: rgba(22, 42, 76, 0.72); color: #fff;
  border: 2px solid rgba(122, 208, 255, 0.6);
  font-size: 15px; font-weight: 800;
}

.feedback-pill {
  position: fixed;
  bottom: 26px;
  padding: 6px 16px;
  border-radius: 999px;
  background: rgba(22, 42, 76, 0.88);
  color: #fff;
  border: 2px solid #7ad0ff;
  font-size: 14px;
  font-weight: 800;
  z-index: 44;
}

.notice-pill {
  position: fixed;
  bottom: 30px;
  padding: 10px 22px;
  border-radius: 999px;
  background: rgba(10, 16, 32, 0.88);
  backdrop-filter: blur(16px);
  -webkit-backdrop-filter: blur(16px);
  color: #f4f7ff;
  border: 1.5px solid rgba(155, 228, 255, 0.45);
  font-size: 16px;
  font-weight: 800;
  box-shadow: 0 10px 28px rgba(4, 8, 20, 0.55);
  z-index: 45;
}
.light-ov .notice-pill {
  background: rgba(250, 252, 255, 0.92);
  color: #0f172a;
  border-color: rgba(56, 189, 248, 0.5);
}

.gift-banner {
  position: fixed;
  top: 32px;
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 14px 22px;
  border-radius: 20px;
  background: rgba(10, 16, 32, 0.88);
  backdrop-filter: blur(16px);
  -webkit-backdrop-filter: blur(16px);
  color: #f4f7ff;
  border: 1.5px solid rgba(243, 208, 139, 0.55);
  box-shadow: 0 14px 36px rgba(4, 8, 20, 0.62);
  z-index: 50;
  max-width: 720px;
}
.light-ov .gift-banner {
  background: rgba(250, 252, 255, 0.94);
  color: #0f172a;
}
.fx-sakura { border-color: rgba(244, 143, 177, 0.65); }
.fx-spotlight { border-color: rgba(243, 208, 139, 0.75); }
.fx-bubble { border-color: rgba(92, 200, 255, 0.65); }
.gift-sticker, .gift-media { width: 76px; height: 76px; object-fit: contain; flex-shrink: 0; }
.gift-tag { font-size: 12px; font-weight: 900; color: #f3d08b; margin-bottom: 2px; }
.light-ov .gift-tag { color: #d64e7a; }
.gift-text { font-size: 20px; font-weight: 900; }
.ov-avatars-bar {
  position: fixed;
  left: 0;
  bottom: 0;
  width: 100vw;
  max-width: none;
  height: 240px;
  border: none;
  background: transparent;
  box-shadow: none;
}
.tree-art-img {
  mix-blend-mode: lighten;
  -webkit-mask-image: radial-gradient(ellipse 46% 48% at 50% 50%, #000 60%, transparent 95%);
  mask-image: radial-gradient(ellipse 46% 48% at 50% 50%, #000 60%, transparent 95%);
}

/* LAPLACE / OBH inspired Danmaku Stream Overlay */
.chat-overlay {
  position: fixed;
  inset: 0;
  padding: 14px;
  display: flex;
  flex-direction: column;
  justify-content: flex-end;
  pointer-events: none;
  background: transparent;
}
.sc-bar {
  display: flex; gap: 6px; flex-wrap: wrap; margin-bottom: auto; padding-bottom: 8px;
}
.sc-pill {
  padding: 4px 12px; border-radius: 999px; font-size: 13px; font-weight: 900;
  color: #fff; border: 2px solid #162a4c; display: inline-flex; gap: 6px;
}
.chat-stream {
  display: flex; flex-direction: column; gap: 7px; overflow: hidden;
}
.chat-row {
  align-self: flex-start;
  max-width: 96%;
  padding: 7px 14px;
  border-radius: 14px;
  background: rgba(9, 16, 36, 0.78);
  backdrop-filter: blur(12px);
  border: 1px solid rgba(145, 214, 255, 0.28);
  color: #f3f8ff;
  box-shadow: 0 6px 18px rgba(4, 9, 24, 0.36);
  line-height: 1.45;
  font-weight: 700;
}
.light-ov .chat-row {
  background: rgba(255, 255, 255, 0.9);
  border-color: rgba(22, 42, 76, 0.22);
  color: #162a4c;
}
.g-badge {
  display: inline-block; padding: 1px 7px; border-radius: 999px; margin-right: 5px;
  background: linear-gradient(90deg, #f3d08b, #f48fb1); color: #162a4c; font-weight: 900; font-size: 0.78em;
}
.m-badge {
  display: inline-block; padding: 1px 7px; border-radius: 999px; margin-right: 5px;
  background: rgba(92, 200, 255, 0.2); border: 1px solid rgba(155, 228, 255, 0.45); color: #9be4ff; font-size: 0.78em;
}
.light-ov .m-badge { background: #e6f4ff; color: #1d67b5; }
.c-user { color: #9be4ff; font-weight: 800; }
.light-ov .c-user { color: #22589c; }
.c-msg { color: #f4f9ff; word-break: break-word; }
.light-ov .c-msg { color: #162a4c; }
.c-card { padding: 4px 4px; font-weight: 800; }
.ev-gift { background: linear-gradient(90deg, rgba(244, 143, 177, 0.28), rgba(92, 200, 255, 0.22)); border-color: rgba(244, 143, 177, 0.6); }
.ev-guard { background: linear-gradient(90deg, rgba(243, 208, 139, 0.32), rgba(244, 143, 177, 0.25)); border-color: #f3d08b; }
.ev-super_chat { width: 100%; max-width: 440px; color: #fff; padding: 10px 14px; }
.sc-head { display: flex; justify-content: space-between; margin-bottom: 4px; font-size: 0.9em; opacity: 0.95; }
.sc-blue { background: linear-gradient(135deg, #2b86d9, #3ba7f0); }
.sc-pink { background: linear-gradient(135deg, #d84b7e, #f47ca0); }
.sc-gold { background: linear-gradient(135deg, #c9830b, #f5b942); color: #162a4c; }
.sc-crimson { background: linear-gradient(135deg, #b91c4b, #e11d48); }

.pop-enter-active, .pop-leave-active { transition: all 0.3s cubic-bezier(.22, 1, .36, 1); }
.pop-enter-from { opacity: 0; transform: translateY(-28px) scale(0.92); }
.pop-leave-to { opacity: 0; transform: translateY(-18px) scale(0.95); }
.no-anim * { animation: none !important; transition: none !important; }
.preview-studio-bg {
  background: radial-gradient(circle at 50% 35%, #1d2448 0%, #0d1226 65%, #070914 100%) !important;
}
.preview-live-badge {
  position: fixed;
  top: 16px;
  left: 18px;
  padding: 5px 14px;
  border-radius: 999px;
  background: rgba(15, 23, 42, 0.78);
  border: 1px solid rgba(92, 200, 255, 0.45);
  color: #9be4ff;
  font-size: 12px;
  font-weight: 800;
  z-index: 90;
}
.hype-fever-frame {
  box-shadow: inset 0 0 90px rgba(244, 114, 182, 0.24), inset 0 0 40px rgba(251, 191, 36, 0.22);
}
.emote-pop-rack {
  position: fixed; left: 26px; top: 82px; z-index: 55;
  display: flex; flex-direction: column; gap: 8px; pointer-events: none;
}
.emote-pop-bubble {
  display: flex; align-items: center; gap: 10px; padding: 8px 14px; border-radius: 16px; color: #fff;
  animation: pop-slide 280ms cubic-bezier(0.22, 1, 0.36, 1) both;
}
@keyframes pop-slide { from { opacity: 0; transform: translateX(-22px) scale(0.9); } to { opacity: 1; transform: translateX(0) scale(1); } }
.emote-pop-img { width: 42px; height: 42px; object-fit: contain; border-radius: 8px; }
.emote-pop-txt { display: flex; flex-direction: column; font-size: 12.5px; line-height: 1.3; }
.mm-live-stamp {
  position: absolute; right: 26px; top: 20px; z-index: 12;
  display: inline-flex; align-items: center; gap: 8px;
  padding: 8px 16px; border-radius: 14px;
  border: 3px solid #f472b6; color: #ffe4f2;
  background: rgba(190, 24, 93, 0.85);
  font-size: 20px; font-weight: 900; letter-spacing: 1px;
  transform: rotate(-8deg);
  box-shadow: 0 8px 24px rgba(219, 39, 119, 0.45);
}
.mm-live-stamp.stamp-gold { border-color: #fde68a; background: rgba(180, 83, 9, 0.88); color: #fef3c7; }
.mm-live-stamp.stamp-sky { border-color: #7dd3fc; background: rgba(3, 105, 161, 0.88); color: #e0f2fe; }
.mm-stamp-emote { width: 40px; height: 40px; object-fit: contain; border-radius: 8px; }
.vinyl-now-row {
  display: flex; align-items: center; gap: 16px; padding: 14px 16px; border-radius: 16px;
  background: linear-gradient(90deg, rgba(92, 200, 255, 0.16), rgba(244, 114, 182, 0.14));
  border: 1px solid rgba(155, 228, 255, 0.35);
}
.draw-wheel-stage { display: flex; align-items: center; justify-content: center; gap: 20px; padding: 8px 0; }
.beat-spectrum { display: flex; align-items: flex-end; gap: 3px; height: 24px; margin-top: 8px; }
.beat-spectrum i { display: block; width: 4px; border-radius: 999px; background: linear-gradient(180deg, #fde68a, #5cc8ff); transition: height 75ms ease; }
.draw-wheel-ring {
  width: 82px; height: 82px; border-radius: 50%;
  background: conic-gradient(#5cc8ff 0 60deg, #f472b6 60deg 120deg, #fde68a 120deg 180deg, #8b8bff 180deg 240deg, #34d399 240deg 300deg, #fb7185 300deg 360deg);
  display: flex; align-items: center; justify-content: center;
  box-shadow: 0 0 24px rgba(92, 200, 255, 0.45);
  animation: vinyl-spin 6s linear infinite;
}
.draw-wheel-core {
  width: 34px; height: 34px; border-radius: 50%; background: #0f172a;
  display: flex; align-items: center; justify-content: center; font-size: 16px;
}
</style>
