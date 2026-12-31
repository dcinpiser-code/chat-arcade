<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import { api, chatFeed, copyText, showToast, state } from '../api'
import StudioIcon from '../components/StudioIcon.vue'
import RollingNumber from '../components/RollingNumber.vue'
import RoomConnectBar from '../components/RoomConnectBar.vue'
import GlowingSparkline from '../components/GlowingSparkline.vue'

const router = useRouter()
const origin = location.origin

const monitorPath = ref<'/overlay?preview_bg=1' | '/overlay/fleet?preview_bg=1' | '/overlay/alerts?preview_bg=1' | '/overlay/asmr?preview_bg=1'>('/overlay?preview_bg=1')
const deckTab = ref<'marshmallow' | 'songs' | 'fleet' | 'asmr' | 'vfx' | 'raffle'>('marshmallow')
const chatFilter = ref<'all' | 'danmaku' | 'gift' | 'sc'>('all')

const fleetMembers = computed<any[]>(() => state.fleet?.members || [])
const guardCounts = computed(() => {
  let g1 = 0, g2 = 0, g3 = 0
  for (const m of fleetMembers.value) {
    if (m.guard_level === 1) g1++
    else if (m.guard_level === 2) g2++
    else if (m.guard_level === 3) g3++
  }
  return { g1, g2, g3, total: fleetMembers.value.length }
})

const goalPct = computed(() => {
  const cur = Number(state.widgets?.goal?.current || 0)
  const tgt = Math.max(1, Number(state.widgets?.goal?.target || 1))
  return Math.min(100, Math.round((cur / tgt) * 100))
})

const filteredFeed = computed(() => {
  const list = [...(chatFeed || [])].reverse()
  if (chatFilter.value === 'danmaku') return list.filter((e: any) => e.type === 'danmaku').slice(0, 40)
  if (chatFilter.value === 'gift') return list.filter((e: any) => e.type === 'gift' || e.type === 'guard').slice(0, 40)
  if (chatFilter.value === 'sc') return list.filter((e: any) => e.type === 'super_chat').slice(0, 40)
  return list.slice(0, 40)
})

const streamDeckPads = [
  { id: 'asmr', icon: 'quiet', title: '深夜助眠', sub: '护耳/触发音' },
  { id: 'singing', icon: 'songs', title: '歌回舞台', sub: '黑胶点歌单' },
  { id: 'fleet', icon: 'checkin', title: '舰长席位', sub: '手绘角色观演席' },
  { id: 'marshmallow', icon: 'marshmallow', title: '棉花糖', sub: '朗读与盖章', view: 'marshmallow' },
  { id: 'christmas', icon: 'celebration', title: '冬日庆典', sub: '许愿树/蛋糕' },
  { id: 'arcade', icon: 'games', title: '游乐场', sub: '13款弹幕游戏' },
]

const liveStamps = [
  { id: 'good', label: '好问题' },
  { id: 'cry', label: '破防了' },
  { id: 'note', label: '记小本本' },
  { id: 'hug', label: '贴贴' },
  { id: 'genius', label: '天才' },
  { id: 'next', label: '下次一定' },
]

async function applyPad(pad: any) {
  try {
    if (pad.view) {
      await api('/api/settings', { method: 'PUT', body: JSON.stringify({ active_view: pad.view, scene_preset: pad.id }) })
    } else {
      await api('/api/presets/apply', { method: 'POST', body: JSON.stringify({ preset: pad.id }) })
    }
    showToast(`已切至「${pad.title}」`)
  } catch (e: any) { showToast(e.message) }
}

async function pinMarshmallow(id: string) {
  try { await api('/api/marshmallow/pin', { method: 'POST', body: JSON.stringify({ id }) }) } catch (e: any) { showToast(e.message) }
}
async function dismissMarshmallow() {
  try { await api('/api/marshmallow/dismiss', { method: 'POST', body: '{}' }) } catch (e: any) { showToast(e.message) }
}
async function stampMarshmallow(label: string) {
  try {
    await api('/api/marshmallow/stamp', { method: 'POST', body: JSON.stringify({ label }) })
    showToast(`已盖章「${label}」`)
  } catch (e: any) { showToast(e.message) }
}
async function nextSong() {
  try { await api('/api/songs/next', { method: 'POST', body: '{}' }) } catch (e: any) { showToast(e.message) }
}
async function quickRaffle(action: 'start' | 'draw') {
  try {
    await api(`/api/raffle/${action}`, { method: 'POST', body: '{}' })
    showToast(action === 'start' ? '已发起弹幕抽奖' : '已开奖')
  } catch (e: any) { showToast(e.message) }
}
const EV_LABELS: Record<string, string> = {
  danmaku: '弹幕',
  gift: '礼物',
  guard: '大航海',
  super_chat: 'SC',
  enter: '进房',
  follow: '关注',
}
</script>

<template>
  <div class="cockpit-root">
    <!-- Top Room Connection & QR Unlock Bar -->
    <RoomConnectBar />

    <!-- Top 4-Column Telemetry Strip -->
    <section class="telemetry-strip">
      <div class="tele-card">
        <div class="tele-label">实时弹幕热度</div>
        <div class="row" style="justify-content:space-between; align-items:flex-end;">
          <div class="tele-val tabular"><RollingNumber :value="state.hype?.score || 0" /></div>
          <GlowingSparkline :values="[12, 18, 15, 28, 22, 36, 30, Math.max(8, Number(state.hype?.score || 0))]" color="#38BDF8" />
        </div>
      </div>

      <div class="tele-card" style="cursor:pointer;" @click="router.push('/fleet')">
        <div class="tele-label">在舰席位（点击管理）</div>
        <div class="row" style="justify-content:space-between;">
          <div class="tele-val tabular"><RollingNumber :value="guardCounts.total" /></div>
          <div class="row" style="gap:4px;">
            <span class="badge badge-warn">总督 {{ guardCounts.g1 }}</span>
            <span class="badge badge-info">提督 {{ guardCounts.g2 }}</span>
            <span class="badge badge-ok">舰长 {{ guardCounts.g3 }}</span>
          </div>
        </div>
      </div>

      <div class="tele-card" style="cursor:pointer;" @click="router.push('/studio-fx?tab=widgets')">
        <div class="tele-label">{{ state.widgets?.goal?.title || '本月舰长目标' }}</div>
        <div class="row" style="justify-content:space-between;">
          <div class="tele-val tabular">{{ state.widgets?.goal?.current || 0 }} / {{ state.widgets?.goal?.target || 30 }}</div>
          <span class="muted tabular" style="font-size:12px;">{{ goalPct }}%</span>
        </div>
        <div style="height:4px;border-radius:999px;background:var(--surface-3);overflow:hidden;margin-top:4px;">
          <div :style="{ width: `${goalPct}%`, height: '100%', background: '#38bdf8' }" />
        </div>
      </div>

      <div class="tele-card">
        <div class="tele-label">待播队列与护耳状态</div>
        <div class="row" style="justify-content:space-between;">
          <div class="row" style="gap:10px; font-size:13px; font-weight:700;">
            <span>点歌 {{ state.songs?.queue?.length || 0 }}</span>
            <span>棉花糖 {{ state.marshmallow?.items?.length || 0 }}</span>
          </div>
          <span class="badge" :class="state.settings?.asmr_quiet_mode ? 'badge-ok' : ''">
            {{ state.settings?.asmr_quiet_mode ? '护耳静音中' : '标准音画' }}
          </span>
        </div>
      </div>
    </section>

    <!-- Bottom 3-Column Broadcast Desk -->
    <section class="desk-grid">
      <!-- Left: Program Monitor & Scene Pads -->
      <div class="card col" style="min-height:0; overflow-y:auto; gap:10px;">
        <div class="row" style="justify-content:space-between;">
          <div class="card-title" style="margin:0;"><StudioIcon name="panel" :size="15" /> 实时监看</div>
          <div class="row" style="gap:4px;">
            <button class="btn btn-sm" :class="monitorPath === '/overlay?preview_bg=1' ? 'btn-primary' : ''" @click="monitorPath = '/overlay?preview_bg=1'">总画面</button>
            <button class="btn btn-sm" :class="monitorPath === '/overlay/fleet?preview_bg=1' ? 'btn-primary' : ''" @click="monitorPath = '/overlay/fleet?preview_bg=1'">舰长席</button>
            <button class="btn btn-sm" :class="monitorPath === '/overlay/alerts?preview_bg=1' ? 'btn-primary' : ''" @click="monitorPath = '/overlay/alerts?preview_bg=1'">特效</button>
            <button class="btn btn-sm" :class="monitorPath === '/overlay/asmr?preview_bg=1' ? 'btn-primary' : ''" @click="monitorPath = '/overlay/asmr?preview_bg=1'">助眠</button>
          </div>
        </div>

        <div class="preview-stage-frame">
          <iframe :key="monitorPath" :src="`${origin}${monitorPath}`" title="OBS 实时监看" />
        </div>

        <div class="card-title" style="margin:4px 0 0;"><StudioIcon name="celebration" :size="15" /> 快捷场景切换</div>
        <div class="grid-2" style="gap:8px;">
          <button
            v-for="p in streamDeckPads"
            :key="p.id"
            class="pad-btn"
            :class="{ active: state.settings?.scene_preset === p.id }"
            @click="applyPad(p)"
          >
            <StudioIcon :name="p.icon" :size="16" />
            <div style="text-align:left;">
              <div style="font-size:12.5px; font-weight:700;">{{ p.title }}</div>
              <div class="muted" style="font-size:11px;">{{ p.sub }}</div>
            </div>
          </button>
        </div>

        <div class="row" style="justify-content:space-between; margin-top:auto; padding-top:8px; border-top:1px solid var(--hairline);">
          <span class="muted" style="font-size:11.5px;">OBS 主叠加源</span>
          <button class="btn btn-sm btn-primary" @click="copyText(`${origin}/overlay`, '已复制 OBS 总画面源！')">复制 /overlay</button>
        </div>
      </div>

      <!-- Center: Multi-Deck Quick Controller -->
      <div class="card col" style="min-height:0; overflow-y:auto; gap:12px;">
        <div class="segmented">
          <button class="seg-btn" :class="{ active: deckTab === 'marshmallow' }" @click="deckTab = 'marshmallow'">棉花糖&印章</button>
          <button class="seg-btn" :class="{ active: deckTab === 'songs' }" @click="deckTab = 'songs'">歌回切歌</button>
          <button class="seg-btn" :class="{ active: deckTab === 'fleet' }" @click="deckTab = 'fleet'">舰长席位</button>
          <button class="seg-btn" :class="{ active: deckTab === 'asmr' }" @click="deckTab = 'asmr'">助眠工坊</button>
          <button class="seg-btn" :class="{ active: deckTab === 'vfx' }" @click="deckTab = 'vfx'">特效&气氛</button>
          <button class="seg-btn" :class="{ active: deckTab === 'raffle' }" @click="deckTab = 'raffle'">抽奖&刮卡</button>
        </div>

        <div v-if="deckTab === 'marshmallow'" class="col" style="gap:10px;">
          <div v-if="state.marshmallow?.active_card" class="active-box">
            <div class="row" style="justify-content:space-between;">
              <span class="badge badge-ok">正在朗读 · {{ state.marshmallow.active_card.user_name }}</span>
              <button class="btn btn-sm" @click="dismissMarshmallow">读完了，下一条</button>
            </div>
            <div style="font-size:14px; font-weight:700; margin-top:6px;">{{ state.marshmallow.active_card.text }}</div>
          </div>
          <div class="grid-3" style="gap:6px;">
            <button v-for="st in liveStamps" :key="st.id" class="btn btn-sm" @click="stampMarshmallow(st.label)">{{ st.label }}</button>
          </div>
          <div v-for="it in (state.marshmallow?.items || []).slice(0, 6)" :key="it.id" class="list-row">
            <div style="min-width:0; flex:1;">
              <div class="muted" style="font-size:11px;">{{ it.user_name }}</div>
              <div style="font-size:12.5px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">{{ it.text }}</div>
            </div>
            <button class="btn btn-sm btn-primary" @click="pinMarshmallow(it.id)">上屏</button>
          </div>
          <div v-if="!(state.marshmallow?.items || []).length" class="empty-hint-box">
            <div style="font-weight:700; font-size:13px;">暂无待读棉花糖</div>
            <div class="muted" style="font-size:12px;">观众发「提问 内容」或「棉花糖 内容」即可自动收录</div>
            <button class="btn btn-sm btn-primary" style="margin-top:6px;" @click="api('/api/marshmallow/add', { method: 'POST', body: JSON.stringify({ user_name: '测试观众', text: '主播今晚唱什么歌呀？✨' }) })">发送测试棉花糖</button>
          </div>
        </div>

        <div v-else-if="deckTab === 'songs'" class="col" style="gap:10px;">
          <div class="row" style="justify-content:space-between;">
            <span class="badge badge-info">当前：{{ state.songs?.current_song?.title || '暂无演唱曲目' }}</span>
            <button class="btn btn-sm btn-primary" @click="nextSong">切下一首</button>
          </div>
          <div v-for="s in (state.songs?.queue || []).slice(0, 8)" :key="s.id" class="list-row">
            <span style="font-weight:700; font-size:13px;">{{ s.title }}</span>
            <span class="muted" style="font-size:12px;">{{ s.requester }}</span>
          </div>
        </div>

        <div v-else-if="deckTab === 'fleet'" class="col" style="gap:10px;">
          <div class="row" style="justify-content:space-between;">
            <span class="muted" style="font-size:12.5px;">当前在舰 {{ fleetMembers.length }} 人</span>
            <div class="row" style="gap:6px;">
              <button class="btn btn-sm btn-primary" @click="api('/api/fleet/demo', { method: 'POST', body: '{}' })">生成演示席位</button>
              <button class="btn btn-sm" @click="router.push('/fleet')">打开形象装扮台 →</button>
            </div>
          </div>
          <div v-for="m in fleetMembers.slice(0, 8)" :key="m.uid_key" class="list-row">
            <span style="font-weight:700; font-size:13px;">{{ m.display_name }}</span>
            <span class="muted" style="font-size:12px;">{{ m.bubble_text || m.custom_title || '在舰陪伴中' }}</span>
          </div>
        </div>

        <div v-else-if="deckTab === 'asmr'" class="col" style="gap:10px;">
          <div class="row" style="justify-content:space-between;">
            <span class="badge" :class="state.widgets?.asmr?.enabled ? 'badge-ok' : 'badge-warn'">
              {{ state.widgets?.asmr?.enabled ? '助眠点单已开启' : '未开启助眠点单' }}
            </span>
            <button class="btn btn-sm btn-primary" @click="api('/api/widgets/asmr', { method: 'POST', body: JSON.stringify({ action: 'toggle' }) })">
              {{ state.widgets?.asmr?.enabled ? '关闭点单' : '开启点单' }}
            </button>
          </div>
          <div class="row" style="gap:6px; flex-wrap:wrap;">
            <button
              v-for="p in (state.widgets?.asmr?.presets || [])"
              :key="p"
              class="btn btn-sm"
              :class="state.widgets?.asmr?.current_trigger === p ? 'btn-primary' : ''"
              @click="api('/api/widgets/asmr', { method: 'POST', body: JSON.stringify({ action: 'configure', current_trigger: p }) })"
            >{{ p }}</button>
          </div>
        </div>

        <div v-else-if="deckTab === 'vfx'" class="col" style="gap:10px;">
          <div class="muted" style="font-size:12.5px;">一键测试大航海 / SC 特效（自动遵循护耳静音模式）</div>
          <div class="row" style="gap:6px; flex-wrap:wrap;">
            <button v-for="r in (state.gifts?.rules || []).slice(0, 6)" :key="r.id" class="btn btn-sm" @click="api(`/api/gifts/preview/${r.id}`, { method: 'POST', body: '{}' })">
              预览 · {{ r.name }}
            </button>
          </div>
        </div>

        <div v-else class="col" style="gap:10px;">
          <div class="row" style="gap:8px;">
            <button class="btn btn-sm btn-primary" @click="quickRaffle('start')">发起抽奖</button>
            <button class="btn btn-sm btn-gold" @click="quickRaffle('draw')">立即开奖</button>
            <button class="btn btn-sm" @click="router.push('/interact?tab=scratch')">打开刮刮乐 →</button>
          </div>
        </div>

        <div class="macro-bar">
          <span class="muted" style="font-size:11.5px; font-weight:700;">常用快捷操作</span>
          <div class="row" style="gap:6px; flex-wrap:wrap;">
            <button class="btn btn-sm" @click="api('/api/fleet/demo', { method: 'POST', body: '{}' })">演示观众席</button>
            <button class="btn btn-sm" @click="api('/api/hype/pulse', { method: 'POST', body: JSON.stringify({ weight: 40 }) })">一键热场</button>
            <button class="btn btn-sm" @click="nextSong">切下一首</button>
            <button class="btn btn-sm" @click="quickRaffle('start')">快速抽奖</button>
            <button class="btn btn-sm" @click="api('/api/session/highlight', { method: 'POST', body: JSON.stringify({ label: '高能打点' }) })">高能打点</button>
            <button class="btn btn-sm btn-primary" @click="router.push('/arcade')">进游乐场 →</button>
          </div>
        </div>
      </div>

      <!-- Right: Full-Height Live Chat & Events Monitor -->
      <div class="card col" style="min-height:0; gap:8px;">
        <div class="row" style="justify-content:space-between;">
          <div class="card-title" style="margin:0;"><StudioIcon name="chat" :size="15" /> 实时事件流</div>
          <div class="row" style="gap:4px;">
            <button v-for="f in [['all','全部'],['danmaku','弹幕'],['gift','礼物'],['sc','SC']]" :key="f[0]" class="btn btn-sm" :class="chatFilter === f[0] ? 'btn-primary' : ''" style="padding:3px 7px; font-size:11px;" @click="chatFilter = f[0] as any">{{ f[1] }}</button>
          </div>
        </div>

        <div class="col" style="flex:1; min-height:0; overflow-y:auto; gap:6px;">
          <div v-for="(ev, idx) in filteredFeed" :key="idx" class="feed-row">
            <span class="badge" :class="ev.type === 'super_chat' ? 'badge-warn' : ev.type === 'guard' ? 'badge-ok' : 'badge-info'">
              {{ EV_LABELS[ev.type] || ev.type }}
            </span>
            <span style="font-weight:700; font-size:12px;">{{ ev.user?.display_name || '观众' }}</span>
            <span class="muted" style="font-size:12px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">
              {{ ev.payload?.text || ev.payload?.gift_name || '' }}
            </span>
          </div>
          <div v-if="filteredFeed.length === 0" class="muted" style="padding:24px 8px; text-align:center; font-size:12.5px;">
            暂无事件 · 点击右上角「试玩」即可模拟弹幕、礼物与大航海
          </div>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.cockpit-root {
  display: flex;
  flex-direction: column;
  gap: 12px;
  height: 100%;
  min-height: 0;
}
.telemetry-strip {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
  flex-shrink: 0;
}
.tele-card {
  background: var(--surface-2);
  border: 1px solid var(--hairline);
  border-radius: 12px;
  padding: 12px 14px;
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.tele-label { font-size: 11.5px; font-weight: 600; color: var(--text-muted); }
.tele-val { font-size: 20px; font-weight: 800; color: var(--text); }

.desk-grid {
  flex: 1;
  min-height: 0;
  display: grid;
  grid-template-columns: 360px minmax(0, 1fr) 330px;
  gap: 12px;
}
@media (max-width: 1100px) {
  .telemetry-strip { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .desk-grid { grid-template-columns: 1fr; overflow-y: auto; }
}
.empty-hint-box {
  padding: 20px 14px;
  border-radius: 10px;
  border: 1px dashed var(--hairline-strong);
  background: var(--surface-1);
  text-align: center;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
}
.pad-btn {
  display: flex;
  align-items: center;
  gap: 9px;
  padding: 9px 10px;
  border-radius: 9px;
  border: 1px solid var(--hairline);
  background: var(--surface-1);
  color: var(--text);
  cursor: pointer;
}
.pad-btn.active { border-color: var(--brand-blue); background: var(--surface-3); }
.active-box {
  padding: 10px 12px;
  border-radius: 9px;
  background: var(--surface-1);
  border: 1px solid var(--hairline-strong);
}
.list-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 7px 10px;
  border-radius: 8px;
  background: var(--surface-1);
  border: 1px solid var(--hairline);
}
.feed-row {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 8px;
  border-radius: 7px;
  background: var(--surface-1);
  border: 1px solid var(--hairline);
}
.macro-bar {
  margin-top: auto;
  padding-top: 10px;
  border-top: 1px solid var(--hairline);
  display: flex;
  flex-direction: column;
  gap: 6px;
}
</style>
