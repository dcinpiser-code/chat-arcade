<script setup lang="ts">
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import GamesView from './GamesView.vue'
import CelebrationView from './CelebrationView.vue'

const route = useRoute()
const router = useRouter()

const tab = computed({
  get: () => (route.query.tab as string) || 'games',
  set: (v: string) => router.replace({ query: { ...route.query, tab: v } }),
})
</script>

<template>
  <div class="studio-hub">
    <div class="row">
      <div class="segmented">
        <button class="seg-btn" :class="{ active: tab === 'games' }" @click="tab = 'games'">弹幕游乐场（13 款小游戏）</button>
        <button class="seg-btn" :class="{ active: tab === 'celebration' }" @click="tab = 'celebration'">冬日与庆典剧场</button>
      </div>
    </div>
    <div style="flex:1; min-height:0; overflow-y:auto;">
      <CelebrationView v-if="tab === 'celebration'" />
      <GamesView v-else />
    </div>
  </div>
</template>
