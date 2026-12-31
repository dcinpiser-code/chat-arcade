<script setup lang="ts">
import { computed } from 'vue'

const props = withDefaults(
  defineProps<{
    values: number[]
    color?: string
    height?: number
    width?: number
  }>(),
  {
    color: '#38BDF8',
    height: 28,
    width: 110,
  },
)

const pts = computed(() => {
  const arr = props.values.length ? props.values : [0, 0]
  const max = Math.max(10, ...arr)
  const min = Math.min(0, ...arr)
  const span = Math.max(1, max - min)
  const stepX = arr.length > 1 ? props.width / (arr.length - 1) : props.width
  return arr.map((v, i) => ({
    x: Number((i * stepX).toFixed(1)),
    y: Number((props.height - 4 - ((v - min) / span) * (props.height - 8)).toFixed(1)),
  }))
})

const linePath = computed(() => {
  const p = pts.value
  if (p.length < 2) return ''
  let d = `M ${p[0].x} ${p[0].y}`
  for (let i = 1; i < p.length; i++) {
    const cx = ((p[i - 1].x + p[i].x) / 2).toFixed(1)
    d += ` C ${cx} ${p[i - 1].y}, ${cx} ${p[i].y}, ${p[i].x} ${p[i].y}`
  }
  return d
})

const areaPath = computed(() => {
  if (!linePath.value) return ''
  const last = pts.value[pts.value.length - 1]
  return `${linePath.value} L ${last.x} ${props.height} L 0 ${props.height} Z`
})

const lastPt = computed(() => pts.value[pts.value.length - 1] || { x: 0, y: props.height / 2 })
const gradId = `gs-${Math.random().toString(36).slice(2, 8)}`
</script>

<template>
  <svg :width="width" :height="height" :viewBox="`0 0 ${width} ${height}`" style="overflow:visible;">
    <defs>
      <linearGradient :id="gradId" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" :stop-color="color" stop-opacity="0.38" />
        <stop offset="100%" :stop-color="color" stop-opacity="0.0" />
      </linearGradient>
    </defs>
    <path v-if="areaPath" :d="areaPath" :fill="`url(#${gradId})`" />
    <path v-if="linePath" :d="linePath" fill="none" :stroke="color" stroke-width="2" stroke-linecap="round" />
    <circle :cx="lastPt.x" :cy="lastPt.y" r="3" :fill="color" />
  </svg>
</template>
