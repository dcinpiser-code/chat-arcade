<script setup lang="ts">
import { ref } from 'vue'
import { api, showToast, state } from '../api'
import { ListOrdered, ArrowUp, Check, Trash2, Plus } from 'lucide-vue-next'

const keyword = ref(state.queue?.keyword || '排队')
const manualName = ref('')
const manualNote = ref('')

async function toggleQueue() {
  await api('/api/queue/configure', {
    method: 'POST',
    body: JSON.stringify({ enabled: !state.queue?.enabled, keyword: keyword.value }),
  })
  showToast(!state.queue?.enabled ? '已关闭排队' : '已开启弹幕排队')
}

async function saveKeyword() {
  await api('/api/queue/configure', { method: 'POST', body: JSON.stringify({ keyword: keyword.value }) })
  showToast('排队关键词已更新')
}

async function addManual() {
  if (!manualName.value.trim()) return
  await api('/api/queue/add', { method: 'POST', body: JSON.stringify({ display_name: manualName.value, note: manualNote.value }) })
  manualName.value = ''
  manualNote.value = ''
}

async function nextOne() {
  await api('/api/queue/next', { method: 'POST' })
}
async function promote(idx: number) {
  await api('/api/queue/promote', { method: 'POST', body: JSON.stringify({ index: idx }) })
}
async function removeAt(idx: number) {
  await api('/api/queue/remove', { method: 'POST', body: JSON.stringify({ index: idx }) })
}
async function clearAll() {
  if (!window.confirm('确定清空整个排队列表吗？')) return
  await api('/api/queue/clear', { method: 'POST' })
}
</script>

<template>
  <section class="card">
    <div class="row" style="justify-content:space-between; margin-bottom:14px;">
      <div class="card-title" style="margin:0;"><ListOrdered :size="18" /> 弹幕排队姬</div>
      <div class="row">
        <span class="badge" :class="state.queue?.enabled ? 'badge-ok' : 'badge-warn'">
          {{ state.queue?.enabled ? '开放排队中' : '已暂停' }}
        </span>
        <button class="btn btn-primary btn-sm" @click="toggleQueue">
          {{ state.queue?.enabled ? '暂停排队' : '开启排队' }}
        </button>
      </div>
    </div>

    <div class="row" style="margin-bottom:14px;">
      <input v-model="keyword" class="input" style="max-width:180px;" placeholder="关键词" />
      <button class="btn btn-sm" @click="saveKeyword">保存关键词</button>
      <div class="spacer" />
      <button class="btn btn-gold btn-sm" @click="nextOne"><Check :size="14" /> 完成队头（下一位）</button>
      <button class="btn btn-danger btn-sm" @click="clearAll">清空队列</button>
    </div>

    <div class="row" style="margin-bottom:14px;">
      <input v-model="manualName" class="input" style="max-width:200px;" placeholder="手动添加昵称" />
      <input v-model="manualNote" class="input" style="max-width:240px;" placeholder="备注（如：想点歌/开黑）" />
      <button class="btn btn-sm" @click="addManual"><Plus :size="14" /> 添加</button>
    </div>

    <div v-if="!(state.queue?.items || []).length" class="muted">
      暂无排队观众。观众发送「{{ state.queue?.keyword || '排队' }}」或「{{ state.queue?.keyword || '排队' }} 备注」即可加入。
    </div>
    <div v-else class="qlist">
      <div v-for="(it, idx) in state.queue.items" :key="it.index" class="qrow">
        <span class="badge badge-info">#{{ it.index }}</span>
        <strong>{{ it.guard_level ? '⚓ ' : '' }}{{ it.display_name }}</strong>
        <span class="muted">{{ it.note }}</span>
        <div class="spacer" />
        <button v-if="Number(idx) > 0" class="btn btn-sm" @click="promote(Number(idx))" title="置顶"><ArrowUp :size="13" /></button>
        <button class="btn btn-sm btn-danger" @click="removeAt(Number(idx))" title="移除"><Trash2 :size="13" /></button>
      </div>
    </div>
  </section>
</template>

<style scoped>
.qlist { display: flex; flex-direction: column; gap: 8px; }
.qrow {
  display: flex; align-items: center; gap: 10px; padding: 10px 12px;
  border-radius: 12px; background: var(--input-bg); border: 1px solid var(--border);
}
</style>
