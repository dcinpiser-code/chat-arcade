<script setup lang="ts">
import { ref, watch } from 'vue'

const props = withDefaults(
  defineProps<{
    value: number
    duration?: number
    pad?: number
  }>(),
  { duration: 380, pad: 0 },
)

const display = ref(Math.round(props.value || 0))
let raf = 0

watch(
  () => props.value,
  (nextVal) => {
    const target = Math.round(Number(nextVal) || 0)
    const start = display.value
    if (start === target) return
    if (raf) cancelAnimationFrame(raf)
    const t0 = performance.now()
    const dur = props.duration
    const step = (now: number) => {
      const p = Math.max(0, Math.min(1, (now - t0) / dur))
      const eased = 1 - Math.pow(1 - p, 3)
      display.value = Math.round(start + (target - start) * eased)
      if (p < 1) {
        raf = requestAnimationFrame(step)
      } else {
        display.value = target
        raf = 0
      }
    }
    raf = requestAnimationFrame(step)
  },
  { immediate: true },
)
</script>

<template>
  <span class="tabular">{{ pad > 0 ? String(display).padStart(pad, '0') : display }}</span>
</template>
