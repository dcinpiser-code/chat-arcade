<script setup lang="ts">
import { ref } from 'vue'
import { api, copyText, showToast, state } from '../api'
import StudioIcon from '../components/StudioIcon.vue'

const cardTitle = ref('')
const cardAuthor = ref('热心粉丝')
const cardText = ref('')
const cardImage = ref('')
const origin = location.origin

async function uploadImg(ev: Event) {
  const input = ev.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  const fd = new FormData()
  fd.append('file', file)
  try {
    const res = await api<{ url: string }>('/api/media/upload', { method: 'POST', body: fd })
    cardImage.value = res.url
    showToast('已上传投稿图片')
  } catch (e: any) { showToast(e.message) }
  input.value = ''
}

async function loadThemeCards() {
  const cards = state.theme_pack?.cards || []
  if (!cards.length) return
  const venue = state.theme_pack?.labels?.venue_name || '主题典藏馆'
  try {
    for (const c of cards) {
      await api('/api/review/add', {
        method: 'POST',
        body: JSON.stringify({
          title: `${c.title} (${c.rarity || 'SR'})`,
          author: `${venue} · ${c.series || '官方典藏'}`,
          text: c.quote || c.title,
          image_url: c.video_url || c.url,
          push_obs: true,
        }),
      })
    }
    showToast(`已载入 ${cards.length} 张主题典藏卡并同步 OBS！`)
  } catch (e: any) { showToast(e.message) }
}

async function addCard() {
  if (!cardTitle.value.trim() && !cardText.value.trim()) return
  try {
    await api('/api/review/add', {
      method: 'POST',
      body: JSON.stringify({
        title: cardTitle.value || '粉丝投稿',
        author: cardAuthor.value,
        text: cardText.value,
        image_url: cardImage.value,
        push_obs: true,
      }),
    })
    cardTitle.value = ''
    cardText.value = ''
    cardImage.value = ''
    showToast('已加入评鉴队列并同步 OBS')
  } catch (e: any) { showToast(e.message) }
}

async function swipe(direction: 'left' | 'right') {
  try {
    await api('/api/review/swipe', { method: 'POST', body: JSON.stringify({ direction }) })
  } catch (e: any) { showToast(e.message) }
}

async function clearAll() {
  try { await api('/api/review/clear', { method: 'POST', body: '{}' }) } catch (e: any) { showToast(e.message) }
}
</script>

<template>
  <div class="stack">
    <section class="card spotlight-card">
      <div class="row" style="justify-content:space-between; margin-bottom:12px;">
        <div class="card-title" style="margin:0;"><StudioIcon name="stamp" :size="18" /> 投稿 / 二创左右滑卡评鉴</div>
        <button class="btn btn-sm" @click="copyText(`${origin}/overlay/review`, '已复制滑卡评鉴 OBS 独立源！')">
          <StudioIcon name="copy" :size="13" /> 复制 OBS 独立源
        </button>
      </div>

      <div v-if="state.review?.current" class="current-box">
        <div class="row" style="justify-content:space-between; margin-bottom:8px;">
          <strong>{{ state.review.current.title }} · {{ state.review.current.author }}</strong>
          <span class="badge badge-info">左 {{ state.review.votes_left }} 票 / 右 {{ state.review.votes_right }} 票</span>
        </div>
        <div class="muted" style="margin-bottom:10px;">{{ state.review.current.text }}</div>
        <div class="row" style="gap:10px;">
          <button class="btn" @click="swipe('left')">← {{ state.review.left_label || '下次一定' }}</button>
          <button class="btn btn-pink" @click="swipe('right')">{{ state.review.right_label || '神作入库' }} →</button>
        </div>
      </div>

      <div class="grid-2" style="gap:10px; margin-top:12px;">
        <input v-model="cardTitle" class="input" placeholder="投稿标题（如：粉丝手绘Q版贺图）" />
        <input v-model="cardAuthor" class="input" placeholder="投稿人昵称" />
      </div>
      <textarea v-model="cardText" rows="3" class="textarea" style="margin-top:8px;" placeholder="投稿描述或梗图文案…" />
      <div class="row" style="justify-content:space-between; margin-top:8px;">
        <div class="row" style="gap:8px;">
          <label class="btn btn-sm" style="cursor:pointer;">上传图片（可选）<input type="file" accept=".png,.jpg,.jpeg,.gif,.webp" style="display:none;" @change="uploadImg" /></label>
          <button v-if="(state.theme_pack?.cards || []).length > 0" class="btn btn-sm" @click="loadThemeCards">✨ 载入主题收藏集样卡 ({{ state.theme_pack.cards.length }})</button>
        </div>
        <div class="row" style="gap:8px;">
          <button class="btn btn-sm btn-danger" @click="clearAll">清空</button>
          <button class="btn btn-sm btn-primary" @click="addCard">加入评鉴并上屏</button>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.stack { display: flex; flex-direction: column; gap: 14px; }
.current-box { padding: 14px; border-radius: 14px; background: rgba(92,200,255,0.08); border: 1px solid var(--border-strong); }
</style>
