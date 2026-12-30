<script setup lang="ts">
import { ref, watch } from 'vue'
import { api, copyText, showToast, state } from '../api'
import { Sparkles, Plus, Trash2, Save, Eye, Upload, Copy, Wand2 } from 'lucide-vue-next'

const origin = location.origin

const rules = ref<any[]>(JSON.parse(JSON.stringify(state.gift_rules || [])))

watch(
  () => state.gift_rules,
  (val) => {
    if (!rules.value.length && Array.isArray(val) && val.length) {
      rules.value = JSON.parse(JSON.stringify(val))
    }
  },
)

function addRule() {
  rules.value.push({
    id: `rule-${Date.now()}`,
    name: '新礼物特效规则',
    enabled: true,
    match_type: 'gift_name',
    gift_name: '小心心',
    gift_id: null,
    min_price_cny: 0,
    guard_level: null,
    effect: 'gacha_ssr',
    display_mode: 'fullscreen',
    safe_center: true,
    banner_text: '谢谢 {user} 送出的 {gift} ×{count}！',
    sticker: state.stickers?.[0] || null,
    media_file: null,
    audio_file: null,
    cooldown_ms: 2000,
    merge_window_ms: 3000,
    max_per_minute: 20,
    duration_ms: 3500,
  })
}

function removeRule(idx: number) {
  rules.value.splice(idx, 1)
}

async function loadBilibiliPresets() {
  if (!window.confirm('确认载入 B站全套高能 3D转2D 特效预设（总督/提督/舰长/SC/小电视飞船/摩天大楼/告白气球/星愿/连击）吗？')) return
  try {
    const saved = await api('/api/gifts/presets/bilibili', { method: 'POST', body: '{}' })
    rules.value = JSON.parse(JSON.stringify(saved))
    showToast('已载入 B站全套高能特效预设！')
  } catch (e: any) {
    showToast(e.message)
  }
}

async function quickFire(ruleId: string) {
  try {
    await api(`/api/gifts/preview/${ruleId}`, { method: 'POST', body: '{}' })
  } catch (e: any) {
    showToast(e.message)
  }
}

async function saveRules() {
  try {
    const saved = await api('/api/gifts/rules', { method: 'PUT', body: JSON.stringify(rules.value) })
    rules.value = JSON.parse(JSON.stringify(saved))
    showToast('礼物特效规则已保存！')
  } catch (e: any) {
    showToast(e.message)
  }
}

async function previewRule(ruleId: string) {
  try {
    await saveRules()
    await api(`/api/gifts/preview/${ruleId}`, { method: 'POST' })
    showToast('已向 OBS 特效层发送预览！')
  } catch (e: any) {
    showToast(e.message)
  }
}

async function uploadMedia(rule: any, field: 'media_file' | 'audio_file', ev: Event) {
  const input = ev.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  const fd = new FormData()
  fd.append('file', file)
  try {
    const data = await api('/api/media/upload', { method: 'POST', body: fd })
    rule[field] = data.filename
    showToast(`已上传素材：${file.name}`)
  } catch (e: any) {
    showToast(e.message)
  } finally {
    input.value = ''
  }
}
</script>

<template>
  <div class="stack">
    <section class="card">
      <div class="row" style="justify-content:space-between; flex-wrap:wrap; gap:8px;">
        <div class="card-title" style="margin:0;"><Sparkles :size="18" /> 礼物 / SC / 大航海 3D转2D 特效工坊</div>
        <div class="row" style="gap:6px; flex-wrap:wrap;">
          <button class="btn btn-sm" @click="copyText(`${origin}/overlay/alerts`, '已复制全屏特效 OBS 独立源！')"><Copy :size="14" /> 复制 /overlay/alerts</button>
          <button class="btn btn-sm" @click="loadBilibiliPresets"><Wand2 :size="14" /> 载入 B站全套预设</button>
          <button class="btn btn-sm" @click="addRule"><Plus :size="14" /> 新增规则</button>
          <button class="btn btn-primary btn-sm" @click="saveRules"><Save :size="14" /> 保存全部规则</button>
        </div>
      </div>
      <div style="margin-top:12px; border-radius:14px; overflow:hidden; border:1px solid var(--border); background:#090d1e;">
        <iframe src="/overlay/alerts?preview_bg=1" style="width:100%; aspect-ratio:16 / 9; max-height:360px; border:0; display:block;" />
      </div>
      <div class="row" style="gap:6px; flex-wrap:wrap; margin-top:10px;">
        <button v-for="r in rules.slice(0, 10)" :key="'qf-' + r.id" class="btn btn-sm" @click="quickFire(r.id)">▶ {{ r.name.split('·')[0].trim() }}</button>
      </div>
      <div class="notice" style="margin-top:12px;">
        说明：普通礼物事件仅触发本地视觉横幅/贴纸/音效，默认关闭需手动开启；<strong>绝不影响抽奖中奖概率</strong>。原生自定义互动礼物需走 B 站开放平台官方审核流程。
      </div>
    </section>

    <div v-for="(r, idx) in rules" :key="r.id" class="card">
      <div class="row" style="justify-content:space-between; margin-bottom:12px;">
        <div class="row">
          <label class="row" style="cursor:pointer; font-weight:800;">
            <input type="checkbox" v-model="r.enabled" />
            启用
          </label>
          <input v-model="r.name" class="input" style="width:240px;" />
        </div>
        <div class="row">
          <button class="btn btn-sm btn-gold" @click="previewRule(r.id)"><Eye :size="13" /> 预览动画</button>
          <button class="btn btn-sm btn-danger" @click="removeRule(idx)"><Trash2 :size="13" /></button>
        </div>
      </div>

      <div class="grid-3">
        <div class="field">
          <label>匹配方式</label>
          <select v-model="r.match_type" class="select">
            <option value="any">任意礼物</option>
            <option value="gift_name">礼物名称（推荐，兼容 JLiverTool）</option>
            <option value="gift_id">礼物 ID</option>
            <option value="min_price">最低实付金额（元）</option>
            <option value="super_chat">醒目留言 SC</option>
            <option value="guard">大航海（舰长/提督/总督）</option>
          </select>
        </div>

        <div v-if="r.match_type === 'gift_name'" class="field">
          <label>礼物名称</label>
          <input v-model="r.gift_name" class="input" placeholder="例如：小心心" />
        </div>
        <div v-else-if="r.match_type === 'gift_id'" class="field">
          <label>礼物 ID</label>
          <input v-model.number="r.gift_id" type="number" class="input" />
        </div>
        <div v-else-if="r.match_type === 'min_price'" class="field">
          <label>最低实付金额（元）</label>
          <input v-model.number="r.min_price_cny" type="number" step="0.1" min="0" class="input" />
        </div>
        <div v-else-if="r.match_type === 'guard'" class="field">
          <label>大航海等级细分</label>
          <select v-model="r.guard_level" class="select">
            <option :value="null">全部大航海（舰长/提督/总督）</option>
            <option :value="1">仅总督 (1)</option>
            <option :value="2">仅提督 (2)</option>
            <option :value="3">仅舰长 (3)</option>
          </select>
        </div>
        <div v-else class="field">
          <label>附加筛选</label>
          <div class="muted" style="padding:10px 0;">按所选事件类型全部匹配</div>
        </div>

        <div class="field">
          <label>3D转2D 动态特效预设</label>
          <select v-model="r.effect" class="select">
            <option value="royal_governor">总督君临 · 3D皇冠六翼全屏</option>
            <option value="royal_admiral">提督降临 · 3D浑天星轨仪</option>
            <option value="royal_captain">舰长登舰 · 3D飞翼船锚星盘</option>
            <option value="sc_spotlight">醒目留言 SC · 3D星钻神谕卡</option>
            <option value="gacha_ssr">星穹抽卡 · 金色传说八星环绕</option>
            <option value="space_ark">小电视飞船 · 3D星际巡航</option>
            <option value="sky_castle">摩天大楼 · 3D幻梦星城升起</option>
            <option value="love_balloons">告白气球 · 3D爱心气球花雨</option>
            <option value="magic_circle">星愿 · 三重星象魔法阵</option>
            <option value="sakura_storm">樱花暴风雪</option>
            <option value="combo_toast">侧边灵动连击 (不挡屏)</option>
            <option value="custom_webm">自定义透明 WebM 视频</option>
          </select>
        </div>

        <div class="field">
          <label>展示空间模式</label>
          <select v-model="r.display_mode" class="select">
            <option value="fullscreen">全屏 3D转2D 剧场</option>
            <option value="stage_center">中央半屏舞台</option>
            <option value="corner_combo">侧边灵动连击（不挡屏）</option>
          </select>
        </div>
      </div>

      <div class="grid-2" style="margin-top:12px;">
        <div class="field">
          <label>横幅文案（支持 {user} {gift} {count} {price} {text}）</label>
          <input v-model="r.banner_text" class="input" />
        </div>
        <div class="field">
          <label>内置表情贴纸</label>
          <select v-model="r.sticker" class="select">
            <option :value="null">不显示贴纸</option>
            <option v-for="s in state.stickers" :key="s" :value="s">{{ s }}</option>
          </select>
        </div>
      </div>

      <div class="grid-3" style="margin-top:12px;">
        <div class="field">
          <label>冷却（ms）/ 连击合并（ms）</label>
          <div class="row" style="flex-wrap:nowrap;">
            <input v-model.number="r.cooldown_ms" type="number" min="0" class="input" />
            <input v-model.number="r.merge_window_ms" type="number" min="0" class="input" />
          </div>
        </div>
        <div class="field">
          <label>自定义图片/GIF/WebM</label>
          <div class="row">
            <label class="btn btn-sm" style="cursor:pointer;">
              <Upload :size="13" /> 上传画面
              <input type="file" accept=".png,.jpg,.jpeg,.gif,.webp,.webm,.json" style="display:none;" @change="uploadMedia(r, 'media_file', $event)" />
            </label>
            <span class="muted">{{ r.media_file || '默认' }}</span>
          </div>
        </div>
        <div class="field">
          <label>自定义音效（MP3/WAV/OGG）</label>
          <div class="row">
            <label class="btn btn-sm" style="cursor:pointer;">
              <Upload :size="13" /> 上传音效
              <input type="file" accept=".mp3,.wav,.ogg" style="display:none;" @change="uploadMedia(r, 'audio_file', $event)" />
            </label>
            <span class="muted">{{ r.audio_file || '默认叮咚' }}</span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.stack { display: flex; flex-direction: column; gap: 16px; }
</style>
