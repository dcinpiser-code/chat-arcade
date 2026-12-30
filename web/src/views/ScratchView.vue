<script setup lang="ts">
import { computed, ref } from 'vue'
import { api, copyText, showToast, state } from '../api'
import StudioIcon from '../components/StudioIcon.vue'

const allScratchPresets = computed(() => [
  ...(state.theme_pack?.scratch_presets || []),
  ...(state.scratch?.presets || []),
])

const title = ref(state.scratch?.title || '神秘星光刮刮乐')
const prizeText = ref(state.scratch?.prize_text || '解锁「歌回加唱一首」+ 全场手写祝福 ✨')
const prizeSub = ref(state.scratch?.prize_sub || '全员发「刮」或「刮1~20」一起刮开涂层！')
const origin = location.origin

async function startScratch() {
  try {
    await api('/api/scratch/start', {
      method: 'POST',
      body: JSON.stringify({ title: title.value, prize_text: prizeText.value, prize_sub: prizeSub.value }),
    })
    showToast('已开启全员弹幕刮刮乐并投送 OBS！')
  } catch (e: any) { showToast(e.message) }
}

async function manualScratch() {
  try {
    await api('/api/scratch/scratch', { method: 'POST', body: JSON.stringify({ user_name: '主播' }) })
  } catch (e: any) { showToast(e.message) }
}

async function revealAll() {
  try {
    await api('/api/scratch/reveal', { method: 'POST', body: '{}' })
    showToast('已揭晓刮刮乐大奖！')
  } catch (e: any) { showToast(e.message) }
}

async function resetScratch() {
  try {
    await api('/api/scratch/reset', { method: 'POST', body: '{}' })
  } catch (e: any) { showToast(e.message) }
}

function loadPreset(p: any) {
  title.value = p.title
  prizeText.value = p.prize_text
  prizeSub.value = p.prize_sub
}
</script>

<template>
  <div class="stack">
    <section class="card spotlight-card">
      <div class="row" style="justify-content:space-between; margin-bottom:12px;">
        <div class="card-title" style="margin:0;"><StudioIcon name="celebration" :size="18" /> 全员弹幕刮刮乐</div>
        <button class="btn btn-sm" @click="copyText(`${origin}/overlay/scratch`, '已复制刮刮乐 OBS 独立源！')">
          <StudioIcon name="copy" :size="13" /> 复制 OBS 独立源
        </button>
      </div>
      <div class="row" style="gap:8px; margin-bottom:12px; flex-wrap:wrap;">
        <button v-for="p in allScratchPresets" :key="p.title" class="btn btn-sm" @click="loadPreset(p)">
          预设：{{ p.title }}
        </button>
      </div>
      <div class="grid-2" style="gap:10px; margin-bottom:12px;">
        <div class="field">
          <label>活动标题</label>
          <input v-model="title" class="input" />
        </div>
        <div class="field">
          <label>副标题提示</label>
          <input v-model="prizeSub" class="input" />
        </div>
      </div>
      <div class="field" style="margin-bottom:12px;">
        <label>刮开后的奖品 / 整活内容</label>
        <input v-model="prizeText" class="input" />
      </div>
      <div class="row" style="gap:8px;">
        <button class="btn btn-primary" @click="startScratch">开启并投送 OBS</button>
        <button class="btn" @click="manualScratch">主播帮刮一下 ({{ state.scratch?.cleared_pct || 0 }}%)</button>
        <button class="btn btn-gold" @click="revealAll">直接全开揭晓</button>
        <button class="btn btn-danger" @click="resetScratch">重置</button>
      </div>
    </section>
  </div>
</template>

<style scoped>
.stack { display: flex; flex-direction: column; gap: 14px; }
</style>
