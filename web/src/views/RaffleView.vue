<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { api, showToast, state } from '../api'
import { Gift, Play, Square, Trophy, RotateCcw, Ban, ChevronDown, ChevronUp } from 'lucide-vue-next'

const title = ref(state.raffle?.config?.title || '直播间弹幕抽奖')
const keyword = ref(state.raffle?.config?.keyword || '抽奖')
const winnerCount = ref(state.raffle?.config?.winner_count || 1)
const durationSec = ref(state.raffle?.config?.duration_sec ?? 60)
const matchMode = ref(state.raffle?.config?.match_mode || 'contains')
const minMedal = ref(state.raffle?.config?.min_medal_level || 0)
const guardOnly = ref(!!state.raffle?.config?.guard_only)
const noRepeat = ref(state.raffle?.config?.no_repeat_winners ?? true)
const excludeText = ref((state.raffle?.config?.exclude_names || []).join('\n'))
const rerollReason = ref('')
const showAdv = ref(false)

let hydrated = false
watch(
  () => state.raffle?.config,
  (c) => {
    if (!hydrated && c && c.title) {
      title.value = c.title || '直播间弹幕抽奖'
      keyword.value = c.keyword || '抽奖'
      winnerCount.value = c.winner_count || 1
      durationSec.value = c.duration_sec ?? 60
      matchMode.value = c.match_mode || 'contains'
      minMedal.value = c.min_medal_level || 0
      guardOnly.value = !!c.guard_only
      noRepeat.value = c.no_repeat_winners ?? true
      excludeText.value = (c.exclude_names || []).join('\n')
      hydrated = true
    }
  },
  { deep: true },
)

const rf = computed(() => state.raffle || {})
const stateLabel = computed(() => {
  const map: Record<string, string> = {
    idle: '未开始',
    collecting: '收集中（弹幕参与中）',
    drawing: '已截止（等待开奖）',
    completed: '已开奖',
    cancelled: '已取消',
  }
  return map[rf.value.state] || rf.value.state
})

async function startRaffle() {
  try {
    await api('/api/raffle/start', {
      method: 'POST',
      body: JSON.stringify({
        title: title.value,
        keyword: keyword.value,
        winner_count: winnerCount.value,
        duration_sec: durationSec.value,
        match_mode: matchMode.value,
        min_medal_level: minMedal.value,
        guard_only: guardOnly.value,
        no_repeat_winners: noRepeat.value,
        exclude_names: excludeText.value,
      }),
    })
    showToast('抽奖已开始！观众发送关键词即可参与')
  } catch (e: any) {
    showToast(e.message)
  }
}

async function stopCollect() {
  await api('/api/raffle/stop', { method: 'POST' })
}

async function drawNow(isReroll = false) {
  try {
    await api('/api/raffle/draw', {
      method: 'POST',
      body: JSON.stringify({ reason: isReroll ? rerollReason.value : undefined }),
    })
    showToast(isReroll ? '已重新抽取并记录原因' : '开奖完成 🎉')
    rerollReason.value = ''
  } catch (e: any) {
    showToast(e.message)
  }
}

async function cancelRaffle() {
  if (!window.confirm('确定取消本场抽奖吗？')) return
  await api('/api/raffle/cancel', { method: 'POST' })
}

async function resetRaffle() {
  await api('/api/raffle/reset', { method: 'POST' })
}

async function clearPast() {
  if (!window.confirm('清除已中奖名单后，之前中过奖的观众可再次中奖，确定吗？')) return
  await api('/api/raffle/clear-past', { method: 'POST' })
  showToast('已清除历史防重复名单')
}
</script>

<template>
  <div class="stack">
    <section class="card">
      <div class="row" style="justify-content:space-between; margin-bottom:14px;">
        <div class="card-title" style="margin:0;"><Gift :size="18" /> 弹幕抽奖控制台</div>
        <span class="badge" :class="rf.state === 'collecting' ? 'badge-ok' : rf.state === 'completed' ? 'badge-info' : 'badge-warn'">
          {{ stateLabel }}
        </span>
      </div>

      <div v-if="rf.identity_warning" class="notice" style="margin-bottom:12px;">
        ⚠️ {{ rf.identity_warning }}
      </div>

      <div class="grid-3">
        <div class="field">
          <label>活动标题</label>
          <input v-model="title" class="input" placeholder="例如：圣诞小礼物抽奖" />
        </div>
        <div class="field">
          <label>参与关键词（观众发此弹幕）</label>
          <input v-model="keyword" class="input" placeholder="例如：抽奖" />
        </div>
        <div class="grid-2" style="gap:10px;">
          <div class="field">
            <label>中奖人数</label>
            <input v-model.number="winnerCount" type="number" min="1" max="100" class="input" />
          </div>
          <div class="field">
            <label>倒计时（秒，0=手动）</label>
            <input v-model.number="durationSec" type="number" min="0" max="3600" class="input" />
          </div>
        </div>
      </div>

      <div style="margin-top:12px;">
        <button class="btn btn-sm" @click="showAdv = !showAdv">
          <ChevronUp v-if="showAdv" :size="14" /><ChevronDown v-else :size="14" /> 高级筛选规则
        </button>
      </div>

      <div v-if="showAdv" class="grid-2" style="margin-top:12px; padding:14px; border-radius:14px; background:var(--input-bg);">
        <div class="field">
          <label>关键词匹配方式</label>
          <select v-model="matchMode" class="select">
            <option value="contains">包含关键词即可</option>
            <option value="exact">完全匹配关键词</option>
          </select>
        </div>
        <div class="field">
          <label>最低粉丝牌等级（0 = 不限）</label>
          <input v-model.number="minMedal" type="number" min="0" max="40" class="input" />
        </div>
        <div class="field">
          <label>排除名单（每行一个昵称或 UID）</label>
          <textarea v-model="excludeText" rows="3" class="textarea" placeholder="房管或小号昵称"></textarea>
        </div>
        <div class="field" style="justify-content:center; gap:10px;">
          <label class="row" style="cursor:pointer; color:var(--text);">
            <input type="checkbox" v-model="guardOnly" /> 仅大航海（舰长/提督/总督）可参与
          </label>
          <label class="row" style="cursor:pointer; color:var(--text);">
            <input type="checkbox" v-model="noRepeat" /> 禁止本会话重复中奖（已记录 {{ rf.past_winner_count || 0 }} 人）
          </label>
          <button class="btn btn-sm" style="align-self:flex-start;" @click="clearPast">清空防重复名单</button>
        </div>
      </div>

      <div class="row" style="margin-top:16px;">
        <button class="btn btn-primary" @click="startRaffle"><Play :size="14" /> 开始收集</button>
        <button class="btn" :disabled="rf.state !== 'collecting'" @click="stopCollect"><Square :size="14" /> 截止收集</button>
        <button class="btn btn-gold" :disabled="!['collecting','drawing'].includes(rf.state)" @click="drawNow(false)">
          <Trophy :size="14" /> 立即开奖
        </button>
        <button class="btn btn-danger" :disabled="!['collecting','drawing'].includes(rf.state)" @click="cancelRaffle">
          <Ban :size="14" /> 取消
        </button>
        <button class="btn" @click="resetRaffle"><RotateCcw :size="14" /> 重置</button>
      </div>
      <div class="muted" style="margin-top:8px;">
        公平性声明：使用系统加密随机源抽取，严格按 UID 去重；礼物不增加中奖概率。
      </div>
    </section>

    <div class="grid-2">
      <section class="card">
        <div class="card-title">当前参与人数：{{ rf.participant_count || 0 }}</div>
        <div v-if="!(rf.participants_preview || []).length" class="muted">等待观众发送「{{ rf.config?.keyword || keyword }}」…</div>
        <div v-else class="chips">
          <span v-for="(p, i) in rf.participants_preview" :key="i" class="chip">
            {{ p.guard_level ? '⚓ ' : '' }}{{ p.display_name }}
          </span>
        </div>
      </section>

      <section class="card">
        <div class="card-title"><Trophy :size="18" style="color:var(--brand-gold)" /> 中奖结果</div>
        <div v-if="!(rf.winners || []).length" class="muted">尚未开奖。</div>
        <div v-else>
          <div class="winners">
            <div v-for="(w, i) in rf.winners" :key="i" class="winner-pill">
              🎉 {{ w.display_name }}
            </div>
          </div>
          <div class="row" style="margin-top:12px;">
            <input v-model="rerollReason" class="input" style="flex:1;" placeholder="重抽原因（可选，将记录审计日志）" />
            <button class="btn btn-pink btn-sm" @click="drawNow(true)">重新抽取</button>
          </div>
          <div v-if="rf.reroll_logs?.length" class="muted" style="margin-top:8px;">
            已重抽 {{ rf.reroll_logs.length }} 次，原名单已留档。
          </div>
        </div>
      </section>
    </div>
  </div>
</template>

<style scoped>
.stack { display: flex; flex-direction: column; gap: 18px; }
.chips { display: flex; flex-wrap: wrap; gap: 7px; max-height: 220px; overflow-y: auto; }
.chip { padding: 4px 10px; border-radius: 999px; background: var(--input-bg); border: 1px solid var(--border); font-size: 12.5px; }
.winners { display: flex; flex-wrap: wrap; gap: 10px; }
.winner-pill {
  padding: 10px 16px; border-radius: 14px;
  background: linear-gradient(135deg, rgba(245, 185, 66, 0.28), rgba(244, 124, 160, 0.22));
  border: 1.5px solid var(--brand-gold);
  font-size: 16px; font-weight: 800;
}
</style>
