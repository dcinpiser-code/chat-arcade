<script setup lang="ts">
import { ref, watch } from 'vue'
import { api, showToast, state } from '../api'
import { CalendarHeart, Save, Trash2 } from 'lucide-vue-next'

const checkinEnabled = ref(state.checkin?.config?.checkin_enabled ?? true)
const checkinKeyword = ref(state.checkin?.config?.checkin_keyword || '签到')
const welcomeEnabled = ref(!!state.checkin?.config?.welcome_enabled)
const welcomeGuardOnly = ref(!!state.checkin?.config?.welcome_guard_only)
const welcomeMinMedal = ref(state.checkin?.config?.welcome_min_medal ?? 5)
const welcomeTemplate = ref(state.checkin?.config?.welcome_template || '欢迎 {user} 来到直播间 ✨')
const followEnabled = ref(!!state.checkin?.config?.follow_thanks_enabled)
const followTemplate = ref(state.checkin?.config?.follow_template || '谢谢 {user} 的关注呀 💖')
const cooldownMs = ref(state.checkin?.config?.cooldown_ms ?? 4000)

let hydrated = false
watch(
  () => state.checkin?.config,
  (c) => {
    if (!hydrated && c) {
      checkinEnabled.value = c.checkin_enabled ?? true
      checkinKeyword.value = c.checkin_keyword || '签到'
      welcomeEnabled.value = !!c.welcome_enabled
      welcomeGuardOnly.value = !!c.welcome_guard_only
      welcomeMinMedal.value = c.welcome_min_medal ?? 5
      welcomeTemplate.value = c.welcome_template || '欢迎 {user} 来到直播间 ✨'
      followEnabled.value = !!c.follow_thanks_enabled
      followTemplate.value = c.follow_template || '谢谢 {user} 的关注呀 💖'
      cooldownMs.value = c.cooldown_ms ?? 4000
      hydrated = true
    }
  },
  { deep: true },
)

async function saveCfg() {
  try {
    await api('/api/checkin/config', {
      method: 'POST',
      body: JSON.stringify({
        checkin_enabled: checkinEnabled.value,
        checkin_keyword: checkinKeyword.value,
        welcome_enabled: welcomeEnabled.value,
        welcome_guard_only: welcomeGuardOnly.value,
        welcome_min_medal: welcomeMinMedal.value,
        welcome_template: welcomeTemplate.value,
        follow_thanks_enabled: followEnabled.value,
        follow_template: followTemplate.value,
        cooldown_ms: cooldownMs.value,
      }),
    })
    showToast('签到与播报规则已保存！')
  } catch (e: any) {
    showToast(e.message)
  }
}

async function clearRecords() {
  if (!window.confirm('确定清空本地所有观众陪伴签到记录吗？')) return
  await api('/api/checkin/clear', { method: 'POST' })
  showToast('已清空陪伴签到记录')
}
</script>

<template>
  <div class="grid-2">
    <section class="card">
      <div class="card-title"><CalendarHeart :size="18" /> 陪伴签到 & 进房欢迎/关注答谢</div>
      <div class="notice" style="margin-bottom:12px;">
        合规说明：陪伴星与头衔（{{ (state.theme_pack?.checkin_titles || ['初遇微光','元气新星','星海旅人','璀璨挚友','永恒守护星']).join(' → ') }}）仅作直播间纯娱乐纪念，不涉及任何现金价值或抽奖概率加成。
      </div>

      <div class="field" style="margin-bottom:10px;">
        <label class="row" style="cursor:pointer; color:var(--text);">
          <input type="checkbox" v-model="checkinEnabled" /> 开启每日弹幕签到（观众发「{{ checkinKeyword }}」或「打卡」）
        </label>
        <input v-model="checkinKeyword" class="input" placeholder="签到指令词" />
      </div>

      <div class="field" style="margin-bottom:10px;">
        <label class="row" style="cursor:pointer; color:var(--text);">
          <input type="checkbox" v-model="welcomeEnabled" /> 开启进房欢迎弹条（OBS 轻提示 + 可选 TTS）
        </label>
        <input v-model="welcomeTemplate" class="input" placeholder="欢迎文案（支持 {user}）" />
        <div class="row" style="margin-top:4px;">
          <label class="row" style="font-size:12.5px; cursor:pointer; color:var(--text);">
            <input type="checkbox" v-model="welcomeGuardOnly" /> 仅欢迎舰长
          </label>
          <span class="muted">或最低粉丝牌等级：</span>
          <input v-model.number="welcomeMinMedal" type="number" min="0" max="40" class="input" style="width:76px;" />
        </div>
      </div>

      <div class="field" style="margin-bottom:10px;">
        <label class="row" style="cursor:pointer; color:var(--text);">
          <input type="checkbox" v-model="followEnabled" /> 开启关注感谢弹条
        </label>
        <input v-model="followTemplate" class="input" />
      </div>

      <div class="field" style="margin-bottom:14px;">
        <label>播报冷却间隔（毫秒，防止进房高峰刷屏）</label>
        <input v-model.number="cooldownMs" type="number" min="500" max="60000" class="input" />
      </div>

      <button class="btn btn-primary" @click="saveCfg"><Save :size="14" /> 保存规则</button>
    </section>

    <section class="card">
      <div class="row" style="justify-content:space-between; margin-bottom:12px;">
        <div class="card-title" style="margin:0;">🌟 陪伴签到榜（共 {{ state.checkin?.total_users || 0 }} 人）</div>
        <button class="btn btn-sm btn-danger" @click="clearRecords"><Trash2 :size="13" /> 清空</button>
      </div>

      <div v-if="!(state.checkin?.leaderboard || []).length" class="muted">
        暂无打卡记录。观众在直播间发送「{{ checkinKeyword }}」即可获得陪伴星与专属头衔～
      </div>
      <div v-else class="list tabular">
        <div v-for="row in state.checkin.leaderboard" :key="row.rank" class="lrow">
          <span class="badge" :class="row.rank <= 3 ? 'badge-warn' : 'badge-info'">#{{ row.rank }}</span>
          <div>
            <strong>{{ row.display_name }}</strong>
            <span class="muted" style="margin-left:6px;">{{ row.title }}</span>
          </div>
          <div class="spacer" />
          <span class="muted">连续 {{ row.streak }} 天 · <strong>{{ row.points }}</strong> 星</span>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.list { display: flex; flex-direction: column; gap: 8px; max-height: 440px; overflow-y: auto; }
.lrow { display: flex; align-items: center; gap: 10px; padding: 9px 12px; border-radius: 12px; background: var(--input-bg); border: 1px solid var(--border); }
</style>
