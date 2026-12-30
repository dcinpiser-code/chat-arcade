<script setup lang="ts">
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { copyText } from '../api'
import ScratchView from './ScratchView.vue'
import ReviewView from './ReviewView.vue'
import RaffleView from './RaffleView.vue'
import PollView from './PollView.vue'
import DrawView from './DrawView.vue'
import QueueView from './QueueView.vue'

const route = useRoute()
const router = useRouter()
const origin = location.origin

const tab = computed({
  get: () => (route.query.tab as string) || 'scratch',
  set: (v: string) => router.replace({ query: { ...route.query, tab: v } }),
})

const previewUrl = computed(() => {
  if (tab.value === 'scratch') return `${origin}/overlay/scratch?preview_bg=1`
  if (tab.value === 'review') return `${origin}/overlay/review?preview_bg=1`
  return `${origin}/overlay?preview_bg=1`
})

const copyTargetUrl = computed(() => {
  if (tab.value === 'scratch') return `${origin}/overlay/scratch`
  if (tab.value === 'review') return `${origin}/overlay/review`
  return `${origin}/overlay`
})
</script>

<template>
  <div class="studio-hub">
    <div class="row" style="justify-content:space-between;">
      <div class="segmented">
        <button class="seg-btn" :class="{ active: tab === 'scratch' }" @click="tab = 'scratch'">弹幕刮刮乐</button>
        <button class="seg-btn" :class="{ active: tab === 'review' }" @click="tab = 'review'">滑卡评鉴</button>
        <button class="seg-btn" :class="{ active: tab === 'raffle' }" @click="tab = 'raffle'">公平抽奖</button>
        <button class="seg-btn" :class="{ active: tab === 'poll' }" @click="tab = 'poll'">实时投票</button>
        <button class="seg-btn" :class="{ active: tab === 'draw' }" @click="tab = 'draw'">物理转盘</button>
        <button class="seg-btn" :class="{ active: tab === 'queue' }" @click="tab = 'queue'">弹幕排队</button>
      </div>
      <button class="btn btn-sm btn-primary" @click="copyText(copyTargetUrl, '已复制当前 OBS 独立源地址！')">复制当前 OBS 源</button>
    </div>

    <div class="studio-split">
      <div class="studio-split-left">
        <ScratchView v-if="tab === 'scratch'" />
        <ReviewView v-else-if="tab === 'review'" />
        <RaffleView v-else-if="tab === 'raffle'" />
        <PollView v-else-if="tab === 'poll'" />
        <DrawView v-else-if="tab === 'draw'" />
        <QueueView v-else />
      </div>
      <div class="studio-split-right">
        <div class="card col" style="gap:10px;">
          <div class="card-title" style="margin:0;">实时 OBS 舞台预览</div>
          <div class="preview-stage-frame">
            <iframe :key="previewUrl" :src="previewUrl" title="OBS 预览" />
          </div>
          <div class="muted" style="font-size:12px;">独立源地址：<code>{{ copyTargetUrl }}</code></div>
        </div>
      </div>
    </div>
  </div>
</template>
