<script setup lang="ts">
import { ref } from 'vue'
import { api, showToast } from '../api'
import { X, Send, Sparkles } from 'lucide-vue-next'

defineProps<{ open: boolean }>()
const emit = defineEmits<{ (e: 'close'): void }>()

const uname = ref('蓝蝶小粉丝')
const text = ref('抽奖')
const giftName = ref('小心心')
const giftCount = ref(1)

async function emitEvent(kind: string, extra: Record<string, any> = {}) {
  try {
    await api('/api/simulator/emit', {
      method: 'POST',
      body: JSON.stringify({ kind, data: { uname: uname.value, text: text.value, gift_name: giftName.value, gift_count: giftCount.value, ...extra } }),
    })
  } catch (e: any) {
    showToast(e.message)
  }
}

async function runScenario(scenario: string, count = 12) {
  try {
    await api('/api/simulator/scenario', {
      method: 'POST',
      body: JSON.stringify({ scenario, count }),
    })
    showToast(`已发送「${scenario}」模拟事件 ×${count}`)
  } catch (e: any) {
    showToast(e.message)
  }
}
async function runPlaytest(persona: 'cold_start' | 'tactical_party' | 'peak_crowd') {
  try {
    const res = await api<{ emitted: number; pacing_hint: string }>('/api/simulator/playtest', {
      method: 'POST',
      body: JSON.stringify({ persona }),
    })
    showToast(`${res.pacing_hint}（已发送 ${res.emitted} 条）`)
  } catch (e: any) {
    showToast(e.message)
  }
}
</script>

<template>
  <aside v-if="open" class="sim-drawer">
    <div class="sim-head">
      <div class="row" style="gap:8px;">
        <Sparkles :size="18" style="color: var(--brand-gold)" />
        <strong>AI 拟真观众团演练台</strong>
      </div>
      <button class="btn btn-sm" @click="emit('close')"><X :size="14" /></button>
    </div>

    <div class="muted">不开播也能完整预演全部 13 款小游戏与直播间互动场景。</div>

    <div class="grid-3" style="gap:6px;">
      <button class="btn btn-sm" @click="runPlaytest('cold_start')">🌱 冷启动(6)</button>
      <button class="btn btn-sm btn-primary" @click="runPlaytest('tactical_party')">🧠 策略团(18)</button>
      <button class="btn btn-sm btn-gold" @click="runPlaytest('peak_crowd')">🔥 百人潮(40)</button>
    </div>

    <div class="field">
      <label>观众昵称</label>
      <input v-model="uname" class="input" />
    </div>
    <div class="field">
      <label>弹幕内容</label>
      <div class="row" style="flex-wrap:nowrap;">
        <input v-model="text" class="input" @keyup.enter="emitEvent('danmaku')" />
        <button class="btn btn-primary btn-sm" @click="emitEvent('danmaku')"><Send :size="14" /></button>
      </div>
    </div>

    <div class="grid-2" style="gap:8px;">
      <div class="field">
        <label>礼物名称</label>
        <input v-model="giftName" class="input" />
      </div>
      <div class="field">
        <label>数量</label>
        <input v-model.number="giftCount" type="number" min="1" max="99" class="input" />
      </div>
    </div>

    <div class="grid-3" style="gap:6px;">
      <button class="btn btn-pink btn-sm" @click="emitEvent('gift')">送礼</button>
      <button class="btn btn-gold btn-sm" @click="emitEvent('super_chat', { price_cny: 50, text: '歌回太好听啦！圣诞快乐～' })">发 SC</button>
      <button class="btn btn-primary btn-sm" @click="emitEvent('guard', { guard_level: 3 })">上舰长</button>
    </div>
    <div class="grid-2" style="gap:6px;">
      <button class="btn btn-sm" @click="emitEvent('enter', { guard_level: 3 })">模拟进房</button>
      <button class="btn btn-sm" @click="emitEvent('follow')">模拟关注</button>
    </div>

    <div class="divider" />
    <div class="muted" style="font-weight:700;">核心功能一键压测</div>
    <div class="grid-2" style="gap:6px;">
      <button class="btn btn-sm" @click="runScenario('raffle', 15)">15人发「抽奖」</button>
      <button class="btn btn-sm" @click="runScenario('poll', 18)">18人随机投票</button>
      <button class="btn btn-sm" @click="runScenario('songs', 8)">8人弹幕点歌</button>
      <button class="btn btn-sm" @click="runScenario('impression', 16)">16条主播印象</button>
      <button class="btn btn-sm" @click="runScenario('checkin', 10)">10人陪伴签到</button>
      <button class="btn btn-sm" @click="runScenario('gifts', 10)">10次礼物/SC/舰长</button>
    </div>

    <div class="muted" style="font-weight:700;">游乐场小游戏压测</div>
    <div class="grid-2" style="gap:6px;">
      <button class="btn btn-sm" @click="runScenario('teatrick', 12)">猜猜哪杯甜×12</button>
      <button class="btn btn-sm" @click="runScenario('bossraid', 18)">弹幕打Boss×18</button>
      <button class="btn btn-sm" @click="runScenario('claw', 12)">弹幕娃娃机×12</button>
      <button class="btn btn-sm" @click="runScenario('pet', 10)">小宠与木鱼×10</button>
      <button class="btn btn-sm" @click="runScenario('monopoly', 12)">大富翁掷骰×12</button>
      <button class="btn btn-sm" @click="runScenario('bonk', 16)">互动抛抛乐×16</button>
      <button class="btn btn-sm" @click="runScenario('race', 24)">赛跑冲刺×24</button>
      <button class="btn btn-sm" @click="runScenario('fishing', 12)">摸鱼钓鱼×12</button>
      <button class="btn btn-sm" @click="runScenario('merge', 14)">一起合大瓜×14</button>
      <button class="btn btn-sm" @click="runScenario('plinko', 12)">叮咚弹珠台×12</button>
      <button class="btn btn-sm" @click="runScenario('avatars', 12)">挂机小人条×12</button>
      <button class="btn btn-sm" @click="runScenario('floral', 12)">永生花画框×12</button>
    </div>
  </aside>
</template>

<style scoped>
.sim-drawer {
  position: fixed;
  top: 0;
  right: 0;
  bottom: 0;
  width: 348px;
  max-width: 92vw;
  background: var(--card);
  border-left: 1px solid var(--border);
  box-shadow: -12px 0 36px rgba(0, 0, 0, 0.38);
  padding: 16px;
  display: flex;
  flex-direction: column;
  gap: 10px;
  z-index: 900;
  overflow-y: auto;
}
.sim-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.divider {
  height: 1px;
  background: var(--border);
  margin: 2px 0;
}
</style>
