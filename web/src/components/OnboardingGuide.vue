<script setup lang="ts">
import { ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { Sparkles, Radio, MonitorPlay, ShieldAlert, Copy, ArrowRight, ArrowLeft, X, CheckCircle2, Play } from 'lucide-vue-next'
import { api, copyText, showToast, state } from '../api'

const props = defineProps<{ open: boolean }>()
const emit = defineEmits<{ (e: 'close'): void }>()

const router = useRouter()
const step = ref(1)
const roomInput = ref(state.settings?.room_id || '')
const busy = ref(false)
const origin = location.origin

async function applyQuickProfile(preset: string, tier: string) {
  try {
    await api('/api/settings', { method: 'PUT', body: JSON.stringify({ render_tier: tier }) })
    await api('/api/presets/apply', { method: 'POST', body: JSON.stringify({ preset }) })
    showToast('已应用开播场景与画质预设！')
  } catch (e: any) { showToast(e.message) }
}

watch(() => props.open, (v) => {
  if (v) step.value = 1
})

function finish() {
  localStorage.setItem('chat_arcade_onboarded_v4', '1')
  emit('close')
}

async function connectRoom() {
  if (!roomInput.value.trim()) return showToast('请输入 B 站房间号或直播间链接')
  busy.value = true
  try {
    await api('/api/connection/connect', {
      method: 'POST',
      body: JSON.stringify({ adapter: 'blivedm_web', room_id: roomInput.value.trim() }),
    })
    showToast('已尝试直连直播间！')
  } catch (e: any) {
    showToast(e.message)
  } finally {
    busy.value = false
  }
}

async function runDemoBurst() {
  busy.value = true
  try {
    await api('/api/simulator/scenario', { method: 'POST', body: JSON.stringify({ scenario: 'bonk' }) })
    showToast('已发送一波模拟弹幕与互动，快看看画面效果！')
  } catch (e: any) {
    showToast(e.message)
  } finally {
    busy.value = false
  }
}

function goIntegrations() {
  finish()
  router.push('/integrations')
}

function goFullGuide() {
  finish()
  router.push('/guide')
}
</script>

<template>
  <teleport to="body">
    <div v-if="open" class="modal-backdrop" @click.self="finish">
      <div class="modal-card">
        <div class="modal-head">
          <div class="row" style="gap:8px;">
            <Sparkles :size="18" style="color:var(--brand-blue);" />
            <strong>新手开播 3 分钟向导</strong>
            <span class="badge tabular">0{{ step }} / 04</span>
          </div>
          <button class="btn btn-sm" @click="finish" title="关闭 (ESC)"><X :size="14" /></button>
        </div>

        <div class="step-dots">
          <div v-for="i in 4" :key="i" class="step-dot" :class="{ active: step === i, done: step > i }" @click="step = i" />
        </div>

        <!-- Step 1 -->
        <div v-if="step === 1" class="step-body">
          <h3>👋 欢迎使用 Chat Arcade · 弹幕游乐场</h3>
          <p class="muted" style="line-height:1.65;">
            观众只需要在直播间<strong>发一条弹幕</strong>，就能一起玩 13 款内置小游戏、点歌、抽奖、发棉花糖，<strong>完全不影响你原本在用的弹幕姬、OBS 或 VTube Studio</strong>。
          </p>
          <div class="info-box">
            <div style="font-size:12px;color:var(--text-muted);">当前已加载视觉主题包</div>
            <div style="font-size:15px;font-weight:800;margin-top:4px;">🎨 {{ state.theme_pack?.name || '深海磨砂' }}</div>
          </div>
          <div style="font-size:12.5px; font-weight:800;">⚡ 1 秒选择你的主力开播类型：</div>
          <div class="grid-2" style="gap:8px;">
            <button class="btn btn-sm" @click="applyQuickProfile('singing', 'balanced')">🎤 歌回主播（黑胶+节拍）</button>
            <button class="btn btn-sm" @click="applyQuickProfile('radio', 'eco')">🌙 杂谈/电台（核显轻量）</button>
            <button class="btn btn-sm" @click="applyQuickProfile('arcade', 'balanced')">🕹️ 弹幕游戏（13款游乐场）</button>
            <button class="btn btn-sm" @click="applyQuickProfile('birthday', 'cinema')">🎂 庆典大航海（旗舰光效）</button>
          </div>
        </div>

        <!-- Step 2 -->
        <div v-if="step === 2" class="step-body">
          <h3>📡 第一步：连上你的直播间（或先模拟试玩）</h3>
          <p class="muted">输入你的 B 站房间号即可免装插件直连；还没开播也可以先放一波模拟弹幕看看效果。</p>
          <div class="row" style="gap:8px;margin-top:8px;">
            <input v-model="roomInput" class="input" placeholder="例如：123456 或 https://live.bilibili.com/123456" @keyup.enter="connectRoom" />
            <button class="btn btn-primary" :disabled="busy" @click="connectRoom"><Radio :size="14" /> 直连</button>
          </div>
          <div class="row" style="margin-top:12px; justify-content:space-between; padding:10px 12px; border-radius:12px; background:rgba(255,255,255,0.03); border:1px solid var(--border);">
            <span class="muted" style="font-size:12.5px;">想先预览效果？点右侧按钮体验一次弹幕互动</span>
            <button class="btn btn-sm btn-gold" :disabled="busy" @click="runDemoBurst"><Play :size="13" /> 放一波模拟弹幕</button>
          </div>
        </div>

        <!-- Step 3 -->
        <div v-if="step === 3" class="step-body">
          <h3>📺 第二步：把透明画面贴进 OBS / B站直播姬</h3>
          <div class="grid-2" style="gap:10px; margin-top:8px;">
            <div class="info-box col" style="gap:8px;">
              <strong>方式 A：最简单 · 复制粘贴</strong>
              <div class="muted" style="font-size:12px;line-height:1.5;">
                1. 在 OBS 点 <b>+ 添加浏览器源</b><br/>
                2. 粘贴下方地址，宽 <b>1920</b> 高 <b>1080</b><br/>
                3. 以后切游戏/点歌都会自动切换！
              </div>
              <button class="btn btn-sm btn-primary" @click="copyText(`${origin}/overlay`, '已复制 OBS 总画面地址！')">
                <Copy :size="13" /> 复制 /overlay 地址
              </button>
            </div>
            <div class="info-box col" style="gap:8px;">
              <strong>方式 B：OBS 一键自动装源</strong>
              <div class="muted" style="font-size:12px;line-height:1.5;">
                如果你开启了 OBS WebSocket (端口 4455)，可以直接一键把总画面、弹幕浮层、进度条自动导入当前场景。
              </div>
              <button class="btn btn-sm" @click="goIntegrations"><MonitorPlay :size="13" /> 前往一键装源</button>
            </div>
          </div>
        </div>

        <!-- Step 4 -->
        <div v-if="step === 4" class="step-body">
          <h3>🛡️ 第三步：记住顶部这 3 个开播保命按钮</h3>
          <div class="col" style="gap:8px; margin-top:8px;">
            <div class="info-box row" style="gap:10px;">
              <ShieldAlert :size="18" style="color:#f87171;flex-shrink:0;" />
              <div><strong>🚨 紧急清屏（Ctrl+Shift+X）</strong><div class="muted" style="font-size:12px;">遇到恶意刷屏，0.1 秒清空 OBS 上所有观众文字并暂停上屏。</div></div>
            </div>
            <div class="info-box row" style="gap:10px;">
              <span style="font-size:18px;">🌙</span>
              <div><strong>助眠静音模式</strong><div class="muted" style="font-size:12px;">ASMR / 深夜电台一键静音所有游戏与提示音，画面动效更温和。</div></div>
            </div>
            <div class="info-box row" style="gap:10px;">
              <span style="font-size:18px;">📌</span>
              <div><strong>高能打点（Ctrl+Shift+M） & 全局搜索（Ctrl+K）</strong><div class="muted" style="font-size:12px;">随时按快捷键打点，下播一键导出剪映/PR 可用的 .srt 时间轴！</div></div>
            </div>
          </div>
        </div>

        <div class="modal-foot">
          <button class="btn btn-sm" @click="finish">跳过向导</button>
          <div class="spacer" />
          <button v-if="step > 1" class="btn btn-sm" @click="step--"><ArrowLeft :size="13" /> 上一步</button>
          <button v-if="step < 4" class="btn btn-sm btn-primary" @click="step++">下一步 <ArrowRight :size="13" /></button>
          <button v-else class="btn btn-sm" @click="goFullGuide">查看完整图文教程 →</button>
          <button v-if="step === 4" class="btn btn-sm btn-primary" @click="finish"><CheckCircle2 :size="13" /> 开始使用</button>
        </div>
      </div>
    </div>
  </teleport>
</template>

<style scoped>
.modal-backdrop {
  position: fixed; inset: 0; z-index: 1000;
  background: rgba(4, 8, 18, 0.72); backdrop-filter: blur(8px);
  display: flex; align-items: center; justify-content: center; padding: 16px;
}
.modal-card {
  width: min(640px, 96vw); border-radius: 20px; padding: 20px 22px;
  background: var(--bg-soft); border: 1px solid var(--border-strong);
  box-shadow: 0 24px 60px rgba(0, 0, 0, 0.55); display: flex; flex-direction: column; gap: 14px;
}
.modal-head { display: flex; justify-content: space-between; align-items: center; }
.step-dots { display: grid; grid-template-columns: repeat(4, 1fr); gap: 6px; }
.step-dot { height: 4px; border-radius: 999px; background: rgba(255,255,255,0.12); cursor: pointer; transition: background 0.2s; }
.step-dot.active { background: var(--brand-blue); }
.step-dot.done { background: var(--brand-sky); opacity: 0.6; }
.step-body h3 { margin: 0 0 6px; font-size: 17px; }
.info-box { padding: 12px 14px; border-radius: 12px; background: rgba(255,255,255,0.035); border: 1px solid var(--border); }
.modal-foot { display: flex; align-items: center; gap: 8px; padding-top: 6px; border-top: 1px solid var(--border); }
</style>
