<script setup lang="ts">
import { computed, onMounted, onUnmounted, reactive, watch } from 'vue'
import FleetAvatarSvg from './FleetAvatarSvg.vue'

const props = defineProps<{
  fleet: any
  previewBg?: boolean
}>()

const members = computed<any[]>(() => props.fleet?.members || [])
const layoutMode = computed(() => props.fleet?.config?.layout_mode || 'roam')
const stageHeight = computed(() => Number(props.fleet?.config?.stage_height || 185))

const posMap = reactive<Record<string, { x: number; dir: 'left' | 'right'; walking: boolean }>>({})
let timer: number | undefined

function seedPositions() {
  const list = members.value
  list.forEach((m, idx) => {
    if (!posMap[m.uid_key]) {
      const pct = 12 + ((idx * 19 + 7) % 76)
      posMap[m.uid_key] = { x: pct, dir: idx % 2 === 0 ? 'right' : 'left', walking: false }
    }
  })
}

watch(members, seedPositions, { immediate: true })

onMounted(() => {
  timer = window.setInterval(() => {
    if (layoutMode.value !== 'roam') return
    for (const m of members.value) {
      const p = posMap[m.uid_key]
      if (!p) continue
      if (Math.random() < 0.45) {
        p.walking = false
        continue
      }
      const step = (Math.random() - 0.5) * 18
      const nextX = Math.max(7, Math.min(93, p.x + step))
      p.dir = nextX >= p.x ? 'right' : 'left'
      p.x = nextX
      p.walking = true
    }
  }, 2400)
})

onUnmounted(() => {
  if (timer) clearInterval(timer)
})

function memberLeftPct(m: any, idx: number, total: number): number {
  if (layoutMode.value === 'seated') {
    if (total <= 1) return 50
    const span = Math.min(82, total * 12)
    const start = 50 - span / 2
    return start + (idx / (total - 1)) * span
  }
  return posMap[m.uid_key]?.x ?? 50
}

function guardBadge(gl: number | null | undefined): { label: string; color: string } | null {
  if (gl === 1) return { label: '总督', color: '#F59E0B' }
  if (gl === 2) return { label: '提督', color: '#A78BFA' }
  if (gl === 3) return { label: '舰长', color: '#38BDF8' }
  return null
}
</script>

<template>
  <div class="fleet-stage" :class="{ 'fleet-preview-bg': previewBg }" :style="{ height: `${stageHeight + 56}px` }">
    <div v-if="members.length === 0 && previewBg" class="fleet-empty-hint">
      当前暂无在舰席位 · 在控制台点击「生成演示大航海席位」即可预览
    </div>
    <div
      v-for="(m, idx) in members"
      :key="m.uid_key"
      class="fleet-slot"
      :style="{
        left: `${memberLeftPct(m, idx, members.length)}%`,
        zIndex: m.guard_level === 1 ? 30 : m.guard_level === 2 ? 20 : 10,
      }"
    >
      <div v-if="m.bubble_text" class="fleet-bubble">{{ m.bubble_text }}</div>
      <FleetAvatarSvg
        :avatar="m.avatar"
        :guard-level="m.guard_level"
        :action="m.action !== 'idle' ? m.action : (layoutMode === 'roam' && posMap[m.uid_key]?.walking ? 'walk' : 'idle')"
        :speaking="m.speaking"
        :facing="layoutMode === 'roam' ? (posMap[m.uid_key]?.dir || 'right') : 'right'"
        :size="110"
      />
      <div class="fleet-nameplate">
        <span
          v-if="guardBadge(m.guard_level)"
          class="fleet-tier-tag"
          :style="{ background: guardBadge(m.guard_level)!.color }"
        >
          {{ guardBadge(m.guard_level)!.label }}
        </span>
        <span class="fleet-name">{{ m.display_name }}</span>
        <span v-if="m.custom_title" class="fleet-custom-title">{{ m.custom_title }}</span>
      </div>
    </div>
  </div>
</template>

<style scoped>
.fleet-stage {
  position: fixed;
  left: 0;
  right: 0;
  bottom: 0;
  pointer-events: none;
  overflow: visible;
}
.fleet-preview-bg {
  background: linear-gradient(180deg, transparent 0%, rgba(13, 14, 18, 0.45) 100%);
}
.fleet-empty-hint {
  position: absolute;
  left: 50%;
  bottom: 28px;
  transform: translateX(-50%);
  padding: 8px 16px;
  border-radius: 999px;
  background: rgba(20, 22, 28, 0.85);
  border: 1px solid rgba(255, 255, 255, 0.12);
  color: #cbd5e1;
  font-size: 13px;
}
.fleet-slot {
  position: absolute;
  bottom: 12px;
  transform: translateX(-50%);
  display: flex;
  flex-direction: column;
  align-items: center;
  transition: left 2.1s cubic-bezier(0.22, 1, 0.36, 1);
}
.fleet-bubble {
  max-width: 190px;
  margin-bottom: 6px;
  padding: 5px 11px;
  border-radius: 12px;
  background: rgba(20, 22, 28, 0.92);
  border: 1px solid rgba(255, 255, 255, 0.18);
  color: #f8fafc;
  font-size: 12px;
  font-weight: 600;
  line-height: 1.35;
  text-align: center;
  box-shadow: 0 6px 18px rgba(0, 0, 0, 0.42);
  word-break: break-word;
}
.fleet-nameplate {
  margin-top: -4px;
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 3px 9px;
  border-radius: 999px;
  background: rgba(13, 14, 18, 0.88);
  border: 1px solid rgba(255, 255, 255, 0.16);
  color: #f8fafc;
  font-size: 11.5px;
  font-weight: 700;
  white-space: nowrap;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.45);
}
.fleet-tier-tag {
  padding: 1px 5px;
  border-radius: 999px;
  color: #0d0e12;
  font-size: 10px;
  font-weight: 800;
}
.fleet-custom-title {
  color: #fde68a;
  font-size: 10.5px;
  font-weight: 600;
}
</style>
