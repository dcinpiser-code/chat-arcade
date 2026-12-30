<script setup lang="ts">
import { computed } from 'vue'

const props = withDefaults(
  defineProps<{
    name: string
    size?: number
  }>(),
  { size: 20 },
)

const uid = computed(() => `ai-${props.name}-${Math.random().toString(36).slice(2, 7)}`)
</script>

<template>
  <svg
    :width="size"
    :height="size"
    viewBox="0 0 24 24"
    fill="none"
    class="anime-icon"
    aria-hidden="true"
  >
    <defs>
      <linearGradient :id="`${uid}-gold`" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" stop-color="#fff3c4" />
        <stop offset="50%" stop-color="#fbbf24" />
        <stop offset="100%" stop-color="#d97706" />
      </linearGradient>
      <linearGradient :id="`${uid}-pink`" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" stop-color="#ffe4f2" />
        <stop offset="55%" stop-color="#ff7eb6" />
        <stop offset="100%" stop-color="#db2777" />
      </linearGradient>
      <linearGradient :id="`${uid}-aqua`" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" stop-color="#e0f7ff" />
        <stop offset="55%" stop-color="#5cc8ff" />
        <stop offset="100%" stop-color="#6366f1" />
      </linearGradient>
    </defs>

    <!-- Crown -->
    <template v-if="name === 'crown'">
      <path d="M3 18L5 8L9.5 12.5L12 5L14.5 12.5L19 8L21 18H3Z" :fill="`url(#${uid}-gold)`" stroke="#fff7d6" stroke-width="1.3" stroke-linejoin="round" />
      <rect x="4" y="18.5" width="16" height="2.2" rx="1" :fill="`url(#${uid}-pink)`" />
      <circle cx="12" cy="4.2" r="1.3" fill="#fff7d6" />
    </template>

    <!-- Anchor / Guard -->
    <template v-else-if="name === 'anchor'">
      <circle cx="12" cy="5.5" r="2.2" :stroke="`url(#${uid}-gold)`" stroke-width="1.8" />
      <path d="M12 7.8V20M7 11H17M5 14C5 18 8 20.5 12 20.5C16 20.5 19 18 19 14" :stroke="`url(#${uid}-aqua)`" stroke-width="2" stroke-linecap="round" />
    </template>

    <!-- Cake -->
    <template v-else-if="name === 'cake'">
      <rect x="4" y="11" width="16" height="9" rx="2.5" :fill="`url(#${uid}-pink)`" stroke="#ffe4f2" stroke-width="1.2" />
      <path d="M4 14.5C6 16 8 13 10 14.5C12 16 14 13 16 14.5C18 16 19 14 20 14.5" stroke="#fff" stroke-width="1.6" stroke-linecap="round" />
      <rect x="11" y="6" width="2" height="5" rx="0.8" fill="#9be4ff" />
      <path d="M12 2.5C13.2 4 13.5 5 12 6C10.5 5 10.8 4 12 2.5Z" :fill="`url(#${uid}-gold)`" />
    </template>

    <!-- Gift -->
    <template v-else-if="name === 'gift'">
      <rect x="4" y="10" width="16" height="10" rx="2" :fill="`url(#${uid}-pink)`" stroke="#ffe4f2" stroke-width="1.2" />
      <rect x="3" y="7" width="18" height="3.5" rx="1.2" :fill="`url(#${uid}-gold)`" />
      <rect x="10.8" y="7" width="2.4" height="13" fill="#fff3c4" />
      <path d="M12 7C9.5 4 7 5 9 7M12 7C14.5 4 17 5 15 7" stroke="#fff3c4" stroke-width="1.5" stroke-linecap="round" />
    </template>

    <!-- Marshmallow -->
    <template v-else-if="name === 'marshmallow'">
      <rect x="3.5" y="5" width="17" height="14" rx="5" :fill="`url(#${uid}-pink)`" stroke="#fff" stroke-width="1.3" />
      <path d="M5 7L12 13L19 7" stroke="#fff7fb" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" />
      <circle cx="18.5" cy="5.5" r="2" :fill="`url(#${uid}-gold)`" />
    </template>

    <!-- Music -->
    <template v-else-if="name === 'music'">
      <path d="M9 17.5V6.5L19 4.5V15.5" :stroke="`url(#${uid}-aqua)`" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" />
      <circle cx="7" cy="18" r="2.6" :fill="`url(#${uid}-pink)`" stroke="#fff" stroke-width="1.1" />
      <circle cx="17" cy="16" r="2.6" :fill="`url(#${uid}-gold)`" stroke="#fff" stroke-width="1.1" />
    </template>

    <!-- Trophy / Raffle -->
    <template v-else-if="name === 'trophy' || name === 'raffle'">
      <path d="M7 4H17V10C17 12.8 14.8 15 12 15C9.2 15 7 12.8 7 10V4Z" :fill="`url(#${uid}-gold)`" stroke="#fff7d6" stroke-width="1.2" />
      <path d="M7 6H4.5C4.5 9 5.5 10.5 7 10.5M17 6H19.5C19.5 9 18.5 10.5 17 10.5" stroke="#fde68a" stroke-width="1.5" stroke-linecap="round" />
      <path d="M12 15V19M8.5 19.5H15.5" stroke="#fde68a" stroke-width="2" stroke-linecap="round" />
    </template>

    <!-- Poll -->
    <template v-else-if="name === 'poll'">
      <rect x="4" y="12" width="4" height="8" rx="1.2" :fill="`url(#${uid}-aqua)`" />
      <rect x="10" y="6" width="4" height="14" rx="1.2" :fill="`url(#${uid}-pink)`" />
      <rect x="16" y="9" width="4" height="11" rx="1.2" :fill="`url(#${uid}-gold)`" />
    </template>

    <!-- Draw / Wand -->
    <template v-else-if="name === 'draw' || name === 'wand'">
      <path d="M4 20L15 9" :stroke="`url(#${uid}-gold)`" stroke-width="2.4" stroke-linecap="round" />
      <path d="M16 3L17.2 6.2L20.5 7.4L17.2 8.6L16 11.8L14.8 8.6L11.5 7.4L14.8 6.2L16 3Z" :fill="`url(#${uid}-pink)`" stroke="#fff" stroke-width="0.9" />
    </template>

    <!-- Queue -->
    <template v-else-if="name === 'queue'">
      <rect x="4" y="5" width="16" height="3.2" rx="1.5" :fill="`url(#${uid}-aqua)`" />
      <rect x="4" y="10.4" width="16" height="3.2" rx="1.5" :fill="`url(#${uid}-pink)`" />
      <rect x="4" y="15.8" width="12" height="3.2" rx="1.5" :fill="`url(#${uid}-gold)`" />
    </template>

    <!-- Tree -->
    <template v-else-if="name === 'tree'">
      <path d="M12 3L17.5 10.5H14.5L19 16.5H5L9.5 10.5H6.5L12 3Z" :fill="`url(#${uid}-aqua)`" stroke="#e0f7ff" stroke-width="1.2" stroke-linejoin="round" />
      <rect x="10.5" y="16.5" width="3" height="4" rx="0.8" :fill="`url(#${uid}-gold)`" />
    </template>

    <!-- Snowman -->
    <template v-else-if="name === 'snowman'">
      <circle cx="12" cy="15.5" r="5" :fill="`url(#${uid}-aqua)`" stroke="#fff" stroke-width="1.2" />
      <circle cx="12" cy="8.5" r="3.4" fill="#ffffff" stroke="#bae6fd" stroke-width="1.2" />
      <path d="M9.5 11.5H14.5" :stroke="`url(#${uid}-pink)`" stroke-width="2" stroke-linecap="round" />
    </template>

    <!-- Target / Goal -->
    <template v-else-if="name === 'target'">
      <circle cx="12" cy="12" r="8.5" :stroke="`url(#${uid}-aqua)`" stroke-width="2" />
      <circle cx="12" cy="12" r="4.8" :stroke="`url(#${uid}-pink)`" stroke-width="2" />
      <circle cx="12" cy="12" r="2" :fill="`url(#${uid}-gold)`" />
    </template>

    <!-- Timer -->
    <template v-else-if="name === 'timer'">
      <circle cx="12" cy="13" r="7.5" :stroke="`url(#${uid}-aqua)`" stroke-width="2" />
      <path d="M12 9V13L14.8 14.8" :stroke="`url(#${uid}-gold)`" stroke-width="2" stroke-linecap="round" />
      <path d="M9.5 3.5H14.5" :stroke="`url(#${uid}-pink)`" stroke-width="2" stroke-linecap="round" />
    </template>

    <!-- Cloud -->
    <template v-else-if="name === 'cloud'">
      <path d="M7 18H17.5C19.4 18 21 16.4 21 14.5C21 12.7 19.6 11.2 17.8 11C17.2 8.2 14.8 6 11.8 6C8.6 6 6 8.5 5.8 11.6C4.2 12.1 3 13.6 3 15.3C3 16.8 4.8 18 7 18Z" :fill="`url(#${uid}-aqua)`" stroke="#fff" stroke-width="1.2" />
    </template>

    <!-- Heart -->
    <template v-else-if="name === 'heart'">
      <path d="M12 20.5C12 20.5 4 15.2 4 9.6C4 7 6 5 8.5 5C10.1 5 11.4 5.8 12 7C12.6 5.8 13.9 5 15.5 5C18 5 20 7 20 9.6C20 15.2 12 20.5 12 20.5Z" :fill="`url(#${uid}-pink)`" stroke="#fff" stroke-width="1.2" />
    </template>

    <!-- Default Sparkle / Star -->
    <template v-else>
      <path d="M12 2.5L14.4 9.2L21.5 11.5L14.4 13.8L12 20.5L9.6 13.8L2.5 11.5L9.6 9.2L12 2.5Z" :fill="`url(#${uid}-gold)`" stroke="#fff7d6" stroke-width="1.2" stroke-linejoin="round" />
    </template>
  </svg>
</template>

<style scoped>
.anime-icon {
  display: inline-block;
  vertical-align: middle;
  flex-shrink: 0;
  filter: drop-shadow(0 2px 6px rgba(255, 190, 225, 0.35));
}
</style>
