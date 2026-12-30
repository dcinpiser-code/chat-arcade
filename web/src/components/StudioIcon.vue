<script setup lang="ts">
import { useId } from 'vue'

withDefaults(
  defineProps<{
    name: string
    size?: number
  }>(),
  { size: 18 },
)

const uid = useId()
</script>

<template>
  <svg
    :width="size"
    :height="size"
    viewBox="0 0 24 24"
    fill="none"
    class="studio-icon"
    aria-hidden="true"
  >
    <defs>
      <linearGradient :id="`${uid}-sky`" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" stop-color="#e0f7ff" />
        <stop offset="55%" stop-color="#5cc8ff" />
        <stop offset="100%" stop-color="#4f46e5" />
      </linearGradient>
      <linearGradient :id="`${uid}-pink`" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" stop-color="#ffe4f2" />
        <stop offset="55%" stop-color="#f472b6" />
        <stop offset="100%" stop-color="#db2777" />
      </linearGradient>
      <linearGradient :id="`${uid}-gold`" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" stop-color="#fef3c7" />
        <stop offset="55%" stop-color="#fbbf24" />
        <stop offset="100%" stop-color="#d97706" />
      </linearGradient>
      <linearGradient :id="`${uid}-mint`" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" stop-color="#d1fae5" />
        <stop offset="55%" stop-color="#34d399" />
        <stop offset="100%" stop-color="#059669" />
      </linearGradient>
    </defs>

    <!-- Dashboard / Cockpit -->
    <template v-if="name === 'dashboard'">
      <rect x="3" y="3" width="8" height="9" rx="2.2" :fill="`url(#${uid}-sky)`" />
      <rect x="13" y="3" width="8" height="5" rx="2" :fill="`url(#${uid}-gold)`" />
      <rect x="13" y="10" width="8" height="11" rx="2.2" :fill="`url(#${uid}-pink)`" />
      <rect x="3" y="14" width="8" height="7" rx="2" fill="#9be4ff" fill-opacity="0.7" />
    </template>

    <!-- Celebration -->
    <template v-else-if="name === 'celebration'">
      <path d="M12 2.5L14.4 9L21 11.5L14.4 14L12 20.5L9.6 14L3 11.5L9.6 9L12 2.5Z" :fill="`url(#${uid}-gold)`" stroke="#fff7d6" stroke-width="1" stroke-linejoin="round" />
      <circle cx="18.5" cy="5.5" r="1.6" :fill="`url(#${uid}-pink)`" />
      <circle cx="5.5" cy="18.5" r="1.4" :fill="`url(#${uid}-sky)`" />
    </template>

    <!-- Games -->
    <template v-else-if="name === 'games'">
      <rect x="2.5" y="6.5" width="19" height="12" rx="6" :fill="`url(#${uid}-sky)`" stroke="#e0f7ff" stroke-width="1.1" />
      <path d="M7.5 10.5V14.5M5.5 12.5H9.5" stroke="#fff" stroke-width="1.8" stroke-linecap="round" />
      <circle cx="15.5" cy="11.2" r="1.2" :fill="`url(#${uid}-gold)`" />
      <circle cx="17.5" cy="13.5" r="1.2" :fill="`url(#${uid}-pink)`" />
    </template>

    <!-- Widgets / Target -->
    <template v-else-if="name === 'widgets'">
      <circle cx="12" cy="12" r="8.5" :stroke="`url(#${uid}-sky)`" stroke-width="2.2" />
      <circle cx="12" cy="12" r="4.5" :stroke="`url(#${uid}-pink)`" stroke-width="2" />
      <circle cx="12" cy="12" r="2" :fill="`url(#${uid}-gold)`" />
    </template>

    <!-- Songs -->
    <template v-else-if="name === 'songs'">
      <circle cx="12" cy="12" r="8.5" :fill="`url(#${uid}-sky)`" fill-opacity="0.24" :stroke="`url(#${uid}-sky)`" stroke-width="1.6" />
      <path d="M10.5 15V7.5L16.5 6.2V13.5" :stroke="`url(#${uid}-gold)`" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" />
      <circle cx="9" cy="15.5" r="2" :fill="`url(#${uid}-pink)`" />
      <circle cx="15" cy="14" r="2" :fill="`url(#${uid}-gold)`" />
    </template>

    <!-- Marshmallow -->
    <template v-else-if="name === 'marshmallow'">
      <rect x="3" y="5" width="18" height="14" rx="4.5" :fill="`url(#${uid}-pink)`" stroke="#fff" stroke-width="1.1" />
      <path d="M4.5 7.5L12 13L19.5 7.5" stroke="#fff7fb" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" />
      <circle cx="18.5" cy="5.5" r="2" :fill="`url(#${uid}-gold)`" />
    </template>

    <!-- Raffle -->
    <template v-else-if="name === 'raffle'">
      <rect x="4" y="10" width="16" height="10" rx="2.2" :fill="`url(#${uid}-pink)`" />
      <rect x="3" y="7" width="18" height="3.5" rx="1.2" :fill="`url(#${uid}-gold)`" />
      <rect x="10.8" y="7" width="2.4" height="13" fill="#fff7d6" />
    </template>

    <!-- Poll -->
    <template v-else-if="name === 'poll'">
      <rect x="4" y="12" width="4" height="8" rx="1.4" :fill="`url(#${uid}-sky)`" />
      <rect x="10" y="5" width="4" height="15" rx="1.4" :fill="`url(#${uid}-pink)`" />
      <rect x="16" y="9" width="4" height="11" rx="1.4" :fill="`url(#${uid}-gold)`" />
    </template>

    <!-- Draw / Wheel -->
    <template v-else-if="name === 'draw'">
      <circle cx="12" cy="12" r="8.5" :fill="`url(#${uid}-sky)`" fill-opacity="0.22" :stroke="`url(#${uid}-gold)`" stroke-width="1.8" />
      <path d="M12 3.5V12L18 16.5" stroke="#fde68a" stroke-width="1.7" stroke-linecap="round" />
      <circle cx="12" cy="12" r="2.2" :fill="`url(#${uid}-pink)`" />
    </template>

    <!-- Queue -->
    <template v-else-if="name === 'queue'">
      <rect x="4" y="5" width="16" height="3.2" rx="1.5" :fill="`url(#${uid}-sky)`" />
      <rect x="4" y="10.4" width="16" height="3.2" rx="1.5" :fill="`url(#${uid}-pink)`" />
      <rect x="4" y="15.8" width="12" height="3.2" rx="1.5" :fill="`url(#${uid}-gold)`" />
    </template>

    <!-- Gifts -->
    <template v-else-if="name === 'gifts'">
      <path d="M12 3L14.5 9.5L21 12L14.5 14.5L12 21L9.5 14.5L3 12L9.5 9.5L12 3Z" :fill="`url(#${uid}-pink)`" />
      <circle cx="12" cy="12" r="3" :fill="`url(#${uid}-gold)`" />
    </template>

    <!-- Checkin -->
    <template v-else-if="name === 'checkin'">
      <rect x="3.5" y="5" width="17" height="15.5" rx="3" :fill="`url(#${uid}-sky)`" fill-opacity="0.22" :stroke="`url(#${uid}-sky)`" stroke-width="1.5" />
      <path d="M8 3.5V6.5M16 3.5V6.5" stroke="#fde68a" stroke-width="1.8" stroke-linecap="round" />
      <path d="M12 17.5C12 17.5 8 14.8 8 12.2C8 10.8 9 9.8 10.3 9.8C11.1 9.8 11.7 10.2 12 10.8C12.3 10.2 12.9 9.8 13.7 9.8C15 9.8 16 10.8 16 12.2C16 14.8 12 17.5 12 17.5Z" :fill="`url(#${uid}-pink)`" />
    </template>

    <!-- Impression -->
    <template v-else-if="name === 'impression'">
      <path d="M7 18H17.5C19.4 18 21 16.4 21 14.5C21 12.7 19.6 11.2 17.8 11C17.2 8.2 14.8 6 11.8 6C8.6 6 6 8.5 5.8 11.6C4.2 12.1 3 13.6 3 15.3C3 16.8 4.8 18 7 18Z" :fill="`url(#${uid}-sky)`" />
      <circle cx="10" cy="13" r="1.3" fill="#fff" />
      <circle cx="14.5" cy="12.5" r="1.5" :fill="`url(#${uid}-gold)`" />
    </template>

    <!-- Integrations -->
    <template v-else-if="name === 'integrations'">
      <path d="M9 7V3.5M15 7V3.5" :stroke="`url(#${uid}-gold)`" stroke-width="2" stroke-linecap="round" />
      <path d="M6.5 7H17.5V11C17.5 14 15 16.5 12 16.5C9 16.5 6.5 14 6.5 11V7Z" :fill="`url(#${uid}-sky)`" />
      <path d="M12 16.5V20.5" :stroke="`url(#${uid}-pink)`" stroke-width="2.2" stroke-linecap="round" />
    </template>

    <!-- History -->
    <template v-else-if="name === 'history'">
      <circle cx="12" cy="12" r="8.5" :stroke="`url(#${uid}-sky)`" stroke-width="2" />
      <path d="M12 7.5V12L15.2 14" :stroke="`url(#${uid}-gold)`" stroke-width="2" stroke-linecap="round" />
    </template>

    <!-- Settings -->
    <template v-else-if="name === 'settings'">
      <circle cx="12" cy="12" r="7.5" :stroke="`url(#${uid}-sky)`" stroke-width="2.2" stroke-dasharray="3.5 2.5" />
      <circle cx="12" cy="12" r="3.2" :fill="`url(#${uid}-gold)`" />
    </template>

    <!-- Guide -->
    <template v-else-if="name === 'guide'">
      <path d="M4 5.5C4 4.4 4.9 3.5 6 3.5H11.5V19.5H6C4.9 19.5 4 18.6 4 17.5V5.5Z" :fill="`url(#${uid}-sky)`" />
      <path d="M20 5.5C20 4.4 19.1 3.5 18 3.5H12.5V19.5H18C19.1 19.5 20 18.6 20 17.5V5.5Z" :fill="`url(#${uid}-pink)`" />
    </template>

    <!-- Mascot -->
    <template v-else-if="name === 'mascot'">
      <circle cx="12" cy="13" r="6.8" :fill="`url(#${uid}-pink)`" />
      <path d="M7.5 8L6 4L10 6.5M16.5 8L18 4L14 6.5" :stroke="`url(#${uid}-gold)`" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" />
      <circle cx="9.6" cy="12.5" r="1.1" fill="#fff" />
      <circle cx="14.4" cy="12.5" r="1.1" fill="#fff" />
      <path d="M10.5 15.2C11.4 16 12.6 16 13.5 15.2" stroke="#fff" stroke-width="1.3" stroke-linecap="round" />
    </template>

    <!-- Stamp -->
    <template v-else-if="name === 'stamp'">
      <path d="M9 5.5C9 4.1 10.3 3 12 3C13.7 3 15 4.1 15 5.5C15 6.8 13.8 7.8 13.4 9.5H10.6C10.2 7.8 9 6.8 9 5.5Z" :fill="`url(#${uid}-gold)`" />
      <rect x="4.5" y="13.5" width="15" height="4.5" rx="1.5" :fill="`url(#${uid}-pink)`" />
      <rect x="3.5" y="18.5" width="17" height="2" rx="1" :fill="`url(#${uid}-sky)`" />
    </template>

    <!-- Fire / Hype -->
    <template v-else-if="name === 'fire'">
      <path d="M12.5 2.5C15.5 6 18 8.8 18 13C18 16.6 15.3 19.5 12 19.5C8.7 19.5 6 16.6 6 13C6 10.5 7.4 8.3 9 6.8C9.2 8.6 10.2 9.6 11.2 9.8C10.6 7.5 11.2 4.8 12.5 2.5Z" :fill="`url(#${uid}-gold)`" />
      <circle cx="12" cy="14.2" r="2.3" :fill="`url(#${uid}-pink)`" />
    </template>

    <!-- Search -->
    <template v-else-if="name === 'search'">
      <circle cx="10.5" cy="10.5" r="6" :stroke="`url(#${uid}-sky)`" stroke-width="2.2" />
      <path d="M15.2 15.2L20 20" :stroke="`url(#${uid}-gold)`" stroke-width="2.4" stroke-linecap="round" />
    </template>

    <!-- Highlight -->
    <template v-else-if="name === 'highlight'">
      <path d="M6 3.5H18V20.5L12 16.5L6 20.5V3.5Z" :fill="`url(#${uid}-gold)`" />
      <circle cx="12" cy="9.5" r="2" fill="#fff" />
    </template>

    <!-- Quiet -->
    <template v-else-if="name === 'quiet'">
      <path d="M4 9.5H7.5L12 5.5V18.5L7.5 14.5H4V9.5Z" :fill="`url(#${uid}-sky)`" />
      <path d="M15.5 9.5L20 14M20 9.5L15.5 14" :stroke="`url(#${uid}-pink)`" stroke-width="2" stroke-linecap="round" />
    </template>

    <!-- Panic -->
    <template v-else-if="name === 'panic'">
      <path d="M12 3L21 19H3L12 3Z" :fill="`url(#${uid}-pink)`" />
      <path d="M12 9V13.5" stroke="#fff" stroke-width="2" stroke-linecap="round" />
      <circle cx="12" cy="16.2" r="1.1" fill="#fff" />
    </template>

    <!-- Help -->
    <template v-else-if="name === 'help'">
      <circle cx="12" cy="12" r="8.5" :fill="`url(#${uid}-sky)`" fill-opacity="0.22" :stroke="`url(#${uid}-sky)`" stroke-width="1.8" />
      <path d="M9.6 9.5C9.9 8.2 10.9 7.5 12.1 7.5C13.5 7.5 14.5 8.3 14.5 9.5C14.5 10.6 13.7 11.2 12.6 11.8C12 12.1 11.8 12.5 11.8 13.2" :stroke="`url(#${uid}-gold)`" stroke-width="1.8" stroke-linecap="round" />
      <circle cx="12" cy="16.2" r="1.1" :fill="`url(#${uid}-pink)`" />
    </template>

    <!-- Sim -->
    <template v-else-if="name === 'sim'">
      <path d="M9.5 3.5H14.5M10.5 3.5V8.5L5.5 17.5C4.9 18.6 5.7 20 7 20H17C18.3 20 19.1 18.6 18.5 17.5L13.5 8.5V3.5" :stroke="`url(#${uid}-mint)`" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" />
      <path d="M7.5 15.5H16.5" :stroke="`url(#${uid}-sky)`" stroke-width="2" stroke-linecap="round" />
    </template>

    <!-- Power -->
    <template v-else-if="name === 'power'">
      <path d="M12 3.5V11" :stroke="`url(#${uid}-pink)`" stroke-width="2.2" stroke-linecap="round" />
      <path d="M7.5 6.2C5.4 7.7 4 10.1 4 12.8C4 17.1 7.6 20.5 12 20.5C16.4 20.5 20 17.1 20 12.8C20 10.1 18.6 7.7 16.5 6.2" :stroke="`url(#${uid}-sky)`" stroke-width="2" stroke-linecap="round" />
    </template>

    <!-- Sun -->
    <template v-else-if="name === 'sun'">
      <circle cx="12" cy="12" r="4.5" :fill="`url(#${uid}-gold)`" />
      <path d="M12 3V5M12 19V21M3 12H5M19 12H21M5.6 5.6L7 7M17 17L18.4 18.4M18.4 5.6L17 7M7 17L5.6 18.4" :stroke="`url(#${uid}-gold)`" stroke-width="1.8" stroke-linecap="round" />
    </template>

    <!-- Moon -->
    <template v-else-if="name === 'moon'">
      <path d="M19 14.5C17.8 15 16.5 15.3 15.1 15.3C10.5 15.3 6.8 11.6 6.8 7C6.8 5.6 7.1 4.3 7.6 3.1C4.6 4.4 2.5 7.4 2.5 11C2.5 15.7 6.3 19.5 11 19.5C14.6 19.5 17.6 17.4 19 14.5Z" :fill="`url(#${uid}-sky)`" />
    </template>

    <!-- Copy -->
    <template v-else-if="name === 'copy'">
      <rect x="8.5" y="7.5" width="11.5" height="13" rx="2.2" :fill="`url(#${uid}-sky)`" />
      <rect x="4" y="3.5" width="11.5" height="13" rx="2.2" :fill="`url(#${uid}-pink)`" fill-opacity="0.7" />
    </template>

    <!-- External -->
    <template v-else-if="name === 'external'">
      <path d="M14 4H20V10M20 4L11 13" :stroke="`url(#${uid}-gold)`" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" />
      <path d="M10 6H6C4.9 6 4 6.9 4 8V18C4 19.1 4.9 20 6 20H16C17.1 20 18 19.1 18 18V14" :stroke="`url(#${uid}-sky)`" stroke-width="1.8" stroke-linecap="round" />
    </template>

    <!-- Panel -->
    <template v-else-if="name === 'panel'">
      <rect x="3" y="4" width="18" height="16" rx="2.5" :stroke="`url(#${uid}-sky)`" stroke-width="1.8" />
      <path d="M9.5 4V20" :stroke="`url(#${uid}-pink)`" stroke-width="1.8" />
    </template>

    <!-- Default Spark -->
    <template v-else>
      <path d="M12 2.5L14.4 9.2L21.5 11.5L14.4 13.8L12 20.5L9.6 13.8L2.5 11.5L9.6 9.2L12 2.5Z" :fill="`url(#${uid}-gold)`" />
    </template>
  </svg>
</template>

<style scoped>
.studio-icon {
  display: inline-block;
  vertical-align: middle;
  flex-shrink: 0;
  transition: transform 180ms cubic-bezier(0.22, 1, 0.36, 1), filter 180ms ease;
  filter: drop-shadow(0 2px 6px rgba(92, 200, 255, 0.25));
}
:hover > .studio-icon {
  transform: scale(1.08) translateY(-1px);
  filter: drop-shadow(0 4px 10px rgba(92, 200, 255, 0.45));
}
</style>
