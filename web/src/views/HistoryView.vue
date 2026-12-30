<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { api, showToast } from '../api'
import { History, Download, Trash2 } from 'lucide-vue-next'

const history = ref<any[]>([])

async function load() {
  history.value = await api('/api/raffle/history')
}

function fmt(ms: number) {
  if (!ms) return ''
  return new Date(ms).toLocaleString('zh-CN')
}

async function clearAll() {
  if (!window.confirm('确定清空本地抽奖历史记录吗？')) return
  await api('/api/raffle/history', { method: 'DELETE' })
  history.value = []
  showToast('已清空历史记录')
}

onMounted(load)
</script>

<template>
  <section class="card">
    <div class="row" style="justify-content:space-between; margin-bottom:14px;">
      <div class="card-title" style="margin:0;"><History :size="18" /> 抽奖历史记录（仅存本机）</div>
      <div class="row">
        <a class="btn btn-primary btn-sm" href="/api/raffle/export" download>
          <Download :size="14" /> 导出 CSV
        </a>
        <button class="btn btn-danger btn-sm" @click="clearAll"><Trash2 :size="14" /> 清空</button>
      </div>
    </div>

    <div v-if="!history.length" class="muted">暂无抽奖记录。</div>
    <div v-else style="overflow-x:auto;">
      <table class="tbl">
        <thead>
          <tr>
            <th>时间</th>
            <th>标题</th>
            <th>关键词</th>
            <th>参与人数</th>
            <th>中奖名单</th>
            <th>备注</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(rec, i) in history" :key="i">
            <td>{{ fmt(rec.drawn_at) }}</td>
            <td><strong>{{ rec.title }}</strong></td>
            <td><code>{{ rec.keyword }}</code></td>
            <td>{{ rec.participant_count }}</td>
            <td>{{ (rec.winners || []).join('、') || '无' }}</td>
            <td>{{ rec.reroll ? `重抽（${rec.reroll_reason || '手动'}）` : '首次开奖' }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>

<style scoped>
.tbl { width: 100%; border-collapse: collapse; font-size: 13px; }
.tbl th, .tbl td { padding: 10px 12px; border-bottom: 1px solid var(--border); text-align: left; }
.tbl th { color: var(--text-muted); font-size: 12px; }
</style>
