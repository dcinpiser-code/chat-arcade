<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue'
import {
  drawChibiCharacter,
  preloadAllArchetypes,
  spawnBurst,
  stepAndDrawParticles,
  type FleetAvatarSpec,
  type Particle,
} from '../fleet/fleetCanvasRenderer'

const props = withDefaults(
  defineProps<{
    avatar: FleetAvatarSpec
    guardLevel?: number | null
    action?: string
    concertMode?: boolean
    width?: number
    height?: number
  }>(),
  {
    guardLevel: 3,
    action: 'idle',
    concertMode: false,
    width: 240,
    height: 210,
  },
)

const canvasRef = ref<HTMLCanvasElement | null>(null)
const particles: Particle[] = []
let rafId = 0
let lastTs = 0
let lastBurstAt = 0

function frame(ts: number) {
  const cv = canvasRef.value
  if (!cv) {
    rafId = requestAnimationFrame(frame)
    return
  }
  const dpr = Math.min(2, window.devicePixelRatio || 1)
  if (cv.width !== Math.round(props.width * dpr) || cv.height !== Math.round(props.height * dpr)) {
    cv.width = Math.round(props.width * dpr)
    cv.height = Math.round(props.height * dpr)
  }
  const ctx = cv.getContext('2d')
  if (!ctx) {
    rafId = requestAnimationFrame(frame)
    return
  }

  const dt = lastTs ? Math.min(0.05, (ts - lastTs) / 1000) : 0.016
  lastTs = ts
  const t = ts / 1000

  ctx.save()
  ctx.scale(dpr, dpr)
  ctx.clearRect(0, 0, props.width, props.height)

  const cx = props.width / 2
  const groundY = props.height - 26

  // Subtle studio spotlight gradient
  const sg = ctx.createRadialGradient(cx, groundY - 60, 10, cx, groundY - 60, 105)
  sg.addColorStop(0, 'rgba(56, 189, 248, 0.14)')
  sg.addColorStop(1, 'rgba(56, 189, 248, 0)')
  ctx.fillStyle = sg
  ctx.fillRect(0, 0, props.width, props.height)

  if (props.action === 'firework' && ts - lastBurstAt > 850) {
    lastBurstAt = ts
    spawnBurst(particles, cx, groundY - 125, 'firework')
  } else if (props.action === 'toast' && ts - lastBurstAt > 950) {
    lastBurstAt = ts
    spawnBurst(particles, cx, groundY - 88, 'toast')
  } else if (props.action === 'cheer' && ts - lastBurstAt > 1200) {
    lastBurstAt = ts
    spawnBurst(particles, cx, groundY - 95, 'sparkle')
  }

  drawChibiCharacter(ctx, {
    x: cx,
    y: groundY,
    avatar: props.avatar,
    guardLevel: props.guardLevel,
    action: props.action,
    facing: 'right',
    concertMode: props.concertMode,
    t,
    scale: 1.05,
  })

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
  <canvas ref="canvasRef" :style="{ width: `${width}px`, height: `${height}px`, display: 'block' }" />
</template>
