<script setup lang="ts">
import { ref } from 'vue'
import { api, showToast, state } from '../api'
import { BarChart3, Play, Square, RotateCcw, Plus, Trash2 } from 'lucide-vue-next'

const question = ref('今晚先玩什么呀？')
const options = ref<string[]>(['弹幕抓娃娃', '歌回点歌', '杂谈唠嗑'])
const durationSec = ref(60)
const allowChange = ref(true)

function addOpt() {
  if (options.value.length < 6) options.value.push('')
}
function removeOpt(i: number) {
  if (options.value.length > 2) options.value.splice(i, 1)
}

async function startPoll() {
  try {
    await api('/api/poll/start', {
      method: 'POST',
      body: JSON.stringify({
        question: question.value,
        options: options.value,
        duration_sec: durationSec.value,
        allow_change_vote: allowChange.value,
      }),
    })
    showToast('弹幕投票已开启！')
  } catch (e: any) {
    showToast(e.message)
  }
}

async function stopPoll() {
  await api('/api/poll/stop', { method: 'POST' })
}
async function resetPoll() {
  await api('/api/poll/reset', { method: 'POST' })
}
</script>

<template>
  <div class="grid-2">
    <section class="card">
      <div class="card-title"><BarChart3 :size="18" /> 发起弹幕投票</div>
      <div class="field" style="margin-bottom:10px;">
        <label>投票问题</label>
        <input v-model="question" class="input" />
      </div>
      <div class="field" style="margin-bottom:10px;">
        <label>选项（2–6 个，观众发送编号 1/2/3 或选项文字即可投票）</label>
        <div v-for="(_, i) in options" :key="i" class="row" style="flex-wrap:nowrap;">
          <span class="badge badge-info">{{ i + 1 }}</span>
          <input v-model="options[i]" class="input" :placeholder="`选项 ${i + 1}`" />
          <button v-if="options.length > 2" class="btn btn-sm btn-danger" @click="removeOpt(i)"><Trash2 :size="13" /></button>
        </div>
        <button v-if="options.length < 6" class="btn btn-sm" style="align-self:flex-start; margin-top:4px;" @click="addOpt">
          <Plus :size="13" /> 添加选项
        </button>
      </div>
      <div class="row" style="margin-bottom:12px;">
        <div class="field" style="width:140px;">
          <label>倒计时（秒）</label>
          <input v-model.number="durationSec" type="number" min="0" max="3600" class="input" />
        </div>
        <label class="row" style="margin-top:18px; cursor:pointer; font-size:13px;">
          <input type="checkbox" v-model="allowChange" /> 允许观众改票
        </label>
      </div>
      <div class="row">
        <button class="btn btn-primary" @click="startPoll"><Play :size="14" /> 开始投票</button>
        <button class="btn btn-danger" :disabled="state.poll?.state !== 'active'" @click="stopPoll"><Square :size="14" /> 截止</button>
        <button class="btn" @click="resetPoll"><RotateCcw :size="14" /> 清空</button>
      </div>
    </section>

    <section class="card">
      <div class="row" style="justify-content:space-between; margin-bottom:12px;">
        <div class="card-title" style="margin:0;">实时计票</div>
        <span class="badge badge-info">共 {{ state.poll?.total_votes || 0 }} 票</span>
      </div>
      <div v-if="!(state.poll?.options || []).length" class="muted">等待开启投票…</div>
      <div v-else class="bars">
        <div style="font-weight:800; margin-bottom:6px;">{{ state.poll.question }}</div>
        <div v-for="o in state.poll.options" :key="o.index" class="bar-item">
          <div class="row" style="justify-content:space-between; font-size:13px; margin-bottom:4px;">
            <span><strong>{{ o.index }}.</strong> {{ o.label }} {{ o.is_leading ? '👑' : '' }}</span>
            <span>{{ o.count }} 票（{{ o.percent }}%）</span>
          </div>
          <div class="track">
            <div class="fill" :style="{ width: o.percent + '%' }" />
          </div>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.bars { display: flex; flex-direction: column; gap: 12px; }
.track { height: 14px; border-radius: 999px; background: var(--input-bg); border: 1px solid var(--border); overflow: hidden; }
.fill { height: 100%; background: linear-gradient(90deg, var(--brand-sky), var(--brand-pink)); transition: width 0.25s ease; }
</style>
