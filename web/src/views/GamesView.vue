<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { api, copyText, showToast, state, type GamePlugin } from '../api'
import { Gamepad2, Upload, Copy, MonitorPlay, Trash2, HelpCircle, RotateCcw } from 'lucide-vue-next'

const selectedId = ref<string>(state.settings?.active_game_id || 'teatrick')
const activeCategory = ref<'all' | 'physics' | 'strategy' | 'idle' | 'celebration'>('all')
const quizBank = ref<any[]>([])
const showQuizEditor = ref(false)
const uploading = ref(false)

const PHYSICS_IDS = new Set(['claw', 'merge', 'plinko', 'bonk'])
const STRATEGY_IDS = new Set(['teatrick', 'bossraid', 'race', 'monopoly', 'quiz'])
const IDLE_IDS = new Set(['avatars', 'pet', 'fishing'])
const CELEB_IDS = new Set(['floral'])

const filteredGames = computed<GamePlugin[]>(() => {
  const list = state.games || []
  if (activeCategory.value === 'physics') return list.filter((g: GamePlugin) => PHYSICS_IDS.has(g.id))
  if (activeCategory.value === 'strategy') return list.filter((g: GamePlugin) => STRATEGY_IDS.has(g.id))
  if (activeCategory.value === 'idle') return list.filter((g: GamePlugin) => IDLE_IDS.has(g.id))
  if (activeCategory.value === 'celebration') return list.filter((g: GamePlugin) => CELEB_IDS.has(g.id))
  return list
})

const flagshipGames = computed<GamePlugin[]>(() => {
  const want = ['claw', 'merge', 'plinko', 'teatrick', 'floral']
  const list = state.games || []
  return want.map((id) => list.find((g: GamePlugin) => g.id === id)).filter(Boolean) as GamePlugin[]
})

watch(
  () => state.settings?.active_game_id,
  (id) => {
    if (id && !selectedId.value) selectedId.value = id
  },
)

const selectedGame = computed<GamePlugin | undefined>(() =>
  (state.games || []).find((g: GamePlugin) => g.id === selectedId.value) || state.games?.[0],
)

const origin = computed(() => location.origin)
const bridgeWsUrl = computed(() => {
  const proto = location.protocol === 'https:' ? 'wss:' : 'ws:'
  return `${proto}//${location.host}/ws/game`
})

async function pushToOverlay(gameId: string) {
  selectedId.value = gameId
  try {
    await api('/api/settings', {
      method: 'PUT',
      body: JSON.stringify({ active_view: `game:${gameId}`, active_game_id: gameId }),
    })
    showToast('已切换 OBS 总画面为当前小游戏！')
  } catch (e: any) {
    showToast(e.message)
  }
}

async function installZip(ev: Event) {
  const input = ev.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  uploading.value = true
  const fd = new FormData()
  fd.append('file', file)
  try {
    const installed = await api('/api/games/install', { method: 'POST', body: fd })
    selectedId.value = installed.id
    showToast(`已安装小游戏：${installed.name}`)
  } catch (e: any) {
    showToast(e.message)
  } finally {
    uploading.value = false
    input.value = ''
  }
}

async function uninstallGame(g: GamePlugin) {
  if (!window.confirm(`确定卸载小游戏「${g.name}」吗？`)) return
  try {
    await api(`/api/games/${g.id}`, { method: 'DELETE' })
    showToast(`已卸载 ${g.name}`)
  } catch (e: any) {
    showToast(e.message)
  }
}

async function quizAction(action: string, payload: any = {}) {
  try {
    await api(`/api/quiz/${action}`, { method: 'POST', body: JSON.stringify(payload) })
  } catch (e: any) {
    showToast(e.message)
  }
}

async function openQuizEditor() {
  try {
    quizBank.value = await api('/api/quiz/bank')
    showQuizEditor.value = true
  } catch (e: any) {
    showToast(e.message)
  }
}

async function saveQuizBank() {
  try {
    await api('/api/quiz/bank', { method: 'PUT', body: JSON.stringify(quizBank.value) })
    showQuizEditor.value = false
    showToast('猜词题库已保存！')
  } catch (e: any) {
    showToast(e.message)
  }
}

async function gameCmd(gameId: string, cmd: string) {
  try {
    await api(`/api/games/${gameId}/command`, { method: 'POST', body: JSON.stringify({ cmd }) })
    showToast('已发送遥控指令')
  } catch (e: any) {
    showToast(e.message)
  }
}

async function resetPet() {
  if (!window.confirm('确定将桌面萌宠存档重置为初始 Lv.1 状态吗？')) return
  try {
    await api('/api/pet/reset', { method: 'POST' })
    showToast('萌宠存档已重置')
  } catch (e: any) {
    showToast(e.message)
  }
}
async function aiPlaytestSelected() {
  if (!selectedGame.value) return
  try {
    const res = await api<{ emitted: number; pacing_hint: string }>('/api/simulator/playtest', {
      method: 'POST',
      body: JSON.stringify({ persona: 'tactical_party', target: selectedGame.value.id }),
    })
    showToast(`AI 观众团试玩「${selectedGame.value.name}」：已发送 ${res.emitted} 条弹幕`)
  } catch (e: any) {
    showToast(e.message)
  }
}
</script>

<template>
  <div class="stack">
    <section class="card">
      <div class="row" style="justify-content:space-between;">
        <div class="card-title" style="margin:0;"><Gamepad2 :size="18" /> 互动游乐场（可插拔游戏目录 games/）</div>
        <label class="btn btn-primary btn-sm" style="cursor:pointer;">
          <Upload :size="14" /> {{ uploading ? '安装中…' : '导入游戏 ZIP' }}
          <input type="file" accept=".zip" style="display:none;" @change="installZip" />
        </label>
      </div>
      <div class="row" style="justify-content:space-between; margin-top:10px;">
        <div class="muted">
          支持 HTML5 游戏插件（<code>manifest.json + index.html</code>）及外部 Godot / Unity 游戏通过
          <code>{{ bridgeWsUrl }}</code> 接入统一事件流。
        </div>
        <div class="row" style="gap:6px;">
          <button v-for="c in [['all','全部'],['physics','物理乐子'],['strategy','对战博弈'],['idle','挂机陪伴'],['celebration','共创手作']]" :key="c[0]" class="btn btn-sm" :class="{ 'btn-primary': activeCategory === c[0] }" @click="activeCategory = c[0] as any">
            {{ c[1] }}
          </button>
        </div>
      </div>
    </section>

    <section v-if="flagshipGames.length" class="card spotlight-card" style="border-color:rgba(253,230,138,0.42);">
      <div class="card-title" style="margin-bottom:10px;">★ 主播严选 5 款王牌弹幕游戏 ★</div>
      <div class="grid-5-games">
        <div v-for="fg in flagshipGames" :key="fg.id" class="flagship-chip" @click="selectedId = fg.id">
          <strong style="font-size:13.5px;">{{ fg.name }}</strong>
          <div class="muted" style="font-size:11px; margin:4px 0 8px;">{{ (fg.commands || []).slice(0, 2).join(' / ') }}</div>
          <button class="btn btn-primary btn-sm" style="width:100%;" @click.stop="pushToOverlay(fg.id)">投送 OBS</button>
        </div>
      </div>
    </section>

    <div class="grid-3">
      <div v-for="g in filteredGames" :key="g.id" class="card gcard" :class="{ active: selectedGame?.id === g.id }" @click="selectedId = g.id">
        <div class="row" style="justify-content:space-between;">
          <strong>{{ g.name }}</strong>
          <span class="badge badge-info">v{{ g.version }}</span>
        </div>
        <div class="muted" style="margin:8px 0; min-height:36px;">{{ g.description }}</div>
        <div v-if="g.commands?.length" class="row" style="gap:4px; margin-bottom:10px;">
          <span v-for="c in g.commands" :key="c" class="cmd">{{ c }}</span>
        </div>
        <div class="row" style="margin-top:auto;">
          <button class="btn btn-primary btn-sm" @click.stop="pushToOverlay(g.id)">
            <MonitorPlay :size="13" /> 投送 OBS
          </button>
          <button class="btn btn-sm" @click.stop="copyText(`${origin}${g.url}?obs=1`, `已复制「${g.name}」独立地址`)">
            <Copy :size="13" />
          </button>
          <button v-if="!g.builtin" class="btn btn-sm btn-danger" @click.stop="uninstallGame(g)">
            <Trash2 :size="13" />
          </button>
        </div>
      </div>
    </div>

    <section v-if="selectedGame?.id === 'quiz'" class="card">
      <div class="row" style="justify-content:space-between; margin-bottom:10px;">
        <div class="card-title" style="margin:0;"><HelpCircle :size="18" /> 弹幕猜词抢答控制</div>
        <div class="row">
          <span class="badge badge-info">{{ state.quiz?.state === 'active' ? `第 ${(state.quiz?.current_index || 0) + 1}/${state.quiz?.total_questions || 0} 题` : state.quiz?.state === 'revealed' ? '已揭晓' : '待出题' }}</span>
          <button class="btn btn-sm" @click="openQuizEditor">编辑题库</button>
        </div>
      </div>
      <div v-if="state.quiz?.question" class="muted" style="margin-bottom:10px;">
        当前题目：<strong>{{ state.quiz.question }}</strong>
        <span v-if="state.quiz?.round_winners?.length"> · 本题得分：{{ state.quiz.round_winners.map((w: any) => w.name).join('、') }}</span>
      </div>
      <div class="row">
        <button class="btn btn-primary btn-sm" @click="quizAction('start', { index: 0 })">开始出题</button>
        <button class="btn btn-sm" @click="quizAction('hint')">显示提示</button>
        <button class="btn btn-gold btn-sm" @click="quizAction('reveal')">揭晓答案</button>
        <button class="btn btn-pink btn-sm" @click="quizAction('next')">下一题</button>
        <button class="btn btn-sm" @click="quizAction('stop')">结束</button>
        <button class="btn btn-danger btn-sm" @click="quizAction('clear-scores')">清零积分</button>
      </div>
    </section>

    <section v-if="selectedGame?.id === 'race'" class="card">
      <div class="row" style="justify-content:space-between;">
        <div class="muted">弹幕助力赛跑遥控（OBS 透明源隐藏按钮时可用）</div>
        <div class="row" style="gap:8px;">
          <button class="btn btn-sm" @click="gameCmd('race', 'switch_topic')">切换赛跑话题</button>
          <button class="btn btn-danger btn-sm" @click="gameCmd('race', 'reset')">重置本局</button>
        </div>
      </div>
    </section>

    <section v-if="selectedGame?.id === 'teatrick'" class="card">
      <div class="row" style="justify-content:space-between;">
        <div class="muted">猜猜哪杯甜遥控（24秒回合倒计时，也可手动提前结算）</div>
        <div class="row" style="gap:8px;">
          <button class="btn btn-primary btn-sm" @click="gameCmd('teatrick', 'resolve')">立即开杯结算</button>
          <button class="btn btn-danger btn-sm" @click="gameCmd('teatrick', 'reset')">新开一局</button>
        </div>
      </div>
    </section>

    <section v-if="selectedGame?.id === 'pet'" class="card">
      <div class="row" style="justify-content:space-between;">
        <div class="muted">桌面萌宠存档：Lv.{{ state.pet?.level || 1 }} · 饱食 {{ Math.round(state.pet?.hunger ?? 82) }}% · 心情 {{ Math.round(state.pet?.mood ?? 88) }}%</div>
        <button class="btn btn-danger btn-sm" @click="resetPet"><RotateCcw :size="13" /> 重置宠物存档</button>
      </div>
    </section>

    <section v-if="selectedGame" class="card">
      <div class="row" style="justify-content:space-between; margin-bottom:10px;">
        <div class="card-title" style="margin:0;">实时预览：{{ selectedGame.name }}</div>
        <button class="btn btn-sm btn-primary" @click="aiPlaytestSelected">🤖 AI 观众团一键试玩本局</button>
      </div>
      <div class="preview-frame">
        <iframe :src="selectedGame.url" class="iframe" title="游戏预览"></iframe>
      </div>
    </section>

    <div v-if="showQuizEditor" class="modal-backdrop" @click.self="showQuizEditor = false">
      <div class="card" style="width:620px; max-width:95vw; max-height:85vh; overflow-y:auto;">
        <div class="card-title">编辑猜词题库</div>
        <div v-for="(q, i) in quizBank" :key="i" style="margin-bottom:10px; padding:10px; border-radius:12px; background:var(--input-bg);">
          <div class="row" style="gap:6px; margin-bottom:6px; flex-wrap:nowrap;">
            <input v-model="q.question" class="input" placeholder="题目" style="flex:1;" />
            <button class="btn btn-sm btn-danger" @click="quizBank.splice(Number(i), 1)" title="删除题目"><Trash2 :size="13" /></button>
          </div>
          <div class="grid-2" style="gap:6px;">
            <input :value="Array.isArray(q.answers) ? q.answers.join(',') : q.answers" @input="q.answers = ($event.target as HTMLInputElement).value.split(',')" class="input" placeholder="答案（逗号分隔多个写法）" />
            <input v-model="q.hint" class="input" placeholder="提示（可选）" />
          </div>
        </div>
        <div class="row">
          <button class="btn btn-sm" @click="quizBank.push({ question: '', answers: [''], hint: '' })">新增一题</button>
          <div class="spacer" />
          <button class="btn btn-sm" @click="showQuizEditor = false">取消</button>
          <button class="btn btn-primary btn-sm" @click="saveQuizBank">保存题库</button>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.stack { display: flex; flex-direction: column; gap: 16px; }
.grid-5-games { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 10px; }
@media (max-width: 1050px) { .grid-5-games { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
.flagship-chip {
  padding: 12px; border-radius: 12px; background: var(--input-bg); border: 1px solid var(--border);
  cursor: pointer; display: flex; flex-direction: column; justify-content: space-between;
}
.flagship-chip:hover { border-color: var(--brand-sky); }
.gcard { display: flex; flex-direction: column; cursor: pointer; transition: border-color 0.14s; }
.gcard.active { border-color: var(--brand-sky); box-shadow: 0 0 0 2px rgba(122, 208, 255, 0.25); }
.cmd { font-size: 11px; font-weight: 700; padding: 2px 8px; border-radius: 999px; background: var(--input-bg); border: 1px solid var(--border); }
.preview-frame {
  border-radius: 16px;
  overflow: hidden;
  border: 1px dashed var(--border);
  background: repeating-conic-gradient(rgba(255,255,255,0.05) 0% 25%, transparent 0% 50%) 50% / 24px 24px;
}
.iframe { width: 100%; height: 500px; border: 0; background: transparent; }
.modal-backdrop {
  position: fixed; inset: 0; background: rgba(6, 12, 26, 0.72);
  display: flex; align-items: center; justify-content: center; z-index: 1000;
}
</style>
