<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { playWheelTick } from '../vfx/vfxAudio'
import { state } from '../api'

const props = defineProps<{
  items: string[]
  winner?: string
  updatedAt?: number | null
}>()

const canvasRef = ref<HTMLCanvasElement | null>(null)
const slices = computed(() => {
  const list = (props.items || []).filter(Boolean)
  if (list.length >= 2) return list.slice(0, 12)
  return ['猫耳撒娇十秒', '清唱一小段副歌', '比大爱心', '喝水休息', '夸夸观众']
})

const PALETTE = ['#38bdf8', '#f472b6', '#fbbf24', '#818cf8', '#34d399', '#fb7185']
let angle = 0
let raf = 0

function drawWheel(rot: number) {
  const c = canvasRef.value
  if (!c) return
  const ctx = c.getContext('2d')
  if (!ctx) return
  const W = c.width
  const H = c.height
  const cx = W / 2
  const cy = H / 2
  const r = Math.min(W, H) * 0.44
  const n = slices.value.length
  const arc = (Math.PI * 2) / n

  ctx.clearRect(0, 0, W, H)

  for (let i = 0; i < n; i++) {
    const start = rot + i * arc
    const end = start + arc
    ctx.beginPath()
    ctx.moveTo(cx, cy)
    ctx.arc(cx, cy, r, start, end)
    ctx.closePath()
    ctx.fillStyle = PALETTE[i % PALETTE.length]
    ctx.fill()
    ctx.lineWidth = 2.5
    ctx.strokeStyle = 'rgba(15, 23, 42, 0.85)'
    ctx.stroke()

    ctx.save()
    ctx.translate(cx, cy)
    ctx.rotate(start + arc / 2)
    ctx.textAlign = 'right'
    ctx.fillStyle = '#0f172a'
    ctx.font = 'bold 14px "Microsoft YaHei UI", sans-serif'
    const label = slices.value[i].slice(0, 8)
    ctx.fillText(label, r - 14, 5)
    ctx.restore()
  }

  // Center cap
  ctx.beginPath()
  ctx.arc(cx, cy, 22, 0, Math.PI * 2)
  ctx.fillStyle = '#0f172a'
  ctx.fill()
  ctx.lineWidth = 3
  ctx.strokeStyle = '#fde68a'
  ctx.stroke()

  // Top pointer at 12 o'clock
  ctx.beginPath()
  ctx.moveTo(cx - 11, cy - r - 10)
  ctx.lineTo(cx + 11, cy - r - 10)
  ctx.lineTo(cx, cy - r + 12)
  ctx.closePath()
  ctx.fillStyle = '#fde68a'
  ctx.fill()
}

function spinToWinner() {
  if (raf) cancelAnimationFrame(raf)
  const n = slices.value.length
  const idx = Math.max(0, slices.value.indexOf(props.winner || ''))
  const arc = (Math.PI * 2) / n
  // Target angle so slice `idx` lands at -PI/2 (12 o'clock)
  const target = -Math.PI / 2 - (idx + 0.5) * arc + Math.PI * 2 * 5
  const start = angle
  const t0 = performance.now()
  const dur = 1600
  let lastSlice = -1

  const step = (now: number) => {
    const p = Math.max(0, Math.min(1, (now - t0) / dur))
    const eased = 1 - Math.pow(1 - p, 3)
    angle = start + (target - start) * eased
    const curSlice = Math.floor(((angle % (Math.PI * 2)) + Math.PI * 2) / arc)
    if (curSlice !== lastSlice && p < 0.92) {
      lastSlice = curSlice
      if (state.settings?.sound_enabled) playWheelTick(state.settings?.sound_volume ?? 0.5)
    }
    drawWheel(angle)
    if (p < 1) {
      raf = requestAnimationFrame(step)
    } else {
      raf = 0
    }
  }
  raf = requestAnimationFrame(step)
}

watch(() => [props.winner, props.updatedAt], () => spinToWinner())
onMounted(() => {
  if (props.winner) spinToWinner()
  else drawWheel(0)
})
onUnmounted(() => { if (raf) cancelAnimationFrame(raf) })
</script>

<template>
  <canvas ref="canvasRef" width="320" height="320" class="spin-wheel-canvas" />
</template>

<style scoped>
.spin-wheel-canvas { width: 280px; height: 280px; flex-shrink: 0; filter: drop-shadow(0 8px 24px rgba(92, 200, 255, 0.35)); }
</style>
