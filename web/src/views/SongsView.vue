<script setup lang="ts">
import { computed, ref } from 'vue'
import { api, copyText, showToast, state } from '../api'
import { Music, SkipForward, ArrowUp, Trash2, Plus, Copy, MonitorPlay, BookOpen } from 'lucide-vue-next'

const manualTitle = ref('')
const manualArtist = ref('')
const showRepModal = ref(false)
const repertoire = ref<any[]>([])

const cfg = computed(() => state.songs?.config || {})
const origin = computed(() => location.origin)

async function patchConfig(patch: Record<string, any>) {
  try {
    await api('/api/songs/config', { method: 'POST', body: JSON.stringify(patch) })
    showToast('点歌设置已更新')
  } catch (e: any) {
    showToast(e.message)
  }
}

async function addManual() {
  if (!manualTitle.value.trim()) return
  try {
    await api('/api/songs/add', {
      method: 'POST',
      body: JSON.stringify({ title: manualTitle.value, artist: manualArtist.value }),
    })
    manualTitle.value = ''
    manualArtist.value = ''
  } catch (e: any) {
    showToast(e.message)
  }
}

async function playNext() {
  await api('/api/songs/next', { method: 'POST' })
}
async function promote(id: string) {
  await api('/api/songs/promote', { method: 'POST', body: JSON.stringify({ id }) })
}
async function removeSong(id: string) {
  await api('/api/songs/remove', { method: 'POST', body: JSON.stringify({ id }) })
}
async function clearAll() {
  if (!window.confirm('确定清空当前演唱与整个点歌队列吗？')) return
  await api('/api/songs/clear', { method: 'POST' })
}

async function pushOverlay() {
  await api('/api/settings', { method: 'PUT', body: JSON.stringify({ active_view: 'songs' }) })
  showToast('已将 OBS 总画面切换至歌回歌单！')
}

async function openRepertoire() {
  repertoire.value = await api('/api/songs/repertoire')
  showRepModal.value = true
}
async function saveRepertoire() {
  await api('/api/songs/repertoire', { method: 'PUT', body: JSON.stringify(repertoire.value) })
  showRepModal.value = false
  showToast('拿手曲库已保存！')
}
</script>

<template>
  <div class="stack">
    <section class="card">
      <div class="row" style="justify-content:space-between;">
        <div class="card-title" style="margin:0;"><Music :size="18" /> 歌回点歌姬</div>
        <div class="row">
          <button class="btn btn-sm" @click="openRepertoire">
            <BookOpen :size="14" /> 编辑曲库（{{ state.songs?.repertoire_count || 0 }} 首）
          </button>
          <button class="btn btn-sm" @click="pushOverlay"><MonitorPlay :size="14" /> 投送总画面</button>
          <button class="btn btn-sm" @click="copyText(`${origin}/overlay/songs`, '已复制歌单独立 OBS 地址')">
            <Copy :size="13" /> 独立地址
          </button>
          <button class="btn btn-primary btn-sm" @click="patchConfig({ enabled: !cfg.enabled })">
            {{ cfg.enabled ? '暂停观众点歌' : '开启观众点歌' }}
          </button>
        </div>
      </div>

      <div class="row" style="margin-top:12px; gap:16px;">
        <span class="badge" :class="cfg.enabled ? 'badge-ok' : 'badge-warn'">
          {{ cfg.enabled ? `接收弹幕「${cfg.keyword || '点歌'} 歌名」中` : '点歌已暂停' }}
        </span>
        <label class="row" style="font-size:13px; cursor:pointer;">
          <input type="checkbox" :checked="cfg.guard_priority" @change="patchConfig({ guard_priority: ($event.target as HTMLInputElement).checked })" />
          舰长点歌自动优先排前
        </label>
        <label class="row" style="font-size:13px; cursor:pointer;">
          <input type="checkbox" :checked="cfg.allow_outside_repertoire" @change="patchConfig({ allow_outside_repertoire: ($event.target as HTMLInputElement).checked })" />
          允许点曲库外的歌
        </label>
      </div>
    </section>

    <div class="grid-2">
      <section class="card">
        <div class="row" style="justify-content:space-between; margin-bottom:12px;">
          <div class="card-title" style="margin:0;">🎤 正在演唱</div>
          <div class="row">
            <button class="btn btn-gold btn-sm" @click="playNext">
              <SkipForward :size="14" /> 切下一首
            </button>
            <button class="btn btn-danger btn-sm" @click="clearAll">清空</button>
          </div>
        </div>

        <div v-if="state.songs?.current_song" class="now-box">
          <div style="font-size:20px; font-weight:900;">
            🎵 {{ state.songs.current_song.title }}
            <span v-if="state.songs.current_song.artist" class="muted" style="font-size:14px;">— {{ state.songs.current_song.artist }}</span>
          </div>
          <div class="muted" style="margin-top:4px;">
            点歌人：{{ state.songs.current_song.requester }}
            <span v-if="state.songs.current_song.priority" class="badge badge-warn" style="margin-left:6px;">⚓ 舰长点歌</span>
          </div>
        </div>
        <div v-else class="muted" style="padding:16px 0;">当前未在演唱，点「切下一首」把队列第一首推上舞台～</div>

        <div class="row" style="margin-top:14px;">
          <input v-model="manualTitle" class="input" style="flex:1;" placeholder="手动添加歌名" @keyup.enter="addManual" />
          <input v-model="manualArtist" class="input" style="width:130px;" placeholder="歌手（可选）" @keyup.enter="addManual" />
          <button class="btn btn-sm btn-primary" @click="addManual"><Plus :size="14" /> 加歌</button>
        </div>
      </section>

      <section class="card">
        <div class="row" style="justify-content:space-between; margin-bottom:12px;">
          <div class="card-title" style="margin:0;">待唱队列（{{ state.songs?.queue?.length || 0 }}）</div>
          <span class="muted">本场已唱 {{ state.songs?.sung_count || 0 }} 首</span>
        </div>

        <div v-if="!(state.songs?.queue || []).length" class="muted">
          队列空空如也～观众发送「{{ cfg.keyword || '点歌' }} 恋爱循环」即可加入，发送「{{ cfg.cancel_keyword || '取消点歌' }}」可撤回。
        </div>
        <div v-else class="qlist">
          <div v-for="(s, idx) in state.songs.queue" :key="s.id" class="qrow">
            <span class="badge" :class="s.priority ? 'badge-warn' : 'badge-info'">
              {{ s.priority ? '⚓' : '#' + s.index }}
            </span>
            <div>
              <strong>{{ s.title }}</strong>
              <span v-if="s.artist" class="muted"> · {{ s.artist }}</span>
              <div class="muted">点歌：{{ s.requester }} {{ s.in_repertoire ? '· 拿手曲' : '' }}</div>
            </div>
            <div class="spacer" />
            <button v-if="Number(idx) > 0" class="btn btn-sm" @click="promote(s.id)" title="置顶"><ArrowUp :size="13" /></button>
            <button class="btn btn-sm btn-danger" @click="removeSong(s.id)" title="移除"><Trash2 :size="13" /></button>
          </div>
        </div>
      </section>
    </div>

    <div v-if="showRepModal" class="modal-backdrop" @click.self="showRepModal = false">
      <div class="card" style="width:640px; max-width:95vw; max-height:85vh; overflow-y:auto;">
        <div class="card-title">编辑主播拿手曲库</div>
        <div v-for="(item, idx) in repertoire" :key="idx" class="grid-3" style="gap:8px; margin-bottom:8px;">
          <input v-model="item.title" class="input" placeholder="歌名" />
          <input v-model="item.artist" class="input" placeholder="原唱/歌手" />
          <div class="row" style="flex-wrap:nowrap;">
            <input :value="Array.isArray(item.tags) ? item.tags.join(',') : item.tags" @input="item.tags = ($event.target as HTMLInputElement).value.split(',')" class="input" placeholder="标签(逗号分隔)" />
            <button class="btn btn-sm btn-danger" @click="repertoire.splice(Number(idx), 1)"><Trash2 :size="13" /></button>
          </div>
        </div>
        <div class="row" style="margin-top:12px;">
          <button class="btn btn-sm" @click="repertoire.push({ title: '', artist: '', tags: [] })">新增曲目</button>
          <div class="spacer" />
          <button class="btn btn-sm" @click="showRepModal = false">取消</button>
          <button class="btn btn-primary btn-sm" @click="saveRepertoire">保存曲库</button>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.stack { display: flex; flex-direction: column; gap: 16px; }
.now-box {
  padding: 16px; border-radius: 16px;
  background: linear-gradient(135deg, rgba(59,167,240,0.2), rgba(244,124,160,0.18));
  border: 1.5px solid var(--brand-sky);
}
.qlist { display: flex; flex-direction: column; gap: 8px; max-height: 320px; overflow-y: auto; }
.qrow { display: flex; align-items: center; gap: 10px; padding: 9px 12px; border-radius: 12px; background: var(--input-bg); border: 1px solid var(--border); }
.modal-backdrop { position: fixed; inset: 0; background: rgba(6,12,26,0.72); display: flex; align-items: center; justify-content: center; z-index: 1000; }
</style>
