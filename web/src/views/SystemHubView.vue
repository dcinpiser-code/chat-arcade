<script setup lang="ts">
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import ImpressionView from './ImpressionView.vue'
import CheckInView from './CheckinView.vue'
import IntegrationsView from './IntegrationsView.vue'
import HistoryView from './HistoryView.vue'
import SettingsView from './SettingsView.vue'
import GuideView from './GuideView.vue'

const route = useRoute()
const router = useRouter()

const tab = computed({
  get: () => (route.query.tab as string) || 'impression',
  set: (v: string) => router.replace({ query: { ...route.query, tab: v } }),
})
</script>

<template>
  <div class="studio-hub">
    <div class="row">
      <div class="segmented">
        <button class="seg-btn" :class="{ active: tab === 'impression' }" @click="tab = 'impression'">数据与复盘</button>
        <button class="seg-btn" :class="{ active: tab === 'checkin' }" @click="tab = 'checkin'">签到与播报</button>
        <button class="seg-btn" :class="{ active: tab === 'integrations' }" @click="tab = 'integrations'">OBS / VTS 联动</button>
        <button class="seg-btn" :class="{ active: tab === 'history' }" @click="tab = 'history'">历史记录</button>
        <button class="seg-btn" :class="{ active: tab === 'settings' }" @click="tab = 'settings'">外观与设置</button>
        <button class="seg-btn" :class="{ active: tab === 'guide' }" @click="tab = 'guide'">使用教程</button>
      </div>
    </div>
    <div style="flex:1; min-height:0; overflow-y:auto;">
      <CheckInView v-if="tab === 'checkin'" />
      <IntegrationsView v-else-if="tab === 'integrations'" />
      <HistoryView v-else-if="tab === 'history'" />
      <SettingsView v-else-if="tab === 'settings'" />
      <GuideView v-else-if="tab === 'guide'" />
      <ImpressionView v-else />
    </div>
  </div>
</template>
