<script setup lang="ts">
import { computed, ref } from 'vue'
import { api, copyText, showToast, state } from '../api'
import { Cloud, Plus, RotateCcw, Copy, MonitorPlay, X } from 'lucide-vue-next'

const newTag = ref('')
const origin = computed(() => location.origin)
const metrics = computed(() => state.impression?.metrics || {})
const words = computed(() => state.impression?.words || [])

function fontSizeFor(weight: number) {
  const maxW = Math.max(...words.value.map((w: any) => w.weight), 1)
  const ratio = weight / maxW
  return `${Math.round(14 + ratio * 18)}px`
}

async function addTag() {
  if (!newTag.value.trim()) return
  await api('/api/impression/tag', { method: 'POST', body: JSON.stringify({ tag: newTag.value, weight: 5 }) })
  newTag.value = ''
}

async function removeTag(tag: string) {
  await api('/api/impression/remove-tag', { method: 'POST', body: JSON.stringify({ tag }) })
}

async function resetSession() {
  if (!window.confirm('确定清零本场统计数据与印象词云吗？')) return
  await api('/api/impression/reset', { method: 'POST' })
  showToast('已重置本场数据与词云')
}

async function pushToOverlay() {
  await api('/api/settings', { method: 'PUT', body: JSON.stringify({ active_view: 'wordcloud' }) })
  showToast('已将主播印象词云投送到 OBS 总画面！')
}

const hlLabel = ref('')
async function addHighlight() {
  try {
    const item = await api<{ offset_str: string }>('/api/session/highlight', {
      method: 'POST',
      body: JSON.stringify({ label: hlLabel.value }),
    })
    hlLabel.value = ''
    showToast(`已打点 @ ${item.offset_str}`)
  } catch (e: any) { showToast(e.message) }
}
async function delHighlight(hid: string) {
  await api(`/api/session/highlight/${hid}`, { method: 'DELETE' })
}
async function resetReport() {
  await api('/api/session/reset', { method: 'POST', body: '{}' })
  showToast('已重置本场复盘与打点计时')
}
</script>

<template>
  <div class="stack">
    <section class="card">
      <div class="row" style="justify-content:space-between; margin-bottom:14px;">
        <div class="card-title" style="margin:0;"><Cloud :size="18" /> 主播印象词云 & 本场实时数据</div>
        <div class="row">
          <button class="btn btn-sm btn-primary" @click="pushToOverlay"><MonitorPlay :size="14" /> 投送总画面</button>
          <button class="btn btn-sm" @click="copyText(`${origin}/overlay/wordcloud`, '已复制印象词云独立 OBS 地址')">
            <Copy :size="13" /> 词云独立地址
          </button>
          <button class="btn btn-sm btn-danger" @click="resetSession"><RotateCcw :size="13" /> 重置本场</button>
        </div>
      </div>

      <div class="grid-4 tabular">
        <div class="stat-box">
          <div class="muted">本场弹幕总数</div>
          <div class="stat-num">{{ metrics.danmaku_count || 0 }}</div>
        </div>
        <div class="stat-box">
          <div class="muted">活跃互动观众 (UV)</div>
          <div class="stat-num">{{ metrics.active_viewers || 0 }}</div>
        </div>
        <div class="stat-box">
          <div class="muted">礼物数 / SC / 上舰</div>
          <div class="stat-num">{{ metrics.gift_count || 0 }} / {{ metrics.sc_count || 0 }} / {{ metrics.guard_count || 0 }}</div>
        </div>
        <div class="stat-box">
          <div class="muted">进房 / 新增关注</div>
          <div class="stat-num">{{ metrics.enter_count || 0 }} / {{ metrics.follow_count || 0 }}</div>
        </div>
      </div>
    </section>

    <div class="grid-2">
      <section class="card">
        <div class="card-title">☁️ 实时印象气泡云（发「印象 词」主动贴标签）</div>
        <div class="row" style="margin-bottom:12px;">
          <input v-model="newTag" class="input" style="flex:1;" placeholder="手动添加印象标签（如：歌回神仙）" @keyup.enter="addTag" />
          <button class="btn btn-sm btn-primary" @click="addTag"><Plus :size="14" /> 添加</button>
        </div>

        <div v-if="!words.length" class="muted">等待弹幕汇集热词…可在右上角模拟弹幕点「16条主播印象」立即查看效果。</div>
        <div v-else class="cloud">
          <span
            v-for="w in words"
            :key="w.text"
            class="word-pill"
            :class="{ explicit: w.explicit }"
            :style="{ fontSize: fontSizeFor(w.weight) }"
          >
            {{ w.explicit ? '✨ ' : '' }}{{ w.text }}
            <small class="tabular">×{{ w.weight }}</small>
            <button class="del-x" @click="removeTag(w.text)" title="隐藏该词"><X :size="11" /></button>
          </span>
        </div>
      </section>

      <section class="card">
        <div class="card-title">🏆 本场高能互动陪伴榜 Top 10</div>
        <div v-if="!(state.impression?.top_companions || []).length" class="muted">暂无互动排行数据。</div>
        <div v-else class="rank-list tabular">
          <div v-for="(u, i) in state.impression.top_companions" :key="i" class="rank-row">
            <span class="badge" :class="Number(i) < 3 ? 'badge-warn' : 'badge-info'">#{{ Number(i) + 1 }}</span>
            <strong>{{ u.display_name }}</strong>
            <div class="spacer" />
            <span class="muted">热度 {{ u.score }}</span>
          </div>
        </div>
      </section>
    </div>
    <section class="card">
      <div class="row" style="justify-content:space-between; margin-bottom:12px;">
        <div class="card-title" style="margin:0;">🎬 下播复盘战报 & 高能切片打点（已开播 {{ state.session_report?.duration_str || '00:00:00' }}）</div>
        <div class="row" style="gap:6px;">
          <a class="btn btn-sm btn-primary" href="/api/session/report/markdown" download="chat-arcade-stream-report.md">导出复盘战报 (.md)</a>
          <a class="btn btn-sm" href="/api/session/highlights/srt" download="chat-arcade-highlights.srt">导出剪映/PR 打点 (.srt)</a>
          <button class="btn btn-sm" @click="resetReport">重置计时</button>
        </div>
      </div>
      <div class="row" style="gap:8px; margin-bottom:10px;">
        <input v-model="hlLabel" class="input" placeholder="输入高能切片备注（留空默认手动打点，也可按 Ctrl+Shift+M）…" @keyup.enter="addHighlight" />
        <button class="btn btn-sm btn-primary" @click="addHighlight"><Plus :size="14" /> 手动打点</button>
      </div>
      <div v-if="!(state.session_report?.highlights?.length)" class="muted">暂无打点。弹幕高能刷屏（666/草/笑死等）、大航海或高额 SC 会自动打点，也可随时手动打点。</div>
      <div v-else class="col" style="gap:6px; max-height:220px; overflow:auto;">
        <div v-for="h in state.session_report.highlights" :key="h.id" class="row" style="justify-content:space-between; padding:6px 10px; border-radius:8px; background:rgba(255,255,255,0.03);">
          <div class="row" style="gap:8px;">
            <code class="tabular">{{ h.offset_str }}</code>
            <span class="badge">{{ h.kind }}</span>
            <span>{{ h.label }}</span>
            <span v-if="h.sample_text" class="muted">“{{ h.sample_text }}”</span>
          </div>
          <button class="btn btn-sm" @click="delHighlight(h.id)"><X :size="12" /></button>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.stack { display: flex; flex-direction: column; gap: 16px; }
.stat-box { padding: 14px; border-radius: 14px; background: var(--input-bg); border: 1px solid var(--border); }
.stat-num { font-size: 24px; font-weight: 900; margin-top: 4px; color: var(--brand-sky); }
[data-mode='light'] .stat-num { color: #1d67b5; }
.cloud { display: flex; flex-wrap: wrap; gap: 9px; align-items: center; padding: 8px 0; }
.word-pill {
  display: inline-flex; align-items: center; gap: 5px;
  padding: 5px 13px; border-radius: 999px; font-weight: 800;
  background: var(--input-bg); border: 1.5px solid var(--border);
}
.word-pill.explicit {
  background: linear-gradient(135deg, rgba(59,167,240,0.22), rgba(244,124,160,0.2));
  border-color: var(--brand-sky);
}
.word-pill small { font-size: 11px; opacity: 0.75; }
.del-x { border: 0; background: transparent; color: var(--text-muted); cursor: pointer; padding: 0 2px; display: inline-flex; }
.del-x:hover { color: #ff8e8e; }
.rank-list { display: flex; flex-direction: column; gap: 8px; }
.rank-row { display: flex; align-items: center; gap: 10px; padding: 8px 12px; border-radius: 12px; background: var(--input-bg); }
</style>
