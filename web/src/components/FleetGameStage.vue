<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import {
  drawChibiCharacter,
  drawNameplate,
  drawSpeechBubble,
  preloadAllArchetypes,
  spawnBurst,
  stepAndDrawParticles,
  type Particle,
} from '../fleet/fleetCanvasRenderer'

const props = defineProps<{
  fleet: any
  previewBg?: boolean
  concertMode?: boolean
}>()

const canvasRef = ref<HTMLCanvasElement | null>(null)
const members = computed<any[]>(() => props.fleet?.members || [])
const layoutMode = computed(() => props.fleet?.config?.layout_mode || 'roam')
const stageHeight = computed(() => Number(props.fleet?.config?.stage_height || 210))

interface SimAgent {
  x: number
  targetX: number
  facing: 'left' | 'right'
  walking: boolean
  nextThinkAt: number
  lastFxAt: number
  lastGreetAt: number
}

const simMap = new Map<string, SimAgent>()
const particles: Particle[] = []
let rafId = 0
let lastTs = 0

function syncAgents(width: number) {
  const list = members.value
  const seen = new Set<string>()
  list.forEach((m, idx) => {
    seen.add(m.uid_key)
    if (!simMap.has(m.uid_key)) {
      const startX = Math.max(90, Math.min(width - 90, ((idx + 1) / (list.length + 1)) * width))
      simMap.set(m.uid_key, {
        x: startX,
        targetX: startX,
        facing: idx % 2 === 0 ? 'right' : 'left',
        walking: false,
        nextThinkAt: performance.now() + 800 + Math.random() * 1800,
        lastFxAt: 0,
        lastGreetAt: 0,
      })
    }
  })
  for (const k of simMap.keys()) {
    if (!seen.has(k)) simMap.delete(k)
  }
}

watch(members, () => {
  const w = canvasRef.value?.clientWidth || 1280
  syncAgents(w)
}, { immediate: true })

function frame(ts: number) {
  const cv = canvasRef.value
  if (!cv) {
    rafId = requestAnimationFrame(frame)
    return
  }
  const dpr = Math.min(2, window.devicePixelRatio || 1)
  const w = cv.clientWidth || 1280
  const h = cv.clientHeight || stageHeight.value + 88
  if (cv.width !== Math.round(w * dpr) || cv.height !== Math.round(h * dpr)) {
    cv.width = Math.round(w * dpr)
    cv.height = Math.round(h * dpr)
  }
  const ctx = cv.getContext('2d')
  if (!ctx) {
    rafId = requestAnimationFrame(frame)
    return
  }

  const dt = lastTs ? Math.min(0.05, (ts - lastTs) / 1000) : 0.016
  lastTs = ts
  const t = ts / 1000

  syncAgents(w)
  ctx.save()
  ctx.scale(dpr, dpr)
  ctx.clearRect(0, 0, w, h)

  const groundY = h - 34
  const list = members.value
  const total = list.length

  // Update simulation
  list.forEach((m, idx) => {
    const ag = simMap.get(m.uid_key)!
    if (layoutMode.value === 'seated') {
      const span = Math.min(w - 160, Math.max(220, total * 145))
      const slotX = total <= 1 ? w / 2 : (w - span) / 2 + (idx / (total - 1)) * span
      ag.x += (slotX - ag.x) * Math.min(1, dt * 5)
      ag.walking = Math.abs(slotX - ag.x) > 4
      ag.facing = slotX >= w / 2 ? 'left' : 'right'
    } else {
      if (m.action === 'hug' && m.target_uid && simMap.has(m.target_uid)) {
        const tgt = simMap.get(m.target_uid)!
        ag.targetX = tgt.x + (ag.x < tgt.x ? -46 : 46)
        if (Math.abs(ag.targetX - ag.x) < 12 && ts - ag.lastGreetAt > 1200) {
          ag.lastGreetAt = ts
          spawnBurst(particles, (ag.x + tgt.x) / 2, groundY - 68, 'heart')
        }
      } else if (ts > ag.nextThinkAt) {
        ag.nextThinkAt = ts + 2200 + Math.random() * 2400
        if (Math.random() < 0.35) {
          ag.targetX = ag.x
        } else {
          const step = (Math.random() - 0.5) * 260
          ag.targetX = Math.max(85, Math.min(w - 85, ag.x + step))
        }
      }
      const dx = ag.targetX - ag.x
      const speed = m.action === 'dash' ? 210 : m.action === 'hug' ? 165 : 68
      if (Math.abs(dx) > 3) {
        ag.facing = dx >= 0 ? 'right' : 'left'
        ag.x += Math.sign(dx) * Math.min(Math.abs(dx), speed * dt)
        ag.walking = true
        if (m.action === 'dash' && ts - ag.lastFxAt > 120) {
          ag.lastFxAt = ts
          spawnBurst(particles, ag.x, groundY - 4, 'dust')
        }
      } else {
        ag.walking = false
      }
    }

    // Periodic action particles
    if (m.action === 'firework' && ts - ag.lastFxAt > 900) {
      ag.lastFxAt = ts
      spawnBurst(particles, ag.x + (Math.random() - 0.5) * 30, groundY - 125, 'firework')
    } else if (m.action === 'toast' && ts - ag.lastFxAt > 1100) {
      ag.lastFxAt = ts
      spawnBurst(particles, ag.x, groundY - 88, 'toast')
    } else if ((m.action === 'cheer' || props.concertMode) && ts - ag.lastFxAt > 1500) {
      ag.lastFxAt = ts
      spawnBurst(particles, ag.x, groundY - 96, 'sparkle')
    } else if (m.action === 'rest' && ts - ag.lastFxAt > 1400) {
      ag.lastFxAt = ts
      particles.push({
        x: ag.x + 18,
        y: groundY - 96,
        vx: 8,
        vy: -22,
        life: 1.3,
        maxLife: 1.3,
        size: 13,
        color: '#9BE4FF',
        kind: 'zzz',
      })
    }
  })

  // Proximity auto-greeting hearts
  if (layoutMode.value === 'roam' && list.length > 1) {
    for (let i = 0; i < list.length; i++) {
      for (let j = i + 1; j < list.length; j++) {
        const a = simMap.get(list[i].uid_key)!
        const b = simMap.get(list[j].uid_key)!
        if (Math.abs(a.x - b.x) < 62 && ts - a.lastGreetAt > 6500 && ts - b.lastGreetAt > 6500) {
          a.lastGreetAt = ts
          b.lastGreetAt = ts
          spawnBurst(particles, (a.x + b.x) / 2, groundY - 72, 'heart')
        }
      }
    }
  }

  // Draw sorted by guard rank (lower rank in back, Governor on top)
  const ordered = [...list].sort((a, b) => (b.guard_level || 9) - (a.guard_level || 9))
  for (const m of ordered) {
    const ag = simMap.get(m.uid_key)!
    const hopY = ag.walking ? -Math.abs(Math.sin(t * 10)) * 8 : 0
    const tilt = ag.walking ? Math.sin(t * 10) * 0.045 : 0
    drawChibiCharacter(ctx, {
      x: ag.x,
      y: groundY,
      avatar: m.avatar,
      guardLevel: m.guard_level,
      action: m.action,
      facing: ag.facing,
      speaking: m.speaking,
      concertMode: props.concertMode,
      t,
      scale: 0.94,
      hopY,
      tilt,
    })
    drawNameplate(ctx, ag.x, groundY, m)
    if (m.bubble_text) {
      drawSpeechBubble(ctx, ag.x, groundY + hopY, m.bubble_text)
    }
  }

  stepAndDrawParticles(ctx, particles, dt)
  ctx.restore()
  rafId = requestAnimationFrame(frame)
}

onMounted(() => {
  preloadAllArchetypes()
  rafId = requestAnimationFrame(frame)
})

onUnmounted(() => {
  if (rafId) cancelAnimationFrame(rafId)
})
</script>

<template>
  <div class="fleet-stage" :class="{ 'fleet-preview-bg': previewBg }" :style="{ height: `${stageHeight + 88}px` }">
    <div v-if="members.length === 0 && previewBg" class="fleet-empty-hint">
      当前暂无在舰席位 · 在控制台点击「生成演示席位」即可预览
    </div>
    <canvas ref="canvasRef" class="fleet-canvas" />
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
  background: linear-gradient(180deg, transparent 0%, rgba(13, 14, 18, 0.5) 100%);
}
.fleet-canvas {
  width: 100%;
  height: 100%;
  display: block;
}
.fleet-empty-hint {
  position: absolute;
  left: 50%;
  bottom: 32px;
  transform: translateX(-50%);
  padding: 8px 16px;
  border-radius: 999px;
  background: rgba(20, 22, 28, 0.85);
  border: 1px solid rgba(255, 255, 255, 0.12);
  color: #cbd5e1;
  font-size: 13px;
}
</style>
