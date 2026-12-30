<script setup lang="ts">
import { computed, ref } from 'vue'
import { api, chatFeed, showToast, state } from '../api'
import {
  AlertTriangle,
  CircleDot,
  CupSoda,
  ExternalLink,
  Fish,
  Flower2,
  Gamepad2,
  Gift,
  HeartHandshake,
  LayoutGrid,
  MessageSquare,
  MicOff,
  PawPrint,
  Play,
  SkipForward,
  Snowflake,
  Sparkles,
  Swords,
  Trees,
  Users,
  Volume2,
  Zap,
} from 'lucide-vue-next'

const busy = ref(false)
const previewW = Number(new URLSearchParams(location.search).get('w')) || 0
const connState = computed(() => state.connection?.state || 'disconnected')
const isLive = computed(() => state.connection?.live_status === 1)
const panicActive = computed(() => Boolean(state.panic_active))
const quietMode = computed(() => Boolean(state.settings?.asmr_quiet_mode))
const activeView = computed(() => state.settings?.active_view || 'auto')

const quickViews = [
  { id: 'auto', label: '自动总控', icon: LayoutGrid },
  { id: 'game:floral', label: '永生花画框', icon: Flower2 },
  { id: 'game:teatrick', label: '猜猜哪杯甜', icon: CupSoda },
  { id: 'game:merge', label: '一起合大瓜', icon: CircleDot },
  { id: 'game:bossraid', label: '弹幕打Boss', icon: Swords },
  { id: 'game:claw', label: '弹幕娃娃机', icon: Gift },
  { id: 'game:plinko', label: '叮咚弹珠台', icon: Sparkles },
  { id: 'game:fishing', label: '摸鱼钓鱼塘', icon: Fish },
  { id: 'game:pet', label: '小宠与木鱼', icon: PawPrint },
  { id: 'game:avatars', label: '挂机小人条', icon: Users },
  { id: 'celebration', label: '节日庆典台', icon: Trees },
]

async function trigger(action: string, okMsg?: string) {
  busy.value = true
  try {
    await api(`/api/trigger/${action}`, { method: 'POST' })
    if (okMsg) showToast(okMsg)
  } catch (e: any) {
    showToast(e.message)
  } finally {
    busy.value = false
  }
}

async function setView(viewId: string) {
  busy.value = true
  try {
    await api('/api/settings', {
      method: 'PUT',
      body: JSON.stringify({ active_view: viewId }),
    })
    showToast(`已切换画面：${quickViews.find((v) => v.id === viewId)?.label || viewId}`)
  } catch (e: any) {
    showToast(e.message)
  } finally {
    busy.value = false
  }
}

async function quickRaffle() {
  busy.value = true
  try {
    const st = state.raffle?.state || 'idle'
    if (st === 'collecting') {
      await api('/api/raffle/draw', { method: 'POST' })
      showToast('🎉 已开奖！')
    } else {
      await api('/api/raffle/start', { method: 'POST', body: JSON.stringify({}) })
      showToast('🎁 弹幕抽奖已开启！')
    }
  } catch (e: any) {
    showToast(e.message)
  } finally {
    busy.value = false
  }
}

function openFullPanel() {
  window.open('/', '_blank')
}
</script>

<template>
  <div class="dock-shell" :style="previewW ? { maxWidth: previewW + 'px', margin: '0 auto' } : undefined">
    <!-- Top Connection & Status Strip -->
    <header class="dock-head">
      <div class="dock-status">
        <span class="dot" :class="connState" />
        <div class="dock-meta">
          <div class="dock-title">
            Chat Arcade
            <span v-if="isLive" class="live-tag">LIVE</span>
          </div>
          <div class="dock-sub">
            {{ state.connection?.room_id ? `房间 ${state.connection.room_id}` : '未连房间' }}
            <span v-if="state.connection?.online_count"> · 人气 {{ state.connection.online_count }}</span>
          </div>
        </div>
      </div>
      <button class="icon-btn" title="打开完整控制台" @click="openFullPanel">
        <ExternalLink :size="15" />
      </button>
    </header>

    <!-- Emergency Safety Controls -->
    <section class="dock-safety">
      <button
        class="safety-btn panic"
        :class="{ active: panicActive }"
        :disabled="busy"
        @click="trigger(panicActive ? 'resume' : 'panic', panicActive ? '已恢复画面' : '已紧急清屏！')"
      >
        <AlertTriangle :size="15" />
        <span>{{ panicActive ? '恢复画面' : '一键清屏' }}</span>
      </button>
      <button
        class="safety-btn quiet"
        :class="{ active: quietMode }"
        :disabled="busy"
        @click="trigger('quiet_toggle', quietMode ? '已恢复音效' : 'ASMR 静音已开启')"
      >
        <component :is="quietMode ? MicOff : Volume2" :size="15" />
        <span>{{ quietMode ? '静音中' : 'ASMR静音' }}</span>
      </button>
      <button class="safety-btn mark" :disabled="busy" @click="trigger('highlight', '已记录高光时刻！')">
        <Sparkles :size="15" />
        <span>高光打点</span>
      </button>
    </section>

    <!-- One-Click Scene / Game Switcher -->
    <section class="dock-card">
      <div class="sec-title"><Gamepad2 :size="13" /> 一键切换 OBS 主画面</div>
      <div class="view-grid">
        <button
          v-for="v in quickViews"
          :key="v.id"
          class="view-pill"
          :class="{ active: activeView === v.id }"
          :disabled="busy"
          @click="setView(v.id)"
        >
          <component :is="v.icon" :size="12" style="flex-shrink:0;" />
          <span style="overflow:hidden;text-overflow:ellipsis;">{{ v.label }}</span>
        </button>
      </div>
    </section>

    <!-- Live Streamer Quick Actions -->
    <section class="dock-card">
      <div class="sec-title"><Zap :size="13" /> 实播快捷遥控</div>
      <div class="action-grid">
        <button class="act-btn" :disabled="busy" @click="quickRaffle">
          <Gift :size="14" />
          <span>{{ state.raffle?.state === 'collecting' ? '立即开奖' : '发起抽奖' }}</span>
        </button>
        <button class="act-btn" :disabled="busy" @click="trigger('next_song', '已切下一首')">
          <SkipForward :size="14" />
          <span>切下一首</span>
        </button>
        <button class="act-btn" :disabled="busy" @click="trigger('snow_toggle', '已切换雪花氛围')">
          <Snowflake :size="14" />
          <span>雪花氛围</span>
        </button>
        <button class="act-btn" :disabled="busy" @click="trigger('open_giftbox', '已拆开神秘盲盒')">
          <Play :size="14" />
          <span>拆盲盒</span>
        </button>
        <button class="act-btn" :disabled="busy" @click="trigger('blow_candles', '已吹灭生日蜡烛')">
          <HeartHandshake :size="14" />
          <span>吹蜡烛</span>
        </button>
        <button class="act-btn" :disabled="busy" @click="trigger('floral_burst', '已撒一把花束')">
          <Sparkles :size="14" />
          <span>花束连插</span>
        </button>
      </div>
    </section>

    <!-- Compact Live Danmaku & Gift Feed -->
    <section class="dock-card feed-card">
      <div class="sec-title"><MessageSquare :size="13" /> 实时弹幕与礼物 ({{ chatFeed.length }})</div>
      <div class="feed-list">
        <div v-if="!chatFeed.length" class="feed-empty">等待弹幕或礼物事件…</div>
        <div
          v-for="(ev, idx) in chatFeed.slice(-14).reverse()"
          :key="ev.event_id || idx"
          class="feed-row"
          :class="ev.type"
        >
          <span class="f-user">{{ ev.user?.display_name || '观众' }}</span>
          <span class="f-text">
            <template v-if="ev.type === 'gift'">🎁 送出 {{ ev.payload?.gift_name }} ×{{ ev.payload?.gift_count || 1 }}</template>
            <template v-else-if="ev.type === 'super_chat'">✨ SC ¥{{ ev.payload?.price_cny }}：{{ ev.payload?.text }}</template>
            <template v-else-if="ev.type === 'guard'">⚓ 开通了大航海！</template>
            <template v-else>{{ ev.payload?.text }}</template>
          </span>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.dock-shell {
  width: 100%;
  max-width: 100vw;
  box-sizing: border-box;
  overflow-x: hidden;
  min-height: 100vh;
  padding: 10px;
  display: flex;
  flex-direction: column;
  gap: 10px;
  background: #0a1020;
  color: #f1f5f9;
  font-family: 'HarmonyOS Sans SC', 'PingFang SC', 'Microsoft YaHei', sans-serif;
  font-size: 12.5px;
}
.dock-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 12px;
  border-radius: 12px;
  background: rgba(15, 23, 42, 0.9);
  border: 1px solid rgba(148, 163, 184, 0.2);
}
.dock-status { display: flex; align-items: center; gap: 9px; }
.dot { width: 10px; height: 10px; border-radius: 50%; background: #64748b; flex-shrink: 0; }
.dot.connected { background: #22c55e; box-shadow: 0 0 8px #22c55e; }
.dot.connecting { background: #f59e0b; box-shadow: 0 0 8px #f59e0b; }
.dot.error { background: #ef4444; box-shadow: 0 0 8px #ef4444; }
.dock-title { font-weight: 900; font-size: 13.5px; display: flex; align-items: center; gap: 6px; }
.live-tag { font-size: 10px; padding: 1px 6px; border-radius: 999px; background: #e11d48; color: #fff; font-weight: 800; }
.dock-sub { font-size: 11px; color: #94a3b8; }
.icon-btn {
  background: rgba(148, 163, 184, 0.14);
  border: 1px solid rgba(148, 163, 184, 0.24);
  color: #e2e8f0;
  border-radius: 8px;
  padding: 6px;
  cursor: pointer;
  display: grid;
  place-items: center;
}
.dock-safety {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 6px;
}
.safety-btn {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 3px;
  min-width: 0;
  padding: 7px 3px;
  border-radius: 10px;
  border: 1px solid rgba(148, 163, 184, 0.22);
  background: rgba(30, 41, 59, 0.85);
  color: #f8fafc;
  font-size: 11px;
  font-weight: 800;
  cursor: pointer;
}
.safety-btn.panic.active { background: #dc2626; border-color: #fca5a5; }
.safety-btn.quiet.active { background: #0284c7; border-color: #7dd3fc; }
.dock-card {
  padding: 10px;
  border-radius: 12px;
  background: rgba(15, 23, 42, 0.82);
  border: 1px solid rgba(148, 163, 184, 0.16);
}
.sec-title { font-size: 11.5px; font-weight: 800; color: #9be4ff; margin-bottom: 8px; display: flex; align-items: center; gap: 5px; }
.view-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 6px;
}
.view-pill {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 4px;
  min-width: 0;
  padding: 6px 6px;
  border-radius: 8px;
  border: 1px solid rgba(148, 163, 184, 0.2);
  background: rgba(30, 41, 59, 0.7);
  color: #e2e8f0;
  font-size: 11.5px;
  font-weight: 700;
  cursor: pointer;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.view-pill.active {
  background: linear-gradient(135deg, rgba(92, 200, 255, 0.26), rgba(139, 139, 255, 0.26));
  border-color: #5cc8ff;
  color: #ffffff;
}
.action-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 6px;
}
.act-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 5px;
  min-width: 0;
  padding: 7px 6px;
  border-radius: 8px;
  border: 1px solid rgba(148, 163, 184, 0.2);
  background: rgba(30, 41, 59, 0.75);
  color: #f1f5f9;
  font-size: 11.5px;
  font-weight: 700;
  cursor: pointer;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.feed-card { flex: 1; display: flex; flex-direction: column; min-height: 160px; }
.feed-list { flex: 1; overflow-y: auto; display: flex; flex-direction: column; gap: 5px; max-height: 280px; }
.feed-empty { color: #64748b; text-align: center; padding: 18px 0; font-size: 12px; }
.feed-row {
  padding: 5px 8px;
  border-radius: 7px;
  background: rgba(30, 41, 59, 0.55);
  line-height: 1.35;
  word-break: break-all;
}
.feed-row.gift, .feed-row.super_chat, .feed-row.guard {
  background: rgba(243, 208, 139, 0.14);
  border-left: 3px solid #f3d08b;
}
.f-user { font-weight: 800; color: #9be4ff; margin-right: 5px; }
.f-text { color: #e2e8f0; }
</style>
