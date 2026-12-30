<script setup lang="ts">
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { copyText } from '../api'
import SongsView from './SongsView.vue'
import MarshmallowView from './MarshmallowView.vue'

const route = useRoute()
const router = useRouter()
const origin = location.origin

const tab = computed({
  get: () => (route.query.tab as string) || 'songs',
  set: (v: string) => router.replace({ query: { ...route.query, tab: v } }),
})

const previewUrl = computed(() =>
  tab.value === 'marshmallow' ? `${origin}/overlay/marshmallow?preview_bg=1` : `${origin}/overlay/stage?preview_bg=1`,
)
const copyTargetUrl = computed(() =>
  tab.value === 'marshmallow' ? `${origin}/overlay/marshmallow` : `${origin}/overlay/stage`,
)
</script>

<template>
  <div class="studio-hub">
    <div class="row" style="justify-content:space-between;">
      <div class="segmented">
        <button class="seg-btn" :class="{ active: tab === 'songs' }" @click="tab = 'songs'">歌回点歌姬</button>
        <button class="seg-btn" :class="{ active: tab === 'marshmallow' }" @click="tab = 'marshmallow'">观众棉花糖箱</button>
      </div>
      <button class="btn btn-sm btn-primary" @click="copyText(copyTargetUrl, '已复制当前 OBS 独立源地址！')">复制当前 OBS 源</button>
    </div>

    <div class="studio-split">
      <div class="studio-split-left">
        <MarshmallowView v-if="tab === 'marshmallow'" />
        <SongsView v-else />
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
