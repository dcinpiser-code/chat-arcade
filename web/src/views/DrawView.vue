<script setup lang="ts">
import { computed, ref } from 'vue'
import { api, showToast, state } from '../api'
import { Dices, Users, Save, Trash2 } from 'lucide-vue-next'

const themeWheelPresets = computed(() => state.theme_pack?.wheel_presets || [])

const title = ref('趣味抽签')
const itemsText = ref('猫耳撒娇十秒\n清唱一小段副歌\n给直播间比大爱心\n喝一口水休息一下\n夸夸一位弹幕观众')
const count = ref(1)
const groupCount = ref(2)
const presetName = ref('')

function getItems() {
  return itemsText.value.split('\n').map(s => s.trim()).filter(Boolean)
}

async function doPick() {
  try {
    await api('/api/draw/pick', {
      method: 'POST',
      body: JSON.stringify({ title: title.value, items: getItems(), count: count.value }),
    })
    showToast('抽签结果已同步到 OBS！')
  } catch (e: any) {
    showToast(e.message)
  }
}

async function doGroup() {
  try {
    await api('/api/draw/group', {
      method: 'POST',
      body: JSON.stringify({ title: title.value, items: getItems(), group_count: groupCount.value }),
    })
    showToast('分组完成并已同步到 OBS！')
  } catch (e: any) {
    showToast(e.message)
  }
}

function loadPreset(p: any) {
  title.value = p.name
  itemsText.value = (p.items || []).join('\n')
}

async function savePreset() {
  try {
    await api('/api/draw/preset', {
      method: 'POST',
      body: JSON.stringify({ name: presetName.value || title.value, items: getItems() }),
    })
    presetName.value = ''
    showToast('已保存抽签预设')
  } catch (e: any) {
    showToast(e.message)
  }
}

async function deletePreset(id: string) {
  await api(`/api/draw/preset/${id}`, { method: 'DELETE' })
  showToast('已删除预设')
}

async function clearObs() {
  await api('/api/draw/clear', { method: 'POST' })
}
</script>

<template>
  <div class="grid-2">
    <section class="card">
      <div class="card-title"><Dices :size="18" /> 随机抽签 / 随机分组</div>
      <div v-if="themeWheelPresets.length" class="row" style="gap:6px; margin-bottom:10px; flex-wrap:wrap;">
        <button v-for="wp in themeWheelPresets" :key="wp.name" class="btn btn-sm" @click="title = wp.name; itemsText = (wp.items || []).join('\n')">✨ {{ wp.name }}</button>
      </div>
      <div class="field" style="margin-bottom:10px;">
        <label>标题</label>
        <input v-model="title" class="input" />
      </div>
      <div v-if="themeWheelPresets.length" class="row" style="gap:6px; margin-bottom:10px; flex-wrap:wrap;">
        <button v-for="wp in themeWheelPresets" :key="wp.name" class="btn btn-sm" @click="title = wp.name; itemsText = (wp.items || []).join('\n')">✨ {{ wp.name }}</button>
      </div>
      <div class="field" style="margin-bottom:10px;">
        <label>候选列表（每行一项，可用于点名、节目、小惩罚）</label>
        <textarea v-model="itemsText" rows="8" class="textarea"></textarea>
      </div>
      <div class="grid-2" style="gap:10px; margin-bottom:12px;">
        <div class="field">
          <label>抽取数量</label>
          <input v-model.number="count" type="number" min="1" max="50" class="input" />
        </div>
        <div class="field">
          <label>分组数</label>
          <input v-model.number="groupCount" type="number" min="2" max="8" class="input" />
        </div>
      </div>
      <div class="row">
        <button class="btn btn-primary" @click="doPick"><Dices :size="14" /> 随机抽取</button>
        <button class="btn btn-pink" @click="doGroup"><Users :size="14" /> 随机分组</button>
        <button class="btn" @click="clearObs">清空画面</button>
      </div>
      <div class="row" style="margin-top:14px;">
        <input v-model="presetName" class="input" style="flex:1;" placeholder="保存为新预设名称" />
        <button class="btn btn-sm" @click="savePreset"><Save :size="13" /> 保存预设</button>
      </div>
    </section>

    <div style="display:flex; flex-direction:column; gap:14px;">
      <section class="card">
        <div class="card-title">当前结果（已投送 OBS）</div>
        <div v-if="state.draw?.results?.length" class="row">
          <span v-for="(r, i) in state.draw.results" :key="i" class="res-pill">{{ r }}</span>
        </div>
        <div v-else-if="state.draw?.groups?.length" class="grid-2">
          <div v-for="(g, i) in state.draw.groups" :key="i" class="grp">
            <strong>第 {{ Number(i) + 1 }} 组</strong>
            <div class="muted" style="margin-top:4px;">{{ g.join('、') }}</div>
          </div>
        </div>
        <div v-else class="muted">点击左侧「随机抽取」或「随机分组」开始～</div>
      </section>

      <section class="card">
        <div class="card-title">常用预设</div>
        <div style="display:flex; flex-direction:column; gap:8px;">
          <div v-for="p in state.draw?.presets || []" :key="p.id" class="preset-row">
            <button class="btn btn-sm" @click="loadPreset(p)">载入：{{ p.name }}（{{ p.items.length }} 项）</button>
            <button class="btn btn-sm btn-danger" @click="deletePreset(p.id)"><Trash2 :size="13" /></button>
          </div>
        </div>
      </section>
    </div>
  </div>
</template>

<style scoped>
.res-pill {
  padding: 10px 18px; border-radius: 14px; font-size: 16px; font-weight: 800;
  background: linear-gradient(135deg, rgba(59,167,240,0.24), rgba(244,124,160,0.2));
  border: 1.5px solid var(--brand-sky);
}
.grp { padding: 12px; border-radius: 12px; background: var(--input-bg); border: 1px solid var(--border); }
.preset-row { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
</style>
