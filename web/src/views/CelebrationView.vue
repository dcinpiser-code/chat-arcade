<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue'
import { Sparkles, Copy, ExternalLink, Download, Gift, Flame, RotateCcw, Award } from 'lucide-vue-next'
import { api, copyText, showToast, state } from '../api'

const origin = location.origin
const celeb = computed(() => state.celebration || {})
const stageMode = computed(() => celeb.value.stage_mode || 'tree')

const manualWish = ref('')
const poolText = ref('')
const cakeWish = ref('愿我们岁岁年年，常伴彼此 ✨')
const certForm = reactive({
  recipient: '特别嘉宾',
  award_title: '年度最暖陪伴之星',
  message: '感谢你一路以来的温柔相伴与点滴支持，愿星河长明、万事顺遂 ✨',
  issuer: '直播间全体',
})

let hydrated = false
watch(
  () => state.celebration,
  (c) => {
    if (hydrated || !c) return
    if (c.giftbox?.pool?.length && !poolText.value) {
      poolText.value = c.giftbox.pool.join('\n')
    }
    if (c.cake?.host_wish) {
      cakeWish.value = c.cake.host_wish
    }
    if (c.certificate) {
      certForm.recipient = c.certificate.recipient || '特别嘉宾'
      certForm.award_title = c.certificate.award_title || '年度最暖陪伴之星'
      certForm.message = c.certificate.message || ''
      certForm.issuer = c.certificate.issuer || '直播间全体'
    }
    hydrated = true
  },
  { immediate: true },
)

async function setAtmosphere(effect: string, intensity?: string) {
  try {
    await api('/api/celebration/atmosphere', { method: 'POST', body: JSON.stringify({ effect, intensity }) })
  } catch (e: any) { showToast(e.message) }
}

async function setMode(mode: string) {
  try {
    await api('/api/celebration/mode', { method: 'POST', body: JSON.stringify({ mode }) })
    await api('/api/settings', { method: 'PUT', body: JSON.stringify({ active_view: 'celebration' }) })
    showToast('已切换 OBS 庆典舞台')
  } catch (e: any) { showToast(e.message) }
}

async function treeAction(action: string, payload: any = {}) {
  try {
    await api(`/api/celebration/tree/${action}`, { method: 'POST', body: JSON.stringify(payload) })
  } catch (e: any) { showToast(e.message) }
}

async function giftboxAction(action: string, payload: any = {}) {
  try {
    await api(`/api/celebration/giftbox/${action}`, { method: 'POST', body: JSON.stringify(payload) })
  } catch (e: any) { showToast(e.message) }
}

async function snowmanAction(action: string, payload: any = {}) {
  try {
    await api(`/api/celebration/snowman/${action}`, { method: 'POST', body: JSON.stringify(payload) })
  } catch (e: any) { showToast(e.message) }
}

async function cakeAction(action: string, payload: any = {}) {
  try {
    await api(`/api/celebration/cake/${action}`, { method: 'POST', body: JSON.stringify(payload) })
    if (action === 'blow') showToast('🌬️ 已吹灭蜡烛并绽放烟花！')
  } catch (e: any) { showToast(e.message) }
}

async function saveCert() {
  try {
    await api('/api/celebration/certificate', { method: 'POST', body: JSON.stringify(certForm) })
    showToast('荣誉奖状已更新到 OBS！')
  } catch (e: any) { showToast(e.message) }
}
function openUrl(path: string) {
  window.open(`${origin}${path}`, '_blank')
}

const floralScale = ref('single')
async function setFloralTemplate(template_id: string) {
  try {
    await api('/api/floral/template', { method: 'POST', body: JSON.stringify({ template_id, scale: floralScale.value }) })
    showToast('已切换永生花底稿')
  } catch (e: any) { showToast(e.message) }
}
async function setFloralStyle(frame_style: string) {
  try {
    await api('/api/floral/style', { method: 'POST', body: JSON.stringify({ frame_style }) })
  } catch (e: any) { showToast(e.message) }
}
async function uploadFloralImage(e: Event) {
  const input = e.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  const fd = new FormData()
  fd.append('file', file)
  fd.append('scale', floralScale.value)
  try {
    await api('/api/floral/upload-image', { method: 'POST', body: fd })
    showToast('已将本地图片转换为永生花底稿！')
  } catch (err: any) { showToast(err.message) }
  input.value = ''
}
async function plantFloralTest() {
  try { await api('/api/floral/plant', { method: 'POST', body: JSON.stringify({ user: '主播', count: 5, note: '冬日快乐' }) }) } catch (e: any) { showToast(e.message) }
}
async function sealFloral() {
  try {
    await api('/api/floral/seal', { method: 'POST', body: JSON.stringify({ sealed: !state.floral?.sealed }) })
    showToast(state.floral?.sealed ? '已取消封框' : '✨ 已封框点亮暖金灯串！')
  } catch (e: any) { showToast(e.message) }
}
async function exportFloralPng() {
  try {
    const st = await api<any>('/api/floral/state')
    const cv = document.createElement('canvas')
    cv.width = 900; cv.height = 1020
    const ctx = cv.getContext('2d')!
    ctx.fillStyle = st.frame_style === 'wood' ? '#efe6d5' : '#0b1020'
    ctx.fillRect(0, 0, 900, 1020)
    const gs = st.grid_size || 16, pad = 60, cw = (900 - pad * 2) / gs, r = cw * 0.44
    ctx.strokeStyle = st.frame_style === 'gold' ? '#f3d08b' : '#7c4a26'
    ctx.lineWidth = 18
    ctx.strokeRect(24, 24, 852, 872)
    for (const c of (st.cells || [])) {
      if (!c.planted) continue
      const cx = pad + (c.x + 0.5) * cw, cy = pad + (c.y + 0.5) * cw
      ctx.save()
      ctx.translate(cx, cy)
      for (let l = 0; l < 2; l++) {
        ctx.save()
        ctx.rotate((c.variety || 0) * 0.8 + l * 2.4)
        ctx.beginPath()
        ctx.ellipse(r * 0.65, 0, r * 0.42, r * 0.2, 0, 0, Math.PI * 2)
        ctx.fillStyle = 'rgba(22, 101, 52, 0.72)'
        ctx.fill()
        ctx.restore()
      }
      for (let p = 0; p < 5; p++) {
        ctx.save()
        ctx.rotate((Math.PI * 2 * p) / 5 + (c.variety || 0) * 0.2)
        const grad = ctx.createRadialGradient(r * 0.35, 0, r * 0.08, r * 0.48, 0, r * 0.62)
        grad.addColorStop(0, '#ffffff')
        grad.addColorStop(0.35, c.hex)
        grad.addColorStop(1, c.hex)
        ctx.beginPath()
        ctx.ellipse(r * 0.46, 0, r * 0.54, r * 0.34, 0, 0, Math.PI * 2)
        ctx.fillStyle = grad
        ctx.fill()
        ctx.restore()
      }
      ctx.beginPath()
      ctx.arc(0, 0, r * 0.25, 0, Math.PI * 2)
      ctx.fillStyle = '#fde68a'
      ctx.fill()
      ctx.restore()
    }
    ctx.fillStyle = st.frame_style === 'wood' ? '#4a2e16' : '#fde68a'
    ctx.font = 'bold 28px sans-serif'; ctx.textAlign = 'center'
    ctx.fillText(`🌸 ${st.title} (${st.planted_count}/${st.total_cells})`, 450, 945)
    ctx.font = '18px sans-serif'
    ctx.fillText(`由 ${st.contributors?.length || 0} 位直播间观众共同插花完成`, 450, 982)
    const a = document.createElement('a')
    a.href = cv.toDataURL('image/png'); a.download = 'chat-arcade-floral-frame.png'; a.click()
    showToast('已导出高清永生花相框 PNG！')
  } catch (e: any) { showToast(e.message) }
}
</script>

<template>
  <div class="col">
    <div class="card">
      <div class="card-title"><Sparkles :size="18" /> 3D转2D 庆典舞台实时预览</div>
      <div style="border-radius:14px; overflow:hidden; border:1px solid var(--border); background:#090d1e;">
        <iframe src="/overlay/celebration?preview_bg=1" style="width:100%; aspect-ratio:16 / 9; max-height:340px; border:0; display:block;" />
      </div>
    </div>
    <div class="card">
      <div class="row" style="justify-content:space-between; flex-wrap:wrap; gap:10px;">
        <div>
          <h2 class="section-title"><Sparkles :size="18" /> 冬日 · 圣诞 · 生日庆典剧场</h2>
          <div class="guide-bar" style="margin-top:8px;">
            💡 观众发 <code>挂愿望 内容</code> 挂圣诞树、发 <code>滚雪球/戴围巾</code> 堆雪人、发 <code>生日快乐</code> 点亮蛋糕蜡烛！
          </div>
        </div>
        <div class="row" style="gap:6px; flex-wrap:wrap;">
          <button class="btn btn-sm" @click="copyText(`${origin}/overlay/atmosphere`, '已复制顶层氛围特效源')"><Copy :size="13" /> 氛围特效源</button>
          <button class="btn btn-sm" @click="copyText(`${origin}/overlay/celebration`, '已复制庆典舞台源')"><Copy :size="13" /> 庆典舞台源</button>
          <button class="btn btn-sm" @click="openUrl('/overlay/celebration')"><ExternalLink :size="13" /></button>
          <a class="btn btn-sm btn-primary" href="/api/celebration/keepsake/html" download="chat-arcade-keepsake-book.html"><Download :size="13" /> 导出祝福纪念册 (.html)</a>
        </div>
      </div>
    </div>

    <!-- Section 1: Atmosphere -->
    <section class="card col">
      <div class="row" style="justify-content:space-between;">
        <h3 class="section-title">❄️ OBS 顶层透明氛围特效（/overlay/atmosphere）</h3>
        <div class="row" style="gap:6px;">
          <button v-for="i in [{id:'low',n:'柔和'},{id:'medium',n:'舒适'},{id:'high',n:'狂欢'}]" :key="i.id" class="btn btn-sm" :class="celeb.atmosphere?.intensity === i.id ? 'btn-primary' : ''" @click="setAtmosphere(celeb.atmosphere?.effect || 'off', i.id)">{{ i.n }}</button>
        </div>
      </div>
      <div class="row" style="gap:8px; flex-wrap:wrap;">
        <button v-for="ef in [
          {id:'off',n:'关闭特效'},
          {id:'snow',n:'❄️ 静谧飘雪'},
          {id:'christmas_gold',n:'✨ 圣诞暖金光点'},
          {id:'meteor',n:'🌠 冬夜流星雨'},
          {id:'birthday_confetti',n:'🎉 生日梦幻彩带'},
          {id:'fireworks',n:'🎆 庆典烟花'},
        ]" :key="ef.id" class="btn" :class="celeb.atmosphere?.effect === ef.id ? 'btn-primary' : ''" @click="setAtmosphere(ef.id)">{{ ef.n }}</button>
      </div>
    </section>

    <!-- Section 2: 6-in-1 Celebration Stage -->
    <section class="card col">
      <div class="row" style="gap:8px; flex-wrap:wrap;">
        <button v-for="m in [
          {id:'tree',n:'🎄 圣诞心愿树'},
          {id:'giftbox',n:'🎁 盲盒拆礼'},
          {id:'snowman',n:'⛄ 合力堆雪人'},
          {id:'cake',n:'🎂 生日蛋糕'},
          {id:'wishes',n:'💌 祝福星河墙'},
          {id:'certificate',n:'🏆 荣誉奖状合影'},
          {id:'floral',n:'🌸 永生花相框'},
        ]" :key="m.id" class="btn" :class="stageMode === m.id ? 'btn-primary' : ''" @click="setMode(m.id)">{{ m.n }}</button>
      </div>

      <!-- Tree -->
      <div v-if="stageMode === 'tree'" class="col" style="margin-top:6px;">
        <div class="row" style="justify-content:space-between;">
          <span>已挂心愿球：<strong>{{ celeb.tree?.ornaments?.length || 0 }} / {{ celeb.tree?.target || 12 }}</strong></span>
          <button class="btn btn-sm btn-danger" @click="treeAction('reset')"><RotateCcw :size="13" /> 清空重置</button>
        </div>
        <div class="row" style="gap:8px;">
          <input v-model="manualWish" class="input" placeholder="手动挂一个心愿球…" @keyup.enter="treeAction('add', { user: '主播', text: manualWish }); manualWish = ''" />
          <button class="btn btn-primary btn-sm" @click="treeAction('add', { user: '主播', text: manualWish }); manualWish = ''">挂上心愿树</button>
        </div>
        <div v-if="celeb.tree?.ornaments?.length" class="row" style="gap:6px; flex-wrap:wrap;">
          <button v-for="o in celeb.tree.ornaments" :key="o.id" class="btn btn-sm" :class="celeb.tree.spotlight_id === o.id ? 'btn-gold' : ''" @click="treeAction('spotlight', { id: o.id })">
            🔮 {{ o.user }}：{{ o.text }}
          </button>
        </div>
      </div>

      <!-- Giftbox -->
      <div v-else-if="stageMode === 'giftbox'" class="col" style="margin-top:6px;">
        <div class="row" style="gap:10px;">
          <button class="btn btn-gold" @click="giftboxAction('open')"><Gift :size="15" /> 拆开一个神秘盲盒！</button>
          <button class="btn btn-sm" @click="giftboxAction('reset')">重置记录</button>
          <span v-if="celeb.giftbox?.last_reveal" class="badge badge-ok">最新揭晓：{{ celeb.giftbox.last_reveal.text }}</span>
        </div>
        <textarea v-model="poolText" class="textarea" rows="4" placeholder="每行一个盲盒奖励或整活任务…" />
        <div><button class="btn btn-sm btn-primary" @click="giftboxAction('pool', { pool: poolText.split('\n') })">保存盲盒奖池</button></div>
      </div>

      <!-- Snowman -->
      <div v-else-if="stageMode === 'snowman'" class="col" style="margin-top:6px;">
        <div class="row" style="justify-content:space-between;">
          <span>堆雪人进度：<strong>{{ celeb.snowman?.progress || 0 }} / {{ celeb.snowman?.target || 20 }}</strong>（阶段 {{ (celeb.snowman?.stage || 0) + 1 }} / 5）</span>
          <div class="row" style="gap:6px;">
            <button class="btn btn-sm btn-primary" @click="snowmanAction('add', { user: '主播', part: '滚了一个大雪球' })">+1 测试</button>
            <button class="btn btn-sm btn-danger" @click="snowmanAction('reset')">重置</button>
          </div>
        </div>
      </div>

      <!-- Cake -->
      <div v-else-if="stageMode === 'cake'" class="col" style="margin-top:6px;">
        <div class="row" style="gap:8px; flex-wrap:wrap;">
          <button class="btn btn-gold" @click="cakeAction('blow', { host_wish: cakeWish })"><Flame :size="15" /> 🌬️ 吹灭蜡烛 & 放烟花！</button>
          <button class="btn btn-sm" @click="cakeAction('relight')">重新点亮蜡烛</button>
          <button class="btn btn-sm" @click="cakeAction('add', { user: '主播', text: '祝大家天天开心' })">+1 测试蜡烛</button>
          <span class="badge">{{ celeb.cake?.candles?.length || 0 }} 根已点亮</span>
        </div>
        <label class="field"><span>主播生日许愿卡文案</span><input v-model="cakeWish" class="input" /></label>
      </div>

      <!-- Wishes -->
      <div v-else-if="stageMode === 'wishes'" class="col" style="margin-top:6px;">
        <div class="row" style="justify-content:space-between;">
          <span>已收录 <strong>{{ celeb.wishes?.length || 0 }}</strong> 条观众祝福（OBS 上正以星河卡片轮播）</span>
          <a class="btn btn-sm btn-primary" href="/api/celebration/keepsake/html" download="chat-arcade-keepsake-book.html"><Download :size="13" /> 导出离线纪念册 (.html)</a>
        </div>
      </div>

      <!-- Floral Frame -->
      <div v-else-if="stageMode === 'floral'" class="col" style="margin-top:6px;">
        <div class="row" style="justify-content:space-between; flex-wrap:wrap; gap:8px;">
          <span>当前进度：<strong>{{ state.floral?.planted_count || 0 }} / {{ state.floral?.total_cells || 0 }}</strong>（{{ state.floral?.contributor_count || 0 }} 位观众参与）</span>
          <div class="row" style="gap:6px; flex-wrap:wrap;">
            <button class="btn btn-sm" @click="copyText(`${origin}/overlay/floral`, '已复制永生花相框 OBS 地址')"><Copy :size="13" /> 复制源</button>
            <button class="btn btn-sm btn-primary" @click="plantFloralTest">🌸 测试插 5 朵</button>
            <button class="btn btn-sm btn-gold" @click="sealFloral">{{ state.floral?.sealed ? '取消封框' : '✨ 一键封框' }}</button>
            <button class="btn btn-sm" @click="exportFloralPng"><Download :size="13" /> 导出高清 PNG</button>
          </div>
        </div>
        <div class="row" style="gap:6px; flex-wrap:wrap;">
          <select v-model="floralScale" class="select" style="max-width:170px;">
            <option value="single">速成单场版 (16×16)</option>
            <option value="epic">精细跨场版 (26×26)</option>
          </select>
          <button v-for="t in [{id:'wreath',n:'🎄 圣诞花环'},{id:'snowflake',n:'❄️ 冬日雪花'},{id:'cake',n:'🎂 生日蛋糕'},{id:'cat',n:'🐱 星海萌猫'}]" :key="t.id" class="btn btn-sm" :class="state.floral?.template_id === t.id ? 'btn-primary' : ''" @click="setFloralTemplate(t.id)">{{ t.n }}</button>
          <label class="btn btn-sm" style="cursor:pointer;">📷 上传本地图片转底稿<input type="file" accept="image/*" style="display:none;" @change="uploadFloralImage" /></label>
        </div>
        <div class="row" style="gap:6px;">
          <span class="muted" style="font-size:12px;">画框材质：</span>
          <button v-for="fs in [{id:'wood',n:'🪵 原木手作'},{id:'gold',n:'✨ 鎏金星夜'},{id:'crystal',n:'❄️ 冰蓝水晶'}]" :key="fs.id" class="btn btn-sm" :class="state.floral?.frame_style === fs.id ? 'btn-primary' : ''" @click="setFloralStyle(fs.id)">{{ fs.n }}</button>
        </div>
      </div>

      <!-- Certificate -->
      <div v-else-if="stageMode === 'certificate'" class="col" style="margin-top:6px;">
        <div class="grid-2" style="gap:8px;">
          <label class="field"><span>获奖观众昵称</span><input v-model="certForm.recipient" class="input" /></label>
          <label class="field"><span>荣誉称号</span><input v-model="certForm.award_title" class="input" /></label>
        </div>
        <label class="field"><span>颁奖寄语</span><input v-model="certForm.message" class="input" /></label>
        <div class="row" style="gap:8px;">
          <input v-model="certForm.issuer" class="input" style="max-width:200px;" placeholder="落款" />
          <button class="btn btn-primary" @click="saveCert"><Award :size="14" /> 更新奖状上屏合影</button>
        </div>
      </div>
    </section>
  </div>
</template>
