<script setup lang="ts">
import { computed } from 'vue'
import StudioIcon from './StudioIcon.vue'

const props = defineProps<{
  review: {
    title: string
    left_label: string
    right_label: string
    current: { id: string; title: string; author: string; text: string; image_url?: string } | null
    queue: any[]
    votes_left: number
    votes_right: number
    approved: any[]
    passed_count: number
    last_swipe: { direction: string; title: string; at: number } | null
  }
}>()

const totalVotes = computed(() => Math.max(1, (props.review?.votes_left || 0) + (props.review?.votes_right || 0)))
const rightPct = computed(() => Math.round(((props.review?.votes_right || 0) / totalVotes.value) * 100))
const leftPct = computed(() => 100 - rightPct.value)
</script>

<template>
  <div class="anime-card border-beam review-stage">
    <div class="ov-head" style="justify-content:space-between;">
      <span class="anime-pill"><StudioIcon name="stamp" :size="16" /> {{ review?.title || '粉丝投稿 · 左右滑卡评鉴' }}</span>
      <span class="ov-timer tabular">已入库 {{ review?.approved?.length || 0 }} · 待审 {{ review?.queue?.length || 0 }}</span>
    </div>

    <div v-if="review?.current" class="review-card-deck">
      <div class="review-card-back" />
      <div class="review-card-front holo-foil">
        <video
          v-if="review.current.image_url && /\.(mp4|webm)(\?|$)/i.test(review.current.image_url)"
          :src="review.current.image_url"
          class="review-img"
          autoplay
          loop
          muted
          playsinline
        />
        <img v-else-if="review.current.image_url" :src="review.current.image_url" class="review-img" alt="" />
        <div class="review-body">
          <div class="review-author">投稿人：{{ review.current.author }}</div>
          <div class="review-title">{{ review.current.title }}</div>
          <div v-if="review.current.text" class="review-text">{{ review.current.text }}</div>
        </div>
      </div>
    </div>
    <div v-else class="muted" style="padding:36px 0; font-size:15px;">
      当前暂无待评鉴投稿，在控制台添加即可开始滑卡 ✨
    </div>

    <div class="vote-tug">
      <div class="vote-labels">
        <span style="color:#7dd3fc;">← 发「左 / 1」{{ review?.left_label || '下次一定' }} ({{ review?.votes_left || 0 }})</span>
        <span style="color:#f9a8d4;">({{ review?.votes_right || 0 }}) {{ review?.right_label || '神作入库' }} 发「右 / 2」→</span>
      </div>
      <div class="vote-bar">
        <div class="vote-fill-left" :style="{ width: leftPct + '%' }" />
        <div class="vote-fill-right" :style="{ width: rightPct + '%' }" />
      </div>
    </div>
  </div>
</template>

<style scoped>
.review-stage { width: min(92vw, 760px); }
.review-card-deck { position: relative; margin: 10px auto 14px; max-width: 560px; }
.review-card-back {
  position: absolute; inset: 8px -10px -8px 10px; border-radius: 18px;
  background: rgba(92, 200, 255, 0.12); border: 1px solid rgba(155, 228, 255, 0.25);
  transform: rotate(2.5deg);
}
.review-card-front {
  position: relative; border-radius: 18px; overflow: hidden;
  background: linear-gradient(155deg, rgba(20, 28, 58, 0.96), rgba(38, 24, 68, 0.92));
  border: 1.5px solid rgba(253, 230, 138, 0.55); text-align: left;
  box-shadow: 0 16px 40px rgba(0, 0, 0, 0.5);
}
.review-img { width: 100%; max-height: 240px; object-fit: cover; display: block; }
.review-body { padding: 16px 20px; }
.review-author { font-size: 12px; color: #9be4ff; font-weight: 800; margin-bottom: 4px; }
.review-title { font-size: 21px; font-weight: 900; color: #fff; margin-bottom: 6px; }
.review-text { font-size: 14.5px; color: #e2e8f0; line-height: 1.55; white-space: pre-wrap; }
.vote-tug { margin-top: 8px; }
.vote-labels { display: flex; justify-content: space-between; font-size: 13px; font-weight: 800; margin-bottom: 6px; }
.vote-bar { display: flex; height: 12px; border-radius: 999px; overflow: hidden; background: rgba(255,255,255,0.1); }
.vote-fill-left { background: linear-gradient(90deg, #38bdf8, #818cf8); transition: width 220ms ease; }
.vote-fill-right { background: linear-gradient(90deg, #f472b6, #fde68a); transition: width 220ms ease; }
</style>
