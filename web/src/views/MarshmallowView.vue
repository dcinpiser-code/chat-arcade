<script setup lang="ts">
import { ref, computed } from 'vue'
import { state, api, copyText, showToast } from '../api'
import { Mail, Pin, Check, Trash2, Plus, Copy, FileText, Pencil, Save, X, ArrowUp, ArrowDown, RotateCcw } from 'lucide-vue-next'

const manualUser = ref('匿名观众')
const manualText = ref('')
const importText = ref('')
const importSource = ref('外站棉花糖')
const importMode = ref<'paragraph' | 'line'>('paragraph')

const editingId = ref<string | null>(null)
const editUser = ref('')
const editText = ref('')

const disp = computed(() => state.marshmallow?.display || {
  font_size: 22,
  auto_scroll: false,
  scroll_speed: 28,
  scroll_offset: 0,
  fill_viewport: false,
})

async function addManual() {
  if (!manualText.value.trim()) return
  try {
    await api('/api/marshmallow/add', {
      method: 'POST',
      body: JSON.stringify({ user_name: manualUser.value, text: manualText.value }),
    })
    manualText.value = ''
    showToast('已加入棉花糖队列')
  } catch (e: any) { showToast(e.message) }
}

async function importBatch() {
  if (!importText.value.trim()) return
  try {
    const res = await api<{ added: number }>('/api/marshmallow/import', {
      method: 'POST',
      body: JSON.stringify({
        text: importText.value,
        source_label: importSource.value,
        mode: importMode.value,
      }),
    })
    importText.value = ''
    showToast(`已导入 ${res.added} 条棉花糖`)
  } catch (e: any) { showToast(e.message) }
}

function startEdit(it: any) {
  editingId.value = it.id
  editUser.value = it.user_name || ''
  editText.value = it.text || ''
}

async function saveEdit(id: string) {
  if (!editText.value.trim()) return
  try {
    await api('/api/marshmallow/edit', {
      method: 'POST',
      body: JSON.stringify({ id, user_name: editUser.value, text: editText.value }),
    })
    editingId.value = null
    showToast('已更新棉花糖内容')
  } catch (e: any) { showToast(e.message) }
}

async function updateDisplay(patch: Record<string, any>) {
  try {
    await api('/api/marshmallow/display', { method: 'POST', body: JSON.stringify(patch) })
  } catch (e: any) { showToast(e.message) }
}

async function pinCard(id: string) {
  try { await api('/api/marshmallow/pin', { method: 'POST', body: JSON.stringify({ id }) }) } catch (e: any) { showToast(e.message) }
}

async function dismissActive() {
  try { await api('/api/marshmallow/dismiss', { method: 'POST', body: '{}' }) } catch (e: any) { showToast(e.message) }
}

const liveStamps = [
  { id: 'good', label: '好问题', style: 'pink', emoteKey: 'spark' },
  { id: 'cry', label: '破防了', style: 'sky', emoteKey: 'shy' },
  { id: 'note', label: '记小本本', style: 'gold', emoteKey: 'sign' },
  { id: 'hug', label: '贴贴', style: 'rose', emoteKey: 'hug' },
  { id: 'genius', label: '天才', style: 'violet', emoteKey: 'like' },
  { id: 'next', label: '下次一定', style: 'mint', emoteKey: 'milktea' },
]

async function sendStamp(st: { id: string; label: string; style: string; emoteKey: string }) {
  const pack = state.theme_pack || {}
  const ef = pack.emote_map?.[st.emoteKey]
  const emoteUrl = ef && pack.emotes_base_url ? `${pack.emotes_base_url}/${ef}` : ''
  try {
    await api('/api/marshmallow/stamp', {
      method: 'POST',
      body: JSON.stringify({ id: st.id, label: st.label, style: st.style, emote_url: emoteUrl }),
    })
    showToast(`已盖章「${st.label}」`)
  } catch (e: any) { showToast(e.message) }
}

async function clearStamp() {
  try { await api('/api/marshmallow/stamp/clear', { method: 'POST', body: '{}' }) } catch (e: any) { showToast(e.message) }
}

async function removeItem(id: string) {
  try { await api('/api/marshmallow/remove', { method: 'POST', body: JSON.stringify({ id }) }) } catch (e: any) { showToast(e.message) }
}

async function clearAll() {
  if (!window.confirm('清空待读棉花糖队列？')) return
  try { await api('/api/marshmallow/clear', { method: 'POST', body: '{}' }) } catch (e: any) { showToast(e.message) }
}

function copyObsUrl() {
  copyText(`${location.origin}/overlay/marshmallow`, '已复制棉花糖 OBS 独立源地址！')
}
</script>

<template>
  <div class="stack">
    <section class="card">
      <div class="card-title"><Mail :size="18" /> 观众棉花糖提问箱（支持 5000 字长信 & 提词器）</div>
      <div class="row" style="justify-content:space-between; flex-wrap:wrap; gap:10px; margin-bottom:12px;">
        <div class="muted" style="font-size:13px;">
          观众发 <code>{{ (state.marshmallow?.config?.keywords || ['提问','棉花糖']).join(' / ') }} 内容</code> 自动入箱；支持外站长信批量导入、在线编辑与 OBS 提词器遥控。
        </div>
        <button class="btn btn-sm" @click="copyObsUrl"><Copy :size="13" /> 复制棉花糖 OBS 独立源</button>
      </div>

      <div v-if="state.marshmallow?.active_card" class="active-card">
        <div class="row" style="justify-content:space-between; margin-bottom:8px;">
          <span class="badge badge-ok">正在 OBS 朗读 · {{ state.marshmallow.active_card.user_name }}</span>
          <div class="row" style="gap:6px;">
            <button v-if="state.marshmallow?.active_stamp" class="btn btn-sm" @click="clearStamp">清除印章</button>
            <button class="btn btn-sm btn-primary" @click="dismissActive"><Check :size="13" /> 读完了，下一条</button>
          </div>
        </div>
        <div style="font-size:15px; font-weight:600; line-height:1.6; white-space:pre-wrap; margin-bottom:10px;">{{ state.marshmallow.active_card.text }}</div>
        <div class="row" style="gap:6px; flex-wrap:wrap;">
          <span class="muted" style="font-size:12px;">实时盖章：</span>
          <button v-for="st in liveStamps" :key="st.id" class="btn btn-sm" @click="sendStamp(st)">{{ st.label }}</button>
        </div>
      </div>

      <!-- OBS Teleprompter Remote -->
      <div class="card" style="background:rgba(92,200,255,0.06); border-color:rgba(92,200,255,0.22); padding:12px 14px; margin-bottom:14px;">
        <div class="row" style="justify-content:space-between; flex-wrap:wrap; gap:10px; margin-bottom:8px;">
          <strong style="font-size:13px;">🎛️ OBS 棉花糖提词器遥控</strong>
          <div class="row" style="gap:6px;">
            <button class="btn btn-sm" @click="updateDisplay({ scroll_offset: Math.max(0, (disp.scroll_offset || 0) - 160) })"><ArrowUp :size="13" /> 上翻</button>
            <button class="btn btn-sm" @click="updateDisplay({ scroll_offset: (disp.scroll_offset || 0) + 160 })"><ArrowDown :size="13" /> 下翻</button>
            <button class="btn btn-sm" @click="updateDisplay({ scroll_offset: 0 })"><RotateCcw :size="13" /> 回到顶部</button>
          </div>
        </div>
        <div class="grid-2" style="gap:10px;">
          <div class="field">
            <label>字号（{{ disp.font_size }}px）</label>
            <input :value="disp.font_size" type="range" min="16" max="42" step="1" @change="updateDisplay({ font_size: Number(($event.target as HTMLInputElement).value) })" />
          </div>
          <div class="field">
            <label>自动滚屏速度（{{ disp.scroll_speed }} px/s）</label>
            <input :value="disp.scroll_speed" type="range" min="12" max="90" step="2" @change="updateDisplay({ scroll_speed: Number(($event.target as HTMLInputElement).value) })" />
          </div>
        </div>
        <div class="row" style="gap:16px; margin-top:8px;">
          <label class="row" style="cursor:pointer; font-size:12.5px;">
            <input type="checkbox" :checked="disp.auto_scroll" @change="updateDisplay({ auto_scroll: ($event.target as HTMLInputElement).checked })" />
            开启 OBS 自动匀速滚屏
          </label>
          <label class="row" style="cursor:pointer; font-size:12.5px;">
            <input type="checkbox" :checked="disp.fill_viewport" @change="updateDisplay({ fill_viewport: ($event.target as HTMLInputElement).checked })" />
            铺满 OBS 视口模式（超长信件推荐）
          </label>
        </div>
      </div>

      <div class="stack" style="gap:8px;">
        <div class="row" style="gap:8px;">
          <input v-model="manualUser" class="input" style="max-width:160px;" placeholder="提问者昵称" />
          <span class="muted tabular" style="font-size:12px; margin-left:auto;">{{ manualText.length }} / 5000 字</span>
        </div>
        <textarea v-model="manualText" rows="4" maxlength="5000" class="textarea" placeholder="手动输入长篇棉花糖/观众来信（支持多段换行，最多 5000 字）…" />
        <div class="row" style="justify-content:flex-end;">
          <button class="btn btn-primary btn-sm" @click="addManual"><Plus :size="14" /> 加入队列</button>
        </div>
      </div>
    </section>

    <section class="card">
      <div class="card-title"><FileText :size="18" /> 外站棉花糖批量导入</div>
      <div class="row" style="gap:12px; margin-bottom:8px; flex-wrap:wrap;">
        <select v-model="importMode" class="select" style="max-width:280px;">
          <option value="paragraph">按空行分段导入（保留长信多段换行，推荐）</option>
          <option value="line">按单行逐条导入</option>
        </select>
        <input v-model="importSource" class="input" style="max-width:180px;" placeholder="来源标签" />
      </div>
      <textarea v-model="importText" rows="4" class="textarea" placeholder="从 Marshmallow / 提问箱 / 邮箱复制粘贴长信或批量提问…"></textarea>
      <div class="row" style="margin-top:8px; justify-content:flex-end;">
        <button class="btn btn-primary btn-sm" @click="importBatch">批量导入</button>
      </div>
    </section>

    <section class="card">
      <div class="row" style="justify-content:space-between; margin-bottom:10px;">
        <div class="card-title" style="margin:0;">待读队列（{{ state.marshmallow?.items?.length || 0 }}） · 已读 {{ state.marshmallow?.done_count || 0 }}</div>
        <button class="btn btn-sm btn-danger" @click="clearAll">清空队列</button>
      </div>
      <div v-if="!(state.marshmallow?.items || []).length" class="muted">暂无待读棉花糖</div>
      <div class="stack" style="gap:8px;">
        <div v-for="it in (state.marshmallow?.items || [])" :key="it.id" class="q-item">
          <div style="flex:1; min-width:0;">
            <template v-if="editingId === it.id">
              <div class="row" style="gap:6px; margin-bottom:6px;">
                <input v-model="editUser" class="input" style="max-width:160px;" placeholder="昵称" />
                <button class="btn btn-sm btn-primary" @click="saveEdit(it.id)"><Save :size="12" /> 保存</button>
                <button class="btn btn-sm" @click="editingId = null"><X :size="12" /> 取消</button>
              </div>
              <textarea v-model="editText" rows="4" maxlength="5000" class="textarea" />
            </template>
            <template v-else>
              <div style="font-size:12px;" class="muted">{{ it.user_name }} · {{ it.keyword }} · {{ (it.text || '').length }} 字</div>
              <div style="font-weight:600; margin-top:4px; white-space:pre-wrap; word-break:break-word; line-height:1.5;">{{ it.text }}</div>
            </template>
          </div>
          <div v-if="editingId !== it.id" class="row" style="gap:6px; align-self:flex-start;">
            <button class="btn btn-sm btn-primary" @click="pinCard(it.id)"><Pin :size="13" /> 上屏</button>
            <button class="btn btn-sm" @click="startEdit(it)" title="编辑内容"><Pencil :size="13" /></button>
            <button class="btn btn-sm btn-danger" @click="removeItem(it.id)"><Trash2 :size="13" /></button>
          </div>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.stack { display: flex; flex-direction: column; gap: 14px; }
.active-card { padding: 14px; border-radius: 12px; background: rgba(92,200,255,0.1); border: 1px solid rgba(92,200,255,0.3); margin-bottom: 12px; }
.q-item { display: flex; align-items: flex-start; gap: 10px; padding: 10px 12px; border-radius: 10px; background: rgba(255,255,255,0.03); border: 1px solid var(--border); }
</style>
