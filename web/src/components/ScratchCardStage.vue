<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import confetti from 'canvas-confetti'
import StudioIcon from './StudioIcon.vue'

const props = defineProps<{
  scratch: {
    active: boolean
    title: string
    prize_text: string
    prize_sub: string
    strokes: Array<{ x: number; y: number; r: number; user: string }>
    cleared_pct: number
    revealed: boolean
    contributors: string[]
  }
  animOn?: boolean
}>()

const foilCanvasRef = ref<HTMLCanvasElement | null>(null)

function drawFoil() {
  const c = foilCanvasRef.value
  if (!c) return
  const ctx = c.getContext('2d')
  if (!ctx) return
  const W = c.width
  const H = c.height

  ctx.globalCompositeOperation = 'source-over'
  ctx.clearRect(0, 0, W, H)

  if (props.scratch?.revealed) return

  const grad = ctx.createLinearGradient(0, 0, W, H)
  grad.addColorStop(0, '#94a3b8')
  grad.addColorStop(0.35, '#e2e8f0')
  grad.addColorStop(0.65, '#cbd5e1')
  grad.addColorStop(1, '#64748b')
  ctx.fillStyle = grad
  ctx.fillRect(0, 0, W, H)

  ctx.fillStyle = 'rgba(255,255,255,0.35)'
  for (let i = 0; i < 60; i++) {
    const sx = ((i * 97) % 100) * 0.01 * W
    const sy = ((i * 53) % 100) * 0.01 * H
    ctx.beginPath()
    ctx.arc(sx, sy, 1.5 + (i % 3), 0, Math.PI * 2)
    ctx.fill()
  }

  ctx.fillStyle = '#1e293b'
  ctx.font = 'bold 26px "Microsoft YaHei UI", sans-serif'
  ctx.textAlign = 'center'
  ctx.fillText('✨ 发弹幕「刮」或「刮1~20」一起刮开大奖 ✨', W / 2, H / 2 + 8)

  ctx.globalCompositeOperation = 'destination-out'
  for (const s of props.scratch?.strokes || []) {
    const cx = s.x * W
    const cy = s.y * H
    const rad = Math.max(46, (s.r || 0.13) * Math.min(W, H))
    const rg = ctx.createRadialGradient(cx, cy, rad * 0.25, cx, cy, rad)
    rg.addColorStop(0, 'rgba(0,0,0,1)')
    rg.addColorStop(1, 'rgba(0,0,0,0)')
    ctx.fillStyle = rg
    ctx.beginPath()
    ctx.arc(cx, cy, rad, 0, Math.PI * 2)
    ctx.fill()
  }
}

watch(
  () => [props.scratch?.strokes?.length, props.scratch?.revealed, props.scratch?.active],
  () => drawFoil(),
  { deep: true },
)

watch(
  () => props.scratch?.revealed,
  (rev, prev) => {
    if (rev && !prev && props.animOn !== false) {
      try {
        confetti({ particleCount: 70, spread: 80, origin: { y: 0.55 }, disableForReducedMotion: true })
      } catch {}
    }
  },
)

onMounted(() => drawFoil())
</script>

<template>
  <div class="anime-card border-beam scratch-stage">
    <div class="ov-head" style="justify-content:space-between;">
      <span class="anime-pill"><StudioIcon name="celebration" :size="16" /> {{ scratch?.title || '神秘星光刮刮乐' }}</span>
      <span class="ov-timer tabular">已刮开 {{ scratch?.cleared_pct || 0 }}%</span>
    </div>

    <div class="scratch-box">
      <div class="scratch-prize-layer" :class="{ 'holo-foil': scratch?.revealed }">
        <div class="prize-badge">{{ scratch?.revealed ? '🎉 恭喜解锁大奖！' : '🌟 神秘奖池' }}</div>
        <div class="prize-main">{{ scratch?.prize_text }}</div>
        <div class="prize-sub">{{ scratch?.prize_sub }}</div>
      </div>
      <canvas ref="foilCanvasRef" width="760" height="260" class="scratch-foil" />
    </div>

    <div v-if="scratch?.contributors?.length" class="scratch-contribs">
      <span>参与刮奖：</span>
      <span v-for="u in scratch.contributors.slice(-6)" :key="u" class="contrib-chip">{{ u }}</span>
    </div>
  </div>
</template>

<style scoped>
.scratch-stage { width: min(92vw, 820px); }
.scratch-box {
  position: relative;
  height: 260px;
  border-radius: 18px;
  overflow: hidden;
  border: 2px solid rgba(253, 230, 138, 0.65);
  background: linear-gradient(135deg, rgba(180, 83, 9, 0.35), rgba(219, 39, 119, 0.35), rgba(37, 99, 235, 0.35));
}
.scratch-prize-layer {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 20px;
  text-align: center;
  color: #fff;
}
.prize-badge {
  padding: 4px 14px;
  border-radius: 999px;
  background: linear-gradient(90deg, #fde68a, #f472b6);
  color: #1e1b4b;
  font-size: 12.5px;
  font-weight: 900;
  margin-bottom: 10px;
}
.prize-main { font-size: 26px; font-weight: 900; text-shadow: 0 2px 12px rgba(0, 0, 0, 0.55); }
.prize-sub { font-size: 14px; opacity: 0.9; margin-top: 6px; }
.scratch-foil { position: relative; z-index: 2; width: 100%; height: 100%; display: block; }
.scratch-contribs {
  display: flex; align-items: center; gap: 6px; flex-wrap: wrap;
  margin-top: 10px; font-size: 12.5px; color: #cbd5e1;
}
.contrib-chip {
  padding: 2px 9px; border-radius: 999px; background: rgba(92, 200, 255, 0.18);
  border: 1px solid rgba(155, 228, 255, 0.35); color: #e0f2fe; font-weight: 700;
}
</style>
