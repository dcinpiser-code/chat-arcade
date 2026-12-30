<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api, copyText, showToast, state } from '../api'
import GiftsView from './GiftsView.vue'
import WidgetsView from './WidgetsView.vue'

const route = useRoute()
const router = useRouter()
const origin = location.origin

const micLabel = ref(state.widgets?.asmr?.mic_label || '双耳收音中 🎧')
const moodNote = ref(state.widgets?.asmr?.mood_note || '调低亮度 · 安心入睡 ✨')
watch(
  () => state.widgets?.asmr,
  (a) => {
    if (a?.mic_label) micLabel.value = a.mic_label
    if (a?.mood_note) moodNote.value = a.mood_note
  },
  { deep: true },
)

const tab = computed({
  get: () => (route.query.tab as string) || 'gifts',
  set: (v: string) => router.replace({ query: { ...route.query, tab: v } }),
})

const previewUrl = computed(() => {
  if (tab.value === 'asmr') return `${origin}/overlay/asmr?preview_bg=1`
  if (tab.value === 'widgets') return `${origin}/overlay/goal?preview_bg=1`
  return `${origin}/overlay/alerts?preview_bg=1`
})

const copyTargetUrl = computed(() => {
  if (tab.value === 'asmr') return `${origin}/overlay/asmr`
  if (tab.value === 'widgets') return `${origin}/overlay/goal`
  return `${origin}/overlay/alerts`
})

async function saveAsmrMeta() {
  try {
    await api('/api/widgets/asmr', {
      method: 'POST',
      body: JSON.stringify({ action: 'configure', mic_label: micLabel.value, mood_note: moodNote.value }),
    })
    showToast('已保存助眠状态签文案')
  } catch (e: any) { showToast(e.message) }
}

async function previewQuietGift() {
  try {
    await api('/api/gifts/presets/bilibili', { method: 'POST', body: '{}' })
    await api('/api/gifts/preview/rule-guard-3', { method: 'POST', body: '{}' })
    showToast('已触发护耳礼物气泡预览')
  } catch (e: any) { showToast(e.message) }
}
</script>

<template>
  <div class="studio-hub">
    <div class="row" style="justify-content:space-between;">
      <div class="segmented">
        <button class="seg-btn" :class="{ active: tab === 'gifts' }" @click="tab = 'gifts'">礼物与大航海特效</button>
        <button class="seg-btn" :class="{ active: tab === 'asmr' }" @click="tab = 'asmr'">深夜助眠工坊</button>
        <button class="seg-btn" :class="{ active: tab === 'widgets' }" @click="tab = 'widgets'">阶梯目标与倒计时</button>
      </div>
      <button class="btn btn-sm btn-primary" @click="copyText(copyTargetUrl, '已复制当前 OBS 独立源地址！')">复制当前 OBS 源</button>
    </div>

    <div class="studio-split">
      <div class="studio-split-left">
        <GiftsView v-if="tab === 'gifts'" />
        <div v-else-if="tab === 'asmr'" class="card stack">
          <div class="row" style="justify-content:space-between;">
            <div class="card-title" style="margin:0;">深夜助眠工坊 · 状态签与护耳模式</div>
            <div class="row" style="gap:6px;">
              <button class="btn btn-sm btn-primary" @click="api('/api/widgets/asmr', { method: 'POST', body: JSON.stringify({ action: 'toggle' }) })">
                {{ state.widgets?.asmr?.enabled ? '关闭弹幕点单' : '开启弹幕点单' }}
              </button>
              <button class="btn btn-sm" @click="api('/api/presets/apply', { method: 'POST', body: JSON.stringify({ preset: 'asmr' }) }).then(() => showToast('已启用护耳模式'))">
                一键护耳模式
              </button>
              <button class="btn btn-sm" @click="previewQuietGift">预览护耳礼物气泡</button>
            </div>
          </div>

          <div class="grid-2" style="gap:10px;">
            <div class="field">
              <label>麦克风 / 收音标签</label>
              <input v-model="micLabel" class="input" />
            </div>
            <div class="field">
              <label>助眠心情提示</label>
              <input v-model="moodNote" class="input" />
            </div>
          </div>
          <div class="row" style="justify-content:flex-end;">
            <button class="btn btn-sm btn-primary" @click="saveAsmrMeta">保存状态签文案</button>
          </div>

          <div class="field">
            <label>快捷切换当前触发音</label>
            <div class="row" style="gap:6px; flex-wrap:wrap;">
              <button
                v-for="p in (state.widgets?.asmr?.presets || [])"
                :key="p"
                class="btn btn-sm"
                :class="state.widgets?.asmr?.current_trigger === p ? 'btn-primary' : ''"
                @click="api('/api/widgets/asmr', { method: 'POST', body: JSON.stringify({ action: 'configure', current_trigger: p }) })"
              >{{ p }}</button>
            </div>
          </div>

          <div class="row" style="justify-content:space-between; padding-top:6px; border-top:1px solid var(--hairline);">
            <span class="muted" style="font-size:12.5px;">观众点单队列（{{ (state.widgets?.asmr?.queue || []).length }}）</span>
            <button v-if="(state.widgets?.asmr?.queue || []).length > 0" class="btn btn-sm btn-gold" @click="api('/api/widgets/asmr', { method: 'POST', body: JSON.stringify({ action: 'next' }) })">
              切换下一个点单
            </button>
          </div>
          <div v-for="q in (state.widgets?.asmr?.queue || [])" :key="q.id" class="row" style="justify-content:space-between; padding:6px 10px; border-radius:8px; background:var(--surface-1); border:1px solid var(--hairline);">
            <span style="font-weight:700; font-size:12.5px;">{{ q.user_name }}</span>
            <span class="muted" style="font-size:12.5px;">{{ q.trigger }}</span>
          </div>
        </div>
        <WidgetsView v-else />
      </div>

      <div class="studio-split-right">
        <div class="card col" style="gap:10px;">
          <div class="card-title" style="margin:0;">实时 OBS 舞台预览</div>
          <div class="preview-stage-frame">
            <iframe :key="previewUrl" :src="previewUrl" title="OBS 预览" />
          </div>
          <div class="muted" style="font-size:12px;">独立源地址：<code>{{ copyTargetUrl }}</code></div>
        </div>
      </div>
    </div>
  </div>
</template>
