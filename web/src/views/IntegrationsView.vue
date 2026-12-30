<script setup lang="ts">
import { ref, watch } from 'vue'
import { api, showToast, state, copyText } from '../api'
const origin = location.origin
import { PlugZap, RefreshCw, Sparkles, KeyRound, Play } from 'lucide-vue-next'

const obsUrl = ref(state.settings?.obs_ws_url || 'ws://127.0.0.1:4455')
const obsPass = ref('')
const obsScenes = ref<string[]>([])
const obsCurrentScene = ref('')
const obsVersion = ref('')
const selectedKeys = ref<string[]>(['overlay', 'chat'])
const obsBusy = ref(false)

const vtsUrl = ref(state.settings?.vts_ws_url || 'ws://127.0.0.1:8001')
const vtsHotkeys = ref<Array<{ hotkeyID: string; name: string }>>([])
const vtsBindings = ref<Record<string, string>>({
  gift: state.settings?.vts_bindings?.gift || '',
  super_chat: state.settings?.vts_bindings?.super_chat || '',
  guard: state.settings?.vts_bindings?.guard || '',
  raffle_win: state.settings?.vts_bindings?.raffle_win || '',
  game_highlight: state.settings?.vts_bindings?.game_highlight || '',
})
const vtsBusy = ref(false)

watch(
  () => state.settings,
  (s) => {
    if (!s) return
    if (s.obs_ws_url) obsUrl.value = s.obs_ws_url
    if (s.vts_ws_url) vtsUrl.value = s.vts_ws_url
    if (s.vts_bindings) vtsBindings.value = { ...vtsBindings.value, ...s.vts_bindings }
  },
  { deep: true },
)

const sourceOptions = [
  { key: 'overlay', label: '总控画面 (/overlay · 1920×1080 · 含OBS音频接管)' },
  { key: 'chat', label: '弹幕 + SC 浮层 (/overlay/chat · 440×840)' },
  { key: 'songs', label: '歌回点歌单 (/overlay/songs · 560×440)' },
  { key: 'marshmallow', label: '棉花糖朗读 (/overlay/marshmallow · 640×380)' },
  { key: 'gifts', label: '礼物特效横幅 (/overlay/gifts · 780×220 · 含OBS音频接管)' },
  { key: 'avatars', label: '底部小人乐园 (/overlay/game/avatars · 1920×240)' },
  { key: 'floral', label: '永生花相框 (/overlay/floral · 1080×760)' },
  { key: 'celebration', label: '节日庆典舞台 (/overlay/celebration · 720×560)' },
  { key: 'atmosphere', label: '全屏雪花氛围 (/overlay/atmosphere · 1920×1080)' },
  { key: 'goal', label: '直播目标进度条 (/overlay/goal · 560×180)' },
  { key: 'timer', label: '倒计时与挂机 (/overlay/timer · 460×240)' },
]

const bindingRows = [
  { key: 'gift', label: '🎁 收到礼物时触发' },
  { key: 'super_chat', label: '✨ 收到醒目留言 SC 时触发' },
  { key: 'guard', label: '⚓ 有人上舰时触发' },
  { key: 'raffle_win', label: '🏆 抽奖开奖时触发' },
  { key: 'game_highlight', label: '🌟 游戏高光（打Boss终结/猜哪杯甜胜出）' },
]

async function connectObs() {
  obsBusy.value = true
  try {
    await api('/api/integrations/obs/config', {
      method: 'POST',
      body: JSON.stringify({ obs_ws_url: obsUrl.value, obs_ws_password: obsPass.value }),
    })
    obsPass.value = ''
    const data = await api('/api/integrations/obs/scenes')
    obsScenes.value = data.scenes || []
    obsCurrentScene.value = data.current_scene || obsScenes.value[0] || ''
    obsVersion.value = data.obs_version || ''
    showToast(`已连接 OBS ${obsVersion.value}，读取到 ${obsScenes.value.length} 个场景`)
  } catch (e: any) {
    showToast(e.message)
  } finally {
    obsBusy.value = false
  }
}

async function installObsSources() {
  if (!obsCurrentScene.value) return showToast('请先连接 OBS 并选择目标场景')
  obsBusy.value = true
  try {
    const res = await api('/api/integrations/obs/install-sources', {
      method: 'POST',
      body: JSON.stringify({
        scene_name: obsCurrentScene.value,
        base_url: location.origin,
        keys: selectedKeys.value,
      }),
    })
    showToast(`已向 OBS 场景「${obsCurrentScene.value}」导入/更新 ${res.length} 个透明源！`)
  } catch (e: any) {
    showToast(e.message)
  } finally {
    obsBusy.value = false
  }
}

async function authVts() {
  vtsBusy.value = true
  try {
    await api('/api/integrations/vts/config', {
      method: 'POST',
      body: JSON.stringify({ vts_ws_url: vtsUrl.value, vts_bindings: vtsBindings.value }),
    })
    const res = await api('/api/integrations/vts/auth', { method: 'POST' })
    vtsHotkeys.value = res.hotkeys || []
    showToast(`VTS 授权成功，已加载 ${vtsHotkeys.value.length} 个模型热键！`)
  } catch (e: any) {
    showToast(e.message)
  } finally {
    vtsBusy.value = false
  }
}

async function refreshVtsHotkeys() {
  vtsBusy.value = true
  try {
    const res = await api('/api/integrations/vts/hotkeys')
    vtsHotkeys.value = res.hotkeys || []
    showToast(`已刷新 ${vtsHotkeys.value.length} 个热键`)
  } catch (e: any) {
    showToast(e.message)
  } finally {
    vtsBusy.value = false
  }
}

async function saveVtsBindings() {
  try {
    await api('/api/integrations/vts/config', {
      method: 'POST',
      body: JSON.stringify({ vts_ws_url: vtsUrl.value, vts_bindings: vtsBindings.value }),
    })
    showToast('VTS 联动热键绑定已保存！')
  } catch (e: any) {
    showToast(e.message)
  }
}

async function testHotkey(hid: string) {
  if (!hid) return showToast('请先选择热键')
  try {
    await api('/api/integrations/vts/trigger', { method: 'POST', body: JSON.stringify({ hotkey_id: hid }) })
    showToast('已向 VTube Studio 发送热键触发！')
  } catch (e: any) {
    showToast(e.message)
  }
}
</script>

<template>
  <div class="card" style="margin-bottom:14px; border-color: rgba(92,200,255,0.4);">
    <div class="card-title"><Sparkles :size="18" /> OBS 侧边停靠栏遥控（推荐：像原生插件一样嵌在 OBS 里）</div>
    <div class="row" style="justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;">
      <div class="muted" style="flex:1; min-width:260px;">
        在 OBS 顶部菜单 <b>停靠窗口 → 自定义浏览器停靠窗口</b> 填入下方地址，即可把一键清屏、ASMR静音、切游戏、开抽奖、实时弹幕流直接嵌在 OBS 侧边，开播不用切窗口：
        <div style="margin-top:6px;"><code>{{ origin }}/dock</code></div>
      </div>
      <div class="row" style="gap:8px;">
        <button class="btn btn-primary" @click="copyText(`${origin}/dock`, '已复制 OBS 停靠栏遥控地址！')">复制 /dock 地址</button>
        <a class="btn" href="/dock" target="_blank">预览窄栏模式</a>
      </div>
    </div>
  </div>
  <div class="grid-2">
    <section class="card">
      <div class="card-title"><PlugZap :size="18" /> OBS Studio WebSocket 5 一键建源</div>
      <div class="muted" style="margin-bottom:12px;">
        在 OBS「工具 → WebSocket 服务器设置」开启服务（默认端口 <code>4455</code>）后，可一键将透明浏览器源自动添加到当前场景。
      </div>
      <div class="grid-2" style="margin-bottom:10px;">
        <div class="field">
          <label>OBS WebSocket 地址</label>
          <input v-model="obsUrl" class="input" placeholder="ws://127.0.0.1:4455" />
        </div>
        <div class="field">
          <label>WebSocket 密码（{{ state.secret_flags?.has_obs_password ? '已保存，留空不改' : '无密码可留空' }}）</label>
          <input v-model="obsPass" type="password" class="input" placeholder="选填" />
        </div>
      </div>
      <div class="row" style="margin-bottom:12px;">
        <button class="btn btn-primary btn-sm" :disabled="obsBusy" @click="connectObs">
          <RefreshCw :size="13" /> {{ obsBusy ? '连接中…' : '连接并读取场景' }}
        </button>
        <span v-if="obsVersion" class="badge badge-ok">OBS {{ obsVersion }}</span>
      </div>

      <div v-if="obsScenes.length" class="stack" style="gap:10px;">
        <div class="field">
          <label>目标 OBS 场景</label>
          <select v-model="obsCurrentScene" class="select">
            <option v-for="s in obsScenes" :key="s" :value="s">{{ s }}</option>
          </select>
        </div>
        <div class="field">
          <label>勾选要一键导入的透明源</label>
          <div class="stack" style="gap:6px;">
            <label v-for="opt in sourceOptions" :key="opt.key" class="row" style="cursor:pointer; font-size:13px; color:var(--text);">
              <input type="checkbox" :value="opt.key" v-model="selectedKeys" /> {{ opt.label }}
            </label>
          </div>
        </div>
        <button class="btn btn-gold" :disabled="obsBusy" @click="installObsSources">
          <Sparkles :size="14" /> 一键导入透明源到「{{ obsCurrentScene }}」
        </button>
      </div>
    </section>

    <section class="card">
      <div class="card-title"><KeyRound :size="18" /> VTube Studio Live2D 动作联动</div>
      <div class="muted" style="margin-bottom:12px;">
        在 VTS 设置开启「Start API」（默认端口 <code>8001</code>）后授权绑定热键，直播间送礼或游戏高光时自动触发模型表情/动作！
      </div>
      <div class="row" style="margin-bottom:12px; align-items:flex-end;">
        <div class="field" style="flex:1;">
          <label>VTS API 地址</label>
          <input v-model="vtsUrl" class="input" placeholder="ws://127.0.0.1:8001" />
        </div>
        <button class="btn btn-primary btn-sm" :disabled="vtsBusy" @click="authVts">请求 VTS 授权</button>
        <button v-if="state.secret_flags?.has_vts_token" class="btn btn-sm" :disabled="vtsBusy" @click="refreshVtsHotkeys">
          <RefreshCw :size="13" /> 刷新热键
        </button>
      </div>

      <div class="stack" style="gap:9px;">
        <div v-for="row in bindingRows" :key="row.key" class="field">
          <label>{{ row.label }}</label>
          <div class="row" style="flex-wrap:nowrap;">
            <select v-model="vtsBindings[row.key]" class="select" style="flex:1;">
              <option value="">不触发</option>
              <option v-for="hk in vtsHotkeys" :key="hk.hotkeyID" :value="hk.hotkeyID">{{ hk.name }}</option>
            </select>
            <button class="btn btn-sm" @click="testHotkey(vtsBindings[row.key])" title="测试触发"><Play :size="13" /></button>
          </div>
        </div>
        <button class="btn btn-primary btn-sm" style="align-self:flex-start; margin-top:4px;" @click="saveVtsBindings">
          保存联动绑定
        </button>
      </div>
    </section>

    <section class="card" style="grid-column: 1 / -1;">
      <div class="card-title">🧩 多软件和平共处指南 & 本机快捷键触发器</div>
      <div class="muted" style="font-size:12.5px; line-height:1.65; margin-bottom:12px;">
        Chat Arcade 仅监听本机 <code>127.0.0.1:17888</code>，不占用音频通道或推流端口，可与 <strong>OBS Studio、B站直播姬、JLiverTool、BLiveChat、VTube Studio、VoiceMeeter、B站录播姬</strong> 同时稳定运行。
        以下本机 HTTP POST 触发器可直接填入 <strong>Elgato Stream Deck / Macro Deck / AutoHotkey / Loupedeck</strong> 一键触发：
      </div>
      <div class="grid-3" style="gap:8px;">
        <div v-for="t in [
          { path: '/api/trigger/panic', label: '🚨 紧急清屏' },
          { path: '/api/trigger/resume', label: '✅ 恢复上屏' },
          { path: '/api/trigger/quiet_toggle', label: '🌙 切换助眠静音' },
          { path: '/api/trigger/highlight', label: '📌 高能切片打点' },
          { path: '/api/trigger/next_song', label: '🎵 切下一首歌' },
          { path: '/api/trigger/goal_plus', label: '🎯 目标进度 +1' },
        ]" :key="t.path" class="row" style="justify-content:space-between; padding:8px 10px; border-radius:8px; background:rgba(255,255,255,0.03); border:1px solid var(--border);">
          <span style="font-size:12.5px;">{{ t.label }}</span>
          <button class="btn btn-sm" @click="copyText(`${origin}${t.path}`, `已复制 ${t.path}`)">复制地址</button>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.stack { display: flex; flex-direction: column; gap: 10px; }
</style>
