import { reactive, ref } from 'vue'

export interface LiveEvent {
  event_id: string
  room_id: string
  occurred_at: number
  type: string
  source: string
  user: {
    display_name: string
    platform_user_id?: string | null
    avatar_url?: string | null
    guard_level?: number | null
    medal_level?: number | null
    medal_name?: string | null
  }
  payload: {
    text?: string | null
    gift_id?: number | null
    gift_name?: string | null
    gift_count?: number | null
    paid?: boolean | null
    price_cny?: number | null
    super_chat_text?: string | null
    guard_level?: number | null
  }
}

export interface GiftTrigger {
  trigger_id: string
  rule_id: string
  rule_name: string
  effect: string
  display_mode?: 'fullscreen' | 'stage_center' | 'corner_combo'
  safe_center?: boolean
  text: string
  super_chat_text?: string
  guard_level?: number | null
  avatar_url?: string | null
  medal_name?: string | null
  medal_level?: number | null
  captain_serial?: number | null
  gift_name?: string | null
  count?: number
  price_cny?: number | null
  sticker?: string | null
  media_file?: string | null
  audio_file?: string | null
  duration_ms: number
  user_name: string
  event_type: string
  triggered_at: number
}

export interface AnnouncerNotice {
  id: string
  kind: 'checkin' | 'welcome' | 'follow'
  user_name: string
  text: string
  at: number
}

export interface GamePlugin {
  id: string
  manifest_id: string
  name: string
  version: string
  author: string
  description: string
  commands: string[]
  entry: string
  url: string
  builtin: boolean
}

export const state = reactive<Record<string, any>>({
  version: '13.0.0',
  panic_active: false,
  theme_pack: {
    id: 'default',
    name: '深海磨砂',
    labels: { fan_name: '小伙伴', fan_team: '弹幕联合队', host_name: '主播', venue_name: '弹幕游乐场', mascot_name: '陪伴小宠', idle_banner: '发送弹幕一起玩吧 ✨' },
    checkin_titles: ['新朋友', '常客', '老熟人', '铁粉', '资深陪伴'],
    stickers: [],
    stickers_base_url: '',
    vrm_url: '',
    emotes: [],
    emotes_base_url: '',
    emote_map: {},
  },
  theme_packs: [] as any[],
  settings: {
    theme: 'auto',
    ui_layout: 'workspace',
    mood_preset: 'auto_event',
    asmr_quiet_mode: false,
    color_mode: 'dark',
    overlay_style: 'celestial_dark',
    animations_enabled: true,
    sound_enabled: true,
    sound_volume: 0.6,
    tts_enabled: false,
    overlay_scale: 1.0,
    overlay_position: 'center',
    overlay_mascot_enabled: true,
    overlay_emote_pops: true,
    custom_vrm_file: '',
    render_tier: 'balanced',
    mascot_camera: 'full',
    mascot_lip_sync: false,
    mascot_vrm_list: [] as string[],
    audio_beat_enabled: true,
    fluid_bg_enabled: true,
    active_view: 'auto',
    active_game_id: 'claw',
    overlay_idle_banner: '发送弹幕一起玩吧 ✨',
    adapter: 'simulator',
    room_id: '',
    jlivertool_ws_url: 'ws://127.0.0.1:8081',
    chat_font_size: 16,
    chat_show_medals: true,
    chat_show_sc_bar: true,
    chat_fade_sec: 0,
    scene_preset: 'custom',
  },
  secret_flags: {
    has_bilibili_login: false,
    account_name: null,
    has_official_credentials: false,
    official_app_id: '',
  },
  connection: {
    source: 'simulator',
    state: 'disconnected',
    room_id: '',
    room_title: '',
    event_count: 0,
    capabilities: { has_stable_uid: true, has_gift_id: true, note: '' },
  },
  adapters: {},
  stats: { total_events: 0, dropped_duplicates: 0, ws_clients: 0, game_ws_clients: 0 },
  raffle: { state: 'idle', config: {}, participant_count: 0, participants_preview: [], winners: [], reroll_logs: [], history: [] },
  draw: { mode: 'pick', title: '随机抽签', last_items: [] as string[], results: [], groups: [], presets: [] },
  scratch: { active: false, title: '神秘星光刮刮乐', prize_text: '', prize_sub: '', grid_cols: 5, grid_rows: 4, cells: [] as boolean[], strokes: [] as any[], cleared_pct: 0, revealed: false, contributors: [] as string[], presets: [] as any[] },
  review: { title: '粉丝投稿 · 左右滑卡评鉴', left_label: '下次一定', right_label: '神作入库', current: null as any, queue: [] as any[], votes_left: 0, votes_right: 0, approved: [] as any[], passed_count: 0, last_swipe: null as any },
  poll: { state: 'idle', question: '', options: [], total_votes: 0, allow_change_vote: true },
  queue: { enabled: false, keyword: '排队', max_size: 50, total: 0, done_count: 0, items: [] },
  songs: { config: { enabled: false, keyword: '点歌', guard_priority: true }, current_song: null, queue: [], sung_count: 0, sung_history: [] },
  impression: { metrics: { danmaku_count: 0, active_viewers: 0, gift_count: 0, sc_count: 0, guard_count: 0, paid_revenue_cny: 0 }, words: [], top_companions: [] },
  checkin: { config: { checkin_enabled: true, checkin_keyword: '签到' }, total_users: 0, leaderboard: [], recent_notices: [] },
  marshmallow: { config: { enabled: true, keywords: ['提问', '棉花糖', '点单'] }, active_card: null, active_stamp: null, items: [], done_count: 0 },
  hype: { score: 0, fever: false, level: 'calm' },
  widgets: {
    goal: { enabled: true, title: '本月舰长目标', unit: '舰', current: 0, target: 30, auto_source: 'guard', milestone_text: '达成解锁特别企划 ✨', accent: '#5CC8FF' },
    timer: { mode: 'countdown', title: '即将开播', subtitle: '调试设备中，稍等片刻～', running: false, duration_sec: 300, remaining_sec: 300, pomo_phase: 'focus', focus_min: 25, break_min: 5, target_datetime: '', celebration_text: '🎄 零点时刻到！愿所有美好如期而至 ✨', reached_zero: false },
  },
  celebration: {
    atmosphere: { effect: 'off', intensity: 'medium' },
    stage_mode: 'tree',
    tree: { title: '圣诞许愿树', target: 12, ornaments: [], spotlight_id: null, miracle_triggered: false },
    giftbox: { title: '冬日神秘盲盒', pool: [], opening: false, last_reveal: null, history: [] },
    snowman: { title: '一起堆雪人', progress: 0, target: 20, stage: 0, contributors: [], last_action: '' },
    cake: { title: '生日许愿蛋糕', host_wish: '愿我们岁岁年年，常伴彼此 ✨', candles: [], blown_out: false, blown_at: 0 },
    certificate: { visible: true, recipient: '特别嘉宾', award_title: '年度最暖陪伴之星', message: '', date_str: '', issuer: '直播间全体' },
    wishes: [],
  },
  floral: { title: '冬日永生花画框', template_id: 'wreath', scale: 'single', frame_style: 'wood', grid_size: 16, sealed: false, total_cells: 0, planted_count: 0, contributor_count: 0, recent_plants: [] },
  session_report: { started_at: 0, duration_str: '00:00:00', highlights: [], guard_count: 0, sc_count: 0 },
  quiz: { state: 'idle', current_index: 0, total_questions: 0, question: '', hint: '', scoreboard: [] },
  gift_rules: [],
  recent_gift_triggers: [],
  games: [] as GamePlugin[],
  recent_events: [] as LiveEvent[],
  stickers: [] as string[],
  pet: { name: '陪伴小宠', level: 1, exp: 0, hunger: 82, mood: 88 },
})

export const wsConnected = ref(false)
export const toastMessage = ref('')
export const giftQueue = reactive<GiftTrigger[]>([])
export const chatFeed = reactive<LiveEvent[]>([])
export const scFeed = reactive<LiveEvent[]>([])

let toastTimer: number | undefined
export function showToast(msg: string) {
  toastMessage.value = msg
  if (toastTimer) window.clearTimeout(toastTimer)
  toastTimer = window.setTimeout(() => {
    toastMessage.value = ''
  }, 2600)
}

export async function api<T = any>(path: string, options: RequestInit = {}): Promise<T> {
  const res = await fetch(path, {
    headers: options.body instanceof FormData ? undefined : { 'Content-Type': 'application/json' },
    ...options,
  })
  const json = await res.json().catch(() => ({ ok: false, error: `HTTP ${res.status}` }))
  if (!res.ok || json.ok === false) {
    throw new Error(json.error || `请求失败 (${res.status})`)
  }
  return json.data as T
}

export function applySnapshot(data: any) {
  if (!data) return
  for (const key of Object.keys(data)) {
    state[key] = data[key]
  }
  if (!chatFeed.length && Array.isArray(data.recent_events)) {
    for (const ev of data.recent_events.slice(-30)) {
      if (['danmaku', 'gift', 'super_chat', 'guard'].includes(ev.type)) chatFeed.push(ev)
      if (ev.type === 'super_chat') scFeed.push(ev)
    }
  }
  applyThemeAttrs()
}

export function applyThemeAttrs() {
  if (document.body.classList.contains('overlay-body')) return
  document.documentElement.dataset.theme = state.theme_pack?.id || state.settings?.theme || 'default'
  document.documentElement.dataset.mode = state.settings?.color_mode || 'dark'
  document.documentElement.dataset.layout = state.settings?.ui_layout || 'workspace'
  const mp = state.settings?.mood_preset || 'auto_event'
  if (mp === 'auto_event') {
    const isWarm = state.settings?.active_view === 'celebration' && ['tree', 'giftbox', 'snowman'].includes(state.celebration?.stage_mode)
    document.documentElement.dataset.mood = isWarm ? 'warm_hearth' : 'winter_aqua'
  } else {
    document.documentElement.dataset.mood = mp
  }
}

export function copyText(text: string, okMsg = '已复制到剪贴板') {
  if (navigator.clipboard && window.isSecureContext) {
    navigator.clipboard.writeText(text).then(() => showToast(okMsg)).catch(() => fallbackCopy(text, okMsg))
  } else {
    fallbackCopy(text, okMsg)
  }
}

function fallbackCopy(text: string, okMsg: string) {
  const ta = document.createElement('textarea')
  ta.value = text
  ta.style.position = 'fixed'
  ta.style.opacity = '0'
  document.body.appendChild(ta)
  ta.select()
  document.execCommand('copy')
  ta.remove()
  showToast(okMsg)
}

let sharedAudioCtx: AudioContext | null = null
const chimeBuffers: Record<string, AudioBuffer> = {}

export function playChime(volume = 0.5, kind: 'gift' | 'win' | 'tick' = 'gift') {
  if (state.settings?.asmr_quiet_mode || state.settings?.sound_enabled === false) return
  try {
    const AudioCtx = window.AudioContext || (window as any).webkitAudioContext
    if (!AudioCtx) return
    if (!sharedAudioCtx || sharedAudioCtx.state === 'closed') {
      sharedAudioCtx = new AudioCtx()
    }
    const ctx = sharedAudioCtx
    if (ctx.state === 'suspended') {
      ctx.resume().catch(() => {})
    }
    const wavUrl = kind === 'tick' ? '/games/_shared/audio/kalimba_2.wav' : '/games/_shared/audio/chime_win.wav'
    if (chimeBuffers[wavUrl]) {
      const src = ctx.createBufferSource()
      src.buffer = chimeBuffers[wavUrl]
      const g = ctx.createGain()
      g.gain.value = Math.max(0.05, Math.min(1, volume))
      src.connect(g)
      g.connect(ctx.destination)
      src.start()
      return
    }
    fetch(wavUrl)
      .then((r) => r.arrayBuffer())
      .then((ab) => ctx.decodeAudioData(ab))
      .then((buf) => {
        chimeBuffers[wavUrl] = buf
        const src = ctx.createBufferSource()
        src.buffer = buf
        const g = ctx.createGain()
        g.gain.value = Math.max(0.05, Math.min(1, volume))
        src.connect(g)
        g.connect(ctx.destination)
        src.start()
      })
      .catch(() => {})
  } catch {}
}

let ws: WebSocket | null = null
let reconnectTimer: number | undefined
let pingTimer: number | undefined
const giftListeners: Array<(trig: GiftTrigger) => void> = []
const noticeListeners: Array<(n: AnnouncerNotice) => void> = []

const feedbackListeners: Array<(fb: { module: string; text: string }) => void> = []
const panicListeners: Array<() => void> = []
const emotePopListeners: Array<(pop: { id: string; key: string; user_name: string; text: string; emote_url: string }) => void> = []
const mascotPropListeners: Array<(prop: { id: string; kind: string; user_name: string; text: string }) => void> = []

export function onMascotProp(fn: (prop: { id: string; kind: string; user_name: string; text: string }) => void) {
  mascotPropListeners.push(fn)
  return () => {
    const idx = mascotPropListeners.indexOf(fn)
    if (idx >= 0) mascotPropListeners.splice(idx, 1)
  }
}

export function onEmotePop(fn: (pop: { id: string; key: string; user_name: string; text: string; emote_url: string }) => void) {
  emotePopListeners.push(fn)
  return () => {
    const idx = emotePopListeners.indexOf(fn)
    if (idx >= 0) emotePopListeners.splice(idx, 1)
  }
}

export function onPanicClear(fn: () => void) {
  panicListeners.push(fn)
  return () => {
    const idx = panicListeners.indexOf(fn)
    if (idx >= 0) panicListeners.splice(idx, 1)
  }
}

export function onActionFeedback(fn: (fb: { module: string; text: string }) => void) {
  feedbackListeners.push(fn)
  return () => {
    const idx = feedbackListeners.indexOf(fn)
    if (idx >= 0) feedbackListeners.splice(idx, 1)
  }
}

export function onGiftTrigger(fn: (trig: GiftTrigger) => void) {
  giftListeners.push(fn)
  return () => {
    const idx = giftListeners.indexOf(fn)
    if (idx >= 0) giftListeners.splice(idx, 1)
  }
}

export function onAnnouncerNotice(fn: (n: AnnouncerNotice) => void) {
  noticeListeners.push(fn)
  return () => {
    const idx = noticeListeners.indexOf(fn)
    if (idx >= 0) noticeListeners.splice(idx, 1)
  }
}

export function connectWs() {
  if (ws && (ws.readyState === WebSocket.OPEN || ws.readyState === WebSocket.CONNECTING)) return
  const proto = location.protocol === 'https:' ? 'wss:' : 'ws:'
  ws = new WebSocket(`${proto}//${location.host}/ws`)
  ws.onopen = () => {
    wsConnected.value = true
    if (pingTimer) window.clearInterval(pingTimer)
    pingTimer = window.setInterval(() => {
      if (ws && ws.readyState === WebSocket.OPEN) {
        try { ws.send('ping') } catch {}
      }
    }, 20000)
  }
  ws.onmessage = (e) => {
    try {
      const msg = JSON.parse(e.data)
      if (msg.type === 'state') {
        applySnapshot(msg.data)
      } else if (msg.type === 'status') {
        state.connection = msg.data
      } else if (msg.type === 'event') {
        const ev: LiveEvent = msg.data
        state.recent_events = [...state.recent_events.slice(-49), ev]
        state.stats.total_events = (state.stats.total_events || 0) + 1
        if (['danmaku', 'gift', 'super_chat', 'guard'].includes(ev.type)) {
          ;(ev as any)._receivedAt = Date.now()
          chatFeed.push(ev)
          if (chatFeed.length > 36) chatFeed.splice(0, chatFeed.length - 36)
        }
        if (ev.type === 'super_chat') {
          scFeed.push(ev)
          if (scFeed.length > 6) scFeed.splice(0, scFeed.length - 6)
        }
      } else if (msg.type === 'gift_trigger') {
        giftQueue.push(msg.data)
        if (giftQueue.length > 30) giftQueue.splice(0, giftQueue.length - 30)
        for (const fn of giftListeners) fn(msg.data)
      } else if (msg.type === 'announcer_notice') {
        for (const fn of noticeListeners) fn(msg.data)
      } else if (msg.type === 'action_feedback') {
        for (const fn of feedbackListeners) fn(msg.data)
      } else if (msg.type === 'emote_pop') {
        for (const fn of emotePopListeners) fn(msg.data)
      } else if (msg.type === 'mascot_prop') {
        for (const fn of mascotPropListeners) fn(msg.data)
      } else if (msg.type === 'panic_clear') {
        chatFeed.splice(0, chatFeed.length)
        scFeed.splice(0, scFeed.length)
        giftQueue.splice(0, giftQueue.length)
        for (const fn of panicListeners) fn()
      }
    } catch {}
  }
  ws.onclose = () => {
    wsConnected.value = false
    if (pingTimer) { window.clearInterval(pingTimer); pingTimer = undefined }
    if (reconnectTimer) window.clearTimeout(reconnectTimer)
    reconnectTimer = window.setTimeout(connectWs, 1800)
  }
}
