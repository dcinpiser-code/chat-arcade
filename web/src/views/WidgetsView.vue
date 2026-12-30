<script setup lang="ts">
import { computed, reactive, watch } from 'vue'
import { Target, Timer, Copy, Play, Pause, RotateCcw, Plus, Minus, ExternalLink } from 'lucide-vue-next'
import { state, api, copyText, showToast } from '../api'

const goalForm = reactive({
  title: '本月舰长目标',
  unit: '舰',
  current: 0,
  target: 30,
  auto_source: 'guard',
  milestone_text: '达成解锁特别企划 ✨',
})

const timerForm = reactive({
  mode: 'countdown',
  title: '即将开播',
  subtitle: '调试设备中，稍等片刻～',
  minutes: 5,
  focus_min: 25,
  break_min: 5,
  target_datetime: '',
  celebration_text: '🎄 零点时刻到！愿所有美好如期而至 ✨',
})

let hydrated = false
watch(
  () => state.widgets,
  (w) => {
    if (hydrated || !w) return
    const g = w.goal
    if (g) {
      goalForm.title = g.title
      goalForm.unit = g.unit
      goalForm.current = g.current
      goalForm.target = g.target
      goalForm.auto_source = g.auto_source
      goalForm.milestone_text = g.milestone_text || ''
    }
    const t = w.timer
    if (t) {
      timerForm.mode = t.mode
      timerForm.title = t.title
      timerForm.subtitle = t.subtitle || ''
      timerForm.focus_min = t.focus_min || 25
      timerForm.break_min = t.break_min || 5
      timerForm.target_datetime = t.target_datetime || ''
      timerForm.celebration_text = t.celebration_text || '🎄 零点时刻到！愿所有美好如期而至 ✨'
    }
    hydrated = true
  },
  { immediate: true, deep: true },
)

const goalPct = computed(() => {
  const cur = Number(state.widgets?.goal?.current || 0)
  const tgt = Math.max(1, Number(state.widgets?.goal?.target || 1))
  return Math.min(100, Math.round((cur / tgt) * 100))
})

const timerClock = computed(() => {
  const sec = Math.max(0, Number(state.widgets?.timer?.remaining_sec || 0))
  const m = String(Math.floor(sec / 60)).padStart(2, '0')
  const s = String(sec % 60).padStart(2, '0')
  return `${m}:${s}`
})

async function saveGoal() {
  try {
    await api('/api/widgets/goal', { method: 'POST', body: JSON.stringify({ action: 'update', ...goalForm }) })
    showToast('目标进度条已更新')
  } catch (e: any) { showToast(e.message) }
}

async function deltaGoal(delta: number) {
  try {
    await api('/api/widgets/goal', { method: 'POST', body: JSON.stringify({ action: 'delta', delta }) })
  } catch (e: any) { showToast(e.message) }
}

async function resetGoal() {
  try {
    await api('/api/widgets/goal', { method: 'POST', body: JSON.stringify({ action: 'reset' }) })
    showToast('目标计数已归零')
  } catch (e: any) { showToast(e.message) }
}

async function configureTimer() {
  try {
    await api('/api/widgets/timer', { method: 'POST', body: JSON.stringify({ action: 'configure', ...timerForm }) })
    showToast('计时器设置已应用')
  } catch (e: any) { showToast(e.message) }
}

async function timerAction(action: 'start' | 'pause' | 'reset') {
  try {
    await api('/api/widgets/timer', { method: 'POST', body: JSON.stringify({ action }) })
  } catch (e: any) { showToast(e.message) }
}

function copyUrl(path: string) {
  copyText(`${location.origin}${path}`, `已复制 ${path} 地址`)
}

function openUrl(path: string) {
  window.open(`${location.origin}${path}`, '_blank')
}
</script>

<template>
  <div class="col" style="gap:16px;">
    <div class="card">
      <div class="row">
        <div>
          <h2 class="section-title"><Target :size="18" /> OBS 直播氛围挂件</h2>
          <p class="muted">独立透明浏览器源，可直接添加到 OBS 任意场景角落或等待/暂离画面。</p>
        </div>
      </div>
    </div>

    <div class="grid-2">
      <!-- 1. Goal Progress Bar -->
      <div class="card col">
        <div class="row">
          <h3 class="section-title"><Target :size="16" /> 舰长 / 礼物目标进度条</h3>
          <div class="spacer" />
          <button class="btn btn-sm" @click="copyUrl('/overlay/goal')"><Copy :size="13" /> 复制源</button>
          <button class="btn btn-sm" @click="openUrl('/overlay/goal')" title="预览"><ExternalLink :size="13" /></button>
        </div>

        <div class="preview-box">
          <div class="row" style="justify-content:space-between; font-size:13px; font-weight:700;">
            <span>{{ state.widgets?.goal?.title }}</span>
            <span class="tabular">{{ state.widgets?.goal?.current }} / {{ state.widgets?.goal?.target }} {{ state.widgets?.goal?.unit }} ({{ goalPct }}%)</span>
          </div>
          <div class="bar-track">
            <div class="bar-fill" :style="{ width: goalPct + '%' }" />
          </div>
          <div v-if="state.widgets?.goal?.milestone_text" class="muted" style="font-size:12px;">{{ state.widgets?.goal?.milestone_text }}</div>
        </div>

        <div class="row" style="gap:8px; flex-wrap:wrap;">
          <button class="btn btn-sm btn-primary" @click="deltaGoal(1)"><Plus :size="13" /> +1</button>
          <button class="btn btn-sm" @click="deltaGoal(-1)"><Minus :size="13" /> -1</button>
          <button class="btn btn-sm" @click="resetGoal"><RotateCcw :size="13" /> 归零</button>
        </div>

        <div class="grid-2" style="gap:8px;">
          <label class="field"><span>标题</span><input v-model="goalForm.title" class="input" /></label>
          <label class="field"><span>单位</span><input v-model="goalForm.unit" class="input" /></label>
          <label class="field"><span>当前值</span><input v-model.number="goalForm.current" type="number" class="input" /></label>
          <label class="field"><span>目标值</span><input v-model.number="goalForm.target" type="number" class="input" /></label>
        </div>
        <label class="field">
          <span>自动增长来源</span>
          <select v-model="goalForm.auto_source" class="select">
            <option value="guard">新上舰长 / 提督 / 总督 (+1)</option>
            <option value="gift_cny">付费礼物 / SC 金额 (元)</option>
            <option value="songs">歌回已唱曲目 (+1)</option>
            <option value="danmaku">弹幕总数 (+1)</option>
            <option value="none">仅手动调整</option>
          </select>
        </label>
        <label class="field"><span>达成激励文案</span><input v-model="goalForm.milestone_text" class="input" /></label>
        <button class="btn btn-primary" @click="saveGoal">保存目标进度条</button>
      </div>

      <!-- 2. Timer / BRB / Pomodoro -->
      <div class="card col">
        <div class="row">
          <h3 class="section-title"><Timer :size="16" /> 开播倒计时 / 暂离 BRB / 番茄钟</h3>
          <div class="spacer" />
          <button class="btn btn-sm" @click="copyUrl('/overlay/timer')"><Copy :size="13" /> 复制源</button>
          <button class="btn btn-sm" @click="openUrl('/overlay/timer')" title="预览"><ExternalLink :size="13" /></button>
        </div>

        <div class="preview-box" style="text-align:center;">
          <div class="muted" style="font-size:12px;">{{ state.widgets?.timer?.title }}</div>
          <div class="tabular" style="font-size:34px; font-weight:900; letter-spacing:1px;">{{ timerClock }}</div>
          <div class="muted" style="font-size:12px;">{{ state.widgets?.timer?.subtitle }}</div>
        </div>

        <div class="row" style="gap:8px;">
          <button class="btn btn-sm btn-primary" @click="timerAction('start')"><Play :size="13" /> 开始</button>
          <button class="btn btn-sm" @click="timerAction('pause')"><Pause :size="13" /> 暂停</button>
          <button class="btn btn-sm" @click="timerAction('reset')"><RotateCcw :size="13" /> 重置</button>
        </div>

        <label class="field">
          <span>挂件模式</span>
          <select v-model="timerForm.mode" class="select">
            <option value="countdown">开播倒计时</option>
            <option value="brb">暂离休息 BRB 画面</option>
            <option value="pomodoro">学习/画画陪伴番茄钟</option>
          </select>
        </label>
        <div class="grid-2" style="gap:8px;">
          <label class="field"><span>主标题</span><input v-model="timerForm.title" class="input" /></label>
          <label class="field"><span>时长 (分钟)</span><input v-model.number="timerForm.minutes" type="number" min="1" max="120" class="input" /></label>
        </div>
        <label class="field"><span>副标题说明</span><input v-model="timerForm.subtitle" class="input" /></label>
        <div class="grid-2" style="gap:8px;">
          <label class="field"><span>零点仪式目标时间（可选）</span><input v-model="timerForm.target_datetime" type="datetime-local" class="input" /></label>
          <label class="field"><span>归零烟花庆典语</span><input v-model="timerForm.celebration_text" class="input" /></label>
        </div>
        <button class="btn btn-primary" @click="configureTimer">应用计时器设置</button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.preview-box {
  padding: 12px 14px;
  border-radius: 12px;
  background: var(--bg-card-2, rgba(255,255,255,0.03));
  border: 1px solid var(--border);
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.bar-track {
  height: 10px;
  border-radius: 999px;
  background: rgba(255,255,255,0.08);
  overflow: hidden;
}
.bar-fill {
  height: 100%;
  border-radius: 999px;
  background: linear-gradient(90deg, var(--brand-blue, #5CC8FF), var(--brand-pink, #8B8BFF));
  transition: width 0.35s ease;
}
.field {
  display: flex;
  flex-direction: column;
  gap: 4px;
  font-size: 12px;
}
.field > span {
  color: var(--text-muted);
}
</style>
