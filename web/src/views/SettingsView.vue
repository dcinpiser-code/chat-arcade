<script setup lang="ts">
import { ref, watch } from 'vue'
import { api, showToast, state } from '../api'
import { Settings, Save, ShieldCheck } from 'lucide-vue-next'

const theme = ref(state.settings?.theme || 'auto')
const colorMode = ref(state.settings?.color_mode || 'dark')
const overlayStyle = ref(state.settings?.overlay_style || 'celestial_dark')
const animations = ref(state.settings?.animations_enabled ?? true)
const soundEnabled = ref(state.settings?.sound_enabled ?? true)
const soundVolume = ref(state.settings?.sound_volume ?? 0.6)
const ttsEnabled = ref(state.settings?.tts_enabled ?? false)
const overlayScale = ref(state.settings?.overlay_scale ?? 1.0)
const overlayPosition = ref(state.settings?.overlay_position || 'center')
const overlayCardWidth = ref(state.settings?.overlay_card_width ?? 820)
const overlayListLimit = ref(state.settings?.overlay_list_limit ?? 8)
const overlayGameFill = ref(state.settings?.overlay_game_fill || 'standard')
const overlayMascotEnabled = ref(state.settings?.overlay_mascot_enabled ?? true)
const overlayEmotePops = ref(state.settings?.overlay_emote_pops ?? true)
const customVrmFile = ref(state.settings?.custom_vrm_file || '')
const renderTier = ref(state.settings?.render_tier || 'balanced')
const mascotCamera = ref(state.settings?.mascot_camera || 'full')
const audioBeatEnabled = ref(state.settings?.audio_beat_enabled ?? true)
const fluidBgEnabled = ref(state.settings?.fluid_bg_enabled ?? true)
const closeToTray = ref(state.settings?.close_to_tray ?? true)
const activeView = ref(state.settings?.active_view || 'auto')
const idleBanner = ref(state.settings?.overlay_idle_banner ?? '发送弹幕一起玩吧 ✨')
const chatFontSize = ref(state.settings?.chat_font_size ?? 16)
const chatShowMedals = ref(state.settings?.chat_show_medals ?? true)
const chatShowScBar = ref(state.settings?.chat_show_sc_bar ?? true)
const chatFadeSec = ref(state.settings?.chat_fade_sec ?? 0)
const blockedWordsText = ref((state.settings?.blocked_words || []).join('\n'))

// Write-only official creds
const offAk = ref('')
const offSk = ref('')
const offAppId = ref(state.secret_flags?.official_app_id || '')
const offAuthCode = ref('')

let hydrated = false
watch(
  () => state.settings,
  (s) => {
    if (!hydrated && s) {
      theme.value = s.theme || 'auto'
      colorMode.value = s.color_mode || 'dark'
      overlayStyle.value = s.overlay_style || 'celestial_dark'
      animations.value = s.animations_enabled ?? true
      soundEnabled.value = s.sound_enabled ?? true
      soundVolume.value = s.sound_volume ?? 0.6
      ttsEnabled.value = s.tts_enabled ?? false
      overlayScale.value = s.overlay_scale ?? 1.0
      overlayPosition.value = s.overlay_position || 'center'
      overlayCardWidth.value = s.overlay_card_width ?? 820
      overlayListLimit.value = s.overlay_list_limit ?? 8
      overlayGameFill.value = s.overlay_game_fill || 'standard'
      overlayMascotEnabled.value = s.overlay_mascot_enabled ?? true
      overlayEmotePops.value = s.overlay_emote_pops ?? true
      customVrmFile.value = s.custom_vrm_file || ''
      renderTier.value = s.render_tier || 'balanced'
      mascotCamera.value = s.mascot_camera || 'full'
      audioBeatEnabled.value = s.audio_beat_enabled ?? true
      fluidBgEnabled.value = s.fluid_bg_enabled ?? true
      closeToTray.value = s.close_to_tray ?? true
      activeView.value = s.active_view || 'auto'
      idleBanner.value = s.overlay_idle_banner ?? '发送弹幕一起玩吧 ✨'
      chatFontSize.value = s.chat_font_size ?? 16
      chatShowMedals.value = s.chat_show_medals ?? true
      chatShowScBar.value = s.chat_show_sc_bar ?? true
      chatFadeSec.value = s.chat_fade_sec ?? 0
      blockedWordsText.value = (s.blocked_words || []).join('\n')
      hydrated = true
    }
  },
  { deep: true },
)
watch(
  () => state.secret_flags?.official_app_id,
  (v) => {
    if (v && !offAppId.value) offAppId.value = v
  },
)

async function saveSettings() {
  try {
    await api('/api/settings', {
      method: 'PUT',
      body: JSON.stringify({
        theme: theme.value,
        color_mode: colorMode.value,
        overlay_style: overlayStyle.value,
        animations_enabled: animations.value,
        sound_enabled: soundEnabled.value,
        sound_volume: soundVolume.value,
        tts_enabled: ttsEnabled.value,
        overlay_scale: overlayScale.value,
        overlay_position: overlayPosition.value,
        overlay_card_width: overlayCardWidth.value,
        overlay_list_limit: overlayListLimit.value,
        overlay_game_fill: overlayGameFill.value,
        overlay_mascot_enabled: overlayMascotEnabled.value,
        overlay_emote_pops: overlayEmotePops.value,
        custom_vrm_file: customVrmFile.value,
        render_tier: renderTier.value,
        mascot_camera: mascotCamera.value,
        audio_beat_enabled: audioBeatEnabled.value,
        fluid_bg_enabled: fluidBgEnabled.value,
        close_to_tray: closeToTray.value,
        active_view: activeView.value,
        overlay_idle_banner: idleBanner.value,
        chat_font_size: chatFontSize.value,
        chat_show_medals: chatShowMedals.value,
        chat_show_sc_bar: chatShowScBar.value,
        chat_fade_sec: chatFadeSec.value,
        blocked_words: blockedWordsText.value.split(/\r?\n/).map((x: string) => x.trim()).filter(Boolean),
      }),
    })
    hydrated = true
    showToast('设置已保存并实时同步！')
  } catch (e: any) {
    showToast(e.message)
  }
}

async function saveOfficial() {
  try {
    await api('/api/auth/official', {
      method: 'POST',
      body: JSON.stringify({
        official_access_key: offAk.value,
        official_access_secret: offSk.value,
        official_app_id: offAppId.value,
        official_auth_code: offAuthCode.value,
      }),
    })
    offAk.value = ''
    offSk.value = ''
    offAuthCode.value = ''
    showToast('官方凭证已保存至本机 data/secrets.json')
  } catch (e: any) {
    showToast(e.message)
  }
}

async function clearOfficial() {
  if (!window.confirm('确认清除已保存的官方开放平台凭证？')) return
  await api('/api/auth/official', { method: 'DELETE' })
  showToast('已清除官方凭证')
}
async function uploadThemeZip(e: Event) {
  const input = e.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  const fd = new FormData()
  fd.append('file', file)
  try {
    const pack = await api<{ id: string; name: string }>('/api/themes/install', { method: 'POST', body: fd })
    theme.value = pack.id
    await api('/api/settings', { method: 'PUT', body: JSON.stringify({ theme: pack.id }) })
    showToast(`已安装并切换至主题包：${pack.name}`)
  } catch (err: any) { showToast(err.message) }
  input.value = ''
}

async function importConfigJson(e: Event) {
  const input = e.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  try {
    const text = await file.text()
    const res = await api<{ restored: string[] }>('/api/config/import', { method: 'POST', body: text })
    showToast(`已恢复配置项：${res.restored.join('、')}`)
  } catch (err: any) { showToast(err.message) }
  input.value = ''
}

async function uploadCustomVrm(ev: Event) {
  const input = ev.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  const fd = new FormData()
  fd.append('file', file)
  try {
    const res = await api<{ filename: string }>('/api/media/upload', { method: 'POST', body: fd })
    customVrmFile.value = res.filename
    await api('/api/settings', { method: 'PUT', body: JSON.stringify({ custom_vrm_file: res.filename }) })
    showToast('已上传并启用自定义 3D VRM 桌宠模型！')
  } catch (err: any) { showToast(err.message) }
  input.value = ''
}

async function purgeViewerData() {
  if (!window.confirm('确定清空本机保存的所有观众历史记录（抽奖记录、签到陪伴星、钓鱼图鉴、桌宠状态）吗？主播设置与歌单不会受影响。')) return
  try {
    await api('/api/privacy/purge', { method: 'POST', body: '{}' })
    showToast('已清空本机观众历史记录')
  } catch (err: any) { showToast(err.message) }
}
</script>

<template>
  <div class="stack">
    <section class="card">
      <div class="card-title"><Settings :size="18" /> 外观、OBS 画面与弹幕浮层设置</div>
      <div class="grid-2">
        <div class="field">
          <label>视觉主题包（Theme Pack）</label>
          <select v-model="theme" class="select">
            <option v-for="p in (state.theme_packs || [])" :key="p.id" :value="p.id">
              {{ p.name }}{{ p.has_stickers ? ' · 含专属贴纸' : '' }}
            </option>
          </select>
        </div>
        <div class="field">
          <label>OBS 叠加层质感</label>
          <select v-model="overlayStyle" class="select">
            <option value="celestial_dark">深海暗夜毛玻璃（推荐 · 通透高对比）</option>
            <option value="frosted_light">柔光磨砂浅色（明亮系直播间）</option>
          </select>
        </div>
        <div class="field">
          <label>控制台配色</label>
          <select v-model="colorMode" class="select">
            <option value="dark">深色夜空（护眼推荐）</option>
            <option value="light">浅色水雾</option>
          </select>
        </div>
        <div class="field">
          <label>3D VRM 互动桌宠 & 表情气泡</label>
          <div class="row" style="gap:10px; flex-wrap:wrap;">
            <label class="row" style="font-size:12.5px; cursor:pointer;"><input type="checkbox" v-model="overlayMascotEnabled" /> 总画面角落显示 3D 桌宠</label>
            <label class="row" style="font-size:12.5px; cursor:pointer;"><input type="checkbox" v-model="overlayEmotePops" /> 弹幕关键词表情气泡</label>
            <label class="btn btn-sm" style="cursor:pointer;">上传自定义 .vrm <input type="file" accept=".vrm,.glb" style="display:none;" @change="uploadCustomVrm" /></label>
          </div>
        </div>
        <div class="field">
          <label>界面排版风格</label>
          <select :value="state.settings?.ui_layout || 'workspace'" class="select" @change="api('/api/settings', { method: 'PUT', body: JSON.stringify({ ui_layout: ($event.target as HTMLSelectElement).value }) })">
            <option value="workspace">极简沉浸工作台（默认）</option>
            <option value="apple">轻盈卡片控制中心（大圆角留白）</option>
            <option value="compact">紧凑副屏风（高密度一屏尽览）</option>
          </select>
        </div>
        <div class="field">
          <label>视觉氛围情绪</label>
          <select :value="state.settings?.mood_preset || 'auto_event'" class="select" @change="api('/api/settings', { method: 'PUT', body: JSON.stringify({ mood_preset: ($event.target as HTMLSelectElement).value }) })">
            <option value="auto_event">随场次自动变装（推荐）</option>
            <option value="winter_aqua">冬日水色雪夜（冰蓝 + 暖金）</option>
            <option value="warm_hearth">壁炉圣诞暖金（节日温馨）</option>
          </select>
        </div>
        <div class="field">
          <label>OBS 总 Overlay 当前展示模块</label>
          <select v-model="activeView" class="select">
            <option value="auto">自动切换（跟随正在进行的活动）</option>
            <option value="celebration">固定显示：节日庆典舞台</option>
            <option value="songs">固定显示：歌回点歌单</option>
            <option value="marshmallow">固定显示：棉花糖提问卡</option>
            <option value="wordcloud">固定显示：主播印象词云</option>
            <option value="raffle">固定显示：抽奖</option>
            <option value="poll">固定显示：投票</option>
            <option value="draw">固定显示：抽签</option>
            <option value="queue">固定显示：排队</option>
            <option v-for="g in (state.games || [])" :key="g.id" :value="`game:${g.id}`">
              固定显示：{{ g.name }}
            </option>
            <option value="idle">仅空闲提示（仍保留礼物/签到弹条）</option>
          </select>
        </div>
        <div class="field">
          <label>OBS 总画面缩放（{{ overlayScale.toFixed(1) }}×）</label>
          <input v-model.number="overlayScale" type="range" min="0.6" max="1.6" step="0.1" />
        </div>
        <div class="field">
          <label>OBS 卡片基准宽度（{{ overlayCardWidth }}px）</label>
          <input v-model.number="overlayCardWidth" type="range" min="480" max="1600" step="20" />
        </div>
        <div class="field">
          <label>列表展示行数上限（{{ overlayListLimit }} 条）</label>
          <input v-model.number="overlayListLimit" type="range" min="3" max="20" step="1" />
        </div>
        <div class="field">
          <label>小游戏画布尺寸模式</label>
          <select v-model="overlayGameFill" class="select">
            <option value="standard">标准卡片（默认）</option>
            <option value="wide">宽屏舞台</option>
            <option value="full">100% 铺满 OBS 源框</option>
          </select>
        </div>
        <div class="field">
          <label>OBS 画面 9 宫格对齐</label>
          <div style="display:grid; grid-template-columns:repeat(3, 36px); gap:4px;">
            <button
              v-for="pos in ['top-left','top-center','top-right','center-left','center','center-right','bottom-left','bottom-center','bottom-right']"
              :key="pos"
              type="button"
              class="btn btn-sm"
              :class="overlayPosition === pos ? 'btn-primary' : ''"
              style="height:30px; padding:0; font-size:11px;"
              :title="pos"
              @click="overlayPosition = pos"
            >●</button>
          </div>
        </div>
        <div class="field">
          <label>空闲提示文字（留空则完全隐藏）</label>
          <input v-model="idleBanner" class="input" />
        </div>
        <div class="field">
          <label>弹幕浮层 (/overlay/chat) 字号（{{ chatFontSize }}px）</label>
          <input v-model.number="chatFontSize" type="range" min="13" max="24" step="1" />
        </div>
        <div class="field">
          <label>弹幕浮层自动淡出（{{ chatFadeSec === 0 ? '不消失' : chatFadeSec + ' 秒' }}）</label>
          <input v-model.number="chatFadeSec" type="range" min="0" max="60" step="5" />
        </div>
        <div class="field">
          <label>音效音量（{{ Math.round(soundVolume * 100) }}%）</label>
          <input v-model.number="soundVolume" type="range" min="0" max="1" step="0.05" />
        </div>
      </div>

      <div class="row" style="margin-top:14px; gap:18px;">
        <label class="row" style="cursor:pointer; font-size:13px;"><input type="checkbox" v-model="animations" /> 开启动画特效</label>
        <label class="row" style="cursor:pointer; font-size:13px;"><input type="checkbox" v-model="soundEnabled" /> 开启礼物提示音效</label>
        <label class="row" style="cursor:pointer; font-size:13px;"><input type="checkbox" v-model="ttsEnabled" /> 开启浏览器语音播报（TTS）</label>
        <label class="row" style="cursor:pointer; font-size:13px;"><input type="checkbox" v-model="chatShowMedals" /> 弹幕浮层显示粉丝牌</label>
        <label class="row" style="cursor:pointer; font-size:13px;"><input type="checkbox" v-model="chatShowScBar" /> 弹幕浮层顶部保留 SC 栏</label>
        <label class="row" style="cursor:pointer; font-size:13px;"><input type="checkbox" v-model="closeToTray" /> 关闭窗口时最小化到系统托盘（直播防误关保护）</label>
      </div>

      <div class="field" style="margin-top:14px;">
        <label>全局弹幕屏蔽词（每行一个，命中后将从聊天浮层、词云、点歌与棉花糖中过滤）</label>
        <textarea v-model="blockedWordsText" rows="3" class="textarea" placeholder="输入需要过滤的敏感词或刷屏词…"></textarea>
      </div>

      <div style="margin-top:16px;">
        <button class="btn btn-primary" @click="saveSettings"><Save :size="14" /> 保存设置</button>
      </div>
    </section>

    <section class="card">
      <div class="card-title"><ShieldCheck :size="18" /> B 站官方开放平台凭证（可选）</div>
      <div class="muted" style="margin-bottom:12px;">
        仅用于「官方开放平台」适配器。密钥采用只写模式保存至本机 <code>data/secrets.json</code>，不会回传到前端或写入日志。
        当前状态：<strong>{{ state.secret_flags?.has_official_credentials ? '已配置' : '未配置' }}</strong>
      </div>
      <div class="grid-2">
        <div class="field">
          <label>Access Key ID</label>
          <input v-model="offAk" type="password" class="input" placeholder="留空不修改" />
        </div>
        <div class="field">
          <label>Access Key Secret</label>
          <input v-model="offSk" type="password" class="input" placeholder="留空不修改" />
        </div>
        <div class="field">
          <label>项目 App ID（数字）</label>
          <input v-model="offAppId" class="input" placeholder="例如：1234567890" />
        </div>
        <div class="field">
          <label>主播身份码</label>
          <input v-model="offAuthCode" type="password" class="input" placeholder="留空不修改" />
        </div>
      </div>
      <div class="row" style="margin-top:14px;">
        <button class="btn btn-primary btn-sm" @click="saveOfficial">保存凭证</button>
        <button class="btn btn-danger btn-sm" @click="clearOfficial">清除凭证</button>
      </div>
    </section>

    <section class="card">
      <div class="card-title">🎨 主题包导入、数据备份与隐私安全</div>
      <div class="row" style="gap:10px; flex-wrap:wrap; margin-bottom:12px;">
        <label class="btn btn-sm" style="cursor:pointer;">
          导入主题包 (.zip)
          <input type="file" accept=".zip" style="display:none;" @change="uploadThemeZip" />
        </label>
        <a class="btn btn-sm btn-primary" href="/api/config/export" download="chat-arcade-config-backup.json">导出脱敏配置备份 (.json)</a>
        <label class="btn btn-sm" style="cursor:pointer;">
          恢复配置备份 (.json)
          <input type="file" accept=".json" style="display:none;" @change="importConfigJson" />
        </label>
        <button class="btn btn-danger btn-sm" @click="purgeViewerData">一键清空本机观众历史记录</button>
      </div>
      <div class="muted" style="font-size:12.5px; line-height:1.6;">
        <div>• <strong>隐私与密钥隔离</strong>：配置备份仅导出设置、歌单、礼物规则与题库，<strong>绝不包含</strong> B 站 Cookie、开放平台密钥或 VTS Token（均仅存于本机 <code>data/secrets.json</code>）。</div>
        <div>• <strong>B 站直播合规声明</strong>：所有抽奖均采用加密随机且不与礼物/积分挂钩；内置《茶诡》无酒精无赌博；Web 扫码登录仅用于本机只读接收弹幕，不代发弹幕或代管推流，建议正式活动优先使用官方开放平台模式。</div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.stack { display: flex; flex-direction: column; gap: 16px; }
</style>
