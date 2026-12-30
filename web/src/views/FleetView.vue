<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue'
import { api, copyText, showToast, state } from '../api'
import FleetAvatarPreview from '../components/FleetAvatarPreview.vue'
import StudioIcon from '../components/StudioIcon.vue'

const origin = location.origin
const fleet = computed(() => state.fleet || { config: {}, members: [], catalog: {} })
const members = computed<any[]>(() => fleet.value.members || [])
const catalog = computed<any>(() => fleet.value.catalog || {})
const cfg = computed<any>(() => fleet.value.config || {})

const selectedUid = ref<string>('')
const previewAction = ref<string>('idle')
const customTitle = ref<string>('')
const editAvatar = reactive<Record<string, string>>({
  archetype: 'commander',
  palette: 'original',
  halo: 'gold_crown',
  companion: 'star_spirit',
})

const selectedMember = computed(() => {
  return members.value.find((m) => m.uid_key === selectedUid.value) || members.value[0] || null
})

watch(
  selectedMember,
  (m) => {
    if (!m) return
    if (!selectedUid.value) selectedUid.value = m.uid_key
    customTitle.value = m.custom_title || ''
    Object.assign(editAvatar, {
      archetype: m.avatar?.archetype || 'commander',
      palette: m.avatar?.palette || 'original',
      halo: m.avatar?.halo || 'none',
      companion: m.avatar?.companion || 'none',
    })
  },
  { immediate: true },
)

async function saveConfig(patch: Record<string, any>) {
  try {
    await api('/api/fleet/config', { method: 'POST', body: JSON.stringify(patch) })
    showToast('已更新大航海观众席配置')
  } catch (e: any) { showToast(e.message) }
}

async function saveProfile() {
  if (!selectedMember.value) return
  try {
    await api('/api/fleet/profile', {
      method: 'POST',
      body: JSON.stringify({
        uid_key: selectedMember.value.uid_key,
        custom_title: customTitle.value,
        avatar: { ...editAvatar },
      }),
    })
    showToast(`已保存「${selectedMember.value.display_name}」的形象`)
  } catch (e: any) { showToast(e.message) }
}

async function spawnDemo() {
  try {
    await api('/api/fleet/demo', { method: 'POST', body: '{}' })
    showToast('已生成 4 位演示大航海席位（总督/提督/舰长）')
  } catch (e: any) { showToast(e.message) }
}

async function clearStage() {
  try {
    await api('/api/fleet/clear', { method: 'POST', body: '{}' })
    showToast('已清空当前在舰席位')
  } catch (e: any) { showToast(e.message) }
}

async function triggerAction(actId: string) {
  previewAction.value = actId
  if (!selectedMember.value) return
  try {
    await api('/api/fleet/action', {
      method: 'POST',
      body: JSON.stringify({ uid_key: selectedMember.value.uid_key, action: actId }),
    })
  } catch {}
}

function tierLabel(gl: number | null | undefined) {
  if (gl === 1) return { text: '总督', cls: 'badge-warn' }
  if (gl === 2) return { text: '提督', cls: 'badge-info' }
  if (gl === 3) return { text: '舰长', cls: 'badge-ok' }
  return { text: '粉丝', cls: '' }
}

const cmdGuide = '换装 船长 樱花粉 小皇冠 漂浮奶茶  |  换装 随机  |  动作 放烟花  |  贴贴 昵称'
</script>

<template>
  <div class="fleet-grid">
    <!-- Left: Roster & Stage Settings -->
    <section class="card col" style="min-height:0; overflow-y:auto; gap:12px;">
      <div class="row" style="justify-content:space-between;">
        <div class="card-title" style="margin:0;"><StudioIcon name="checkin" :size="16" /> 在舰席位 ({{ members.length }})</div>
        <button class="btn btn-sm btn-primary" @click="spawnDemo">生成演示席位</button>
      </div>

      <div class="col" style="gap:8px;">
        <div class="field">
          <label>入席门槛</label>
          <select :value="cfg.access_mode || 'guards_only'" class="select" @change="saveConfig({ access_mode: ($event.target as HTMLSelectElement).value })">
            <option value="guards_only">仅大航海（总督/提督/舰长）</option>
            <option value="guards_and_medal">大航海 + 高级粉丝牌</option>
            <option value="all">全员弹幕</option>
          </select>
        </div>
        <div class="field">
          <label>舞台队形</label>
          <select :value="cfg.layout_mode || 'roam'" class="select" @change="saveConfig({ layout_mode: ($event.target as HTMLSelectElement).value })">
            <option value="roam">底部自由漫步</option>
            <option value="seated">前排整齐入座</option>
          </select>
        </div>
      </div>

      <div class="row" style="justify-content:space-between;">
        <span class="muted" style="font-size:12px;">同屏席位上限：{{ cfg.max_visible || 12 }}</span>
        <input type="range" min="4" max="24" :value="cfg.max_visible || 12" style="width:120px;" @change="saveConfig({ max_visible: Number(($event.target as HTMLInputElement).value) })" />
      </div>

      <div class="col" style="gap:6px; flex:1; min-height:120px; overflow-y:auto;">
        <button
          v-for="m in members"
          :key="m.uid_key"
          class="roster-row"
          :class="{ active: selectedMember?.uid_key === m.uid_key }"
          @click="selectedUid = m.uid_key"
        >
          <span class="badge" :class="tierLabel(m.guard_level).cls">{{ tierLabel(m.guard_level).text }}</span>
          <span style="font-weight:700; font-size:13px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">{{ m.display_name }}</span>
          <span class="spacer" />
          <span v-if="m.custom_title" class="muted" style="font-size:11px;">{{ m.custom_title }}</span>
        </button>
        <div v-if="members.length === 0" class="muted" style="padding:20px 8px; text-align:center; font-size:12.5px;">
          暂无在舰成员 · 点击上方「生成演示席位」或连接直播间即可自动识别大航海入席
        </div>
      </div>

      <button v-if="members.length > 0" class="btn btn-sm btn-danger" @click="clearStage">清空当前席位</button>
    </section>

    <!-- Center: Game-Grade Character-Select Workshop -->
    <section class="card col" style="min-height:0; overflow-y:auto; gap:12px;">
      <div class="row" style="justify-content:space-between;">
        <div class="card-title" style="margin:0;">
          <StudioIcon name="stamp" :size="16" />
          形象装扮台
          <span v-if="selectedMember" class="badge badge-info">{{ selectedMember.display_name }}</span>
        </div>
        <button v-if="selectedMember" class="btn btn-sm btn-primary" @click="saveProfile">保存形象</button>
      </div>

      <div class="wardrobe-stage">
        <FleetAvatarPreview
          :avatar="editAvatar"
          :guard-level="selectedMember?.guard_level || 3"
          :action="previewAction"
          :concert-mode="Boolean(state.songs?.current_song)"
          :width="240"
          :height="196"
        />
        <div class="row" style="gap:6px; flex-wrap:wrap; justify-content:center; margin-top:4px;">
          <button
            v-for="a in (catalog.actions || [])"
            :key="a.id"
            class="btn btn-sm"
            :class="previewAction === a.id ? 'btn-primary' : ''"
            @click="triggerAction(a.id)"
          >{{ a.label }}</button>
        </div>
      </div>

      <div class="col" style="gap:10px;">
        <div class="field">
          <label>选择手绘角色原型（8 套原创二次元立绘）</label>
          <div class="archetype-grid">
            <button
              v-for="ar in (catalog.archetypes || [])"
              :key="ar.id"
              class="arch-card"
              :class="{ active: editAvatar.archetype === ar.id }"
              @click="editAvatar.archetype = ar.id"
            >
              <img :src="`/fleet_art/${ar.id}.png`" :alt="ar.label" class="arch-thumb" />
              <span class="arch-label">{{ ar.label }}</span>
            </button>
          </div>
        </div>

        <div class="field">
          <label>专属头衔（可选，显示在名字旁）</label>
          <input v-model="customTitle" class="input" placeholder="如：头号观测者 / 甜点赞助商" />
        </div>

        <div class="field">
          <label>角色染色主题</label>
          <div class="row" style="gap:7px; flex-wrap:wrap;">
            <button
              v-for="p in (catalog.palettes || [])"
              :key="p.id"
              class="btn btn-sm"
              :class="editAvatar.palette === p.id ? 'btn-primary' : ''"
              @click="editAvatar.palette = p.id"
            >
              <span class="swatch-dot" :style="{ background: p.swatch }" />
              {{ p.label }}
            </button>
          </div>
        </div>

        <div class="field">
          <label>星环 / 光翼</label>
          <div class="row" style="gap:6px; flex-wrap:wrap;">
            <button
              v-for="h in (catalog.halos || [])"
              :key="h.id"
              class="btn btn-sm"
              :class="editAvatar.halo === h.id ? 'btn-primary' : ''"
              @click="editAvatar.halo = h.id"
            >{{ h.label }}</button>
          </div>
        </div>

        <div class="field">
          <label>浮游伴宠</label>
          <div class="row" style="gap:6px; flex-wrap:wrap;">
            <button
              v-for="c in (catalog.companions || [])"
              :key="c.id"
              class="btn btn-sm"
              :class="editAvatar.companion === c.id ? 'btn-primary' : ''"
              @click="editAvatar.companion = c.id"
            >{{ c.label }}</button>
          </div>
        </div>
      </div>
    </section>

    <!-- Right: Live OBS Preview & Danmaku Command Guide -->
    <section class="col" style="min-height:0; gap:12px;">
      <div class="card col" style="gap:10px;">
        <div class="row" style="justify-content:space-between;">
          <div class="card-title" style="margin:0;"><StudioIcon name="panel" :size="16" /> OBS 底部席位实时预览</div>
          <button class="btn btn-sm btn-primary" @click="copyText(`${origin}/overlay/fleet`, '已复制大航海观众席 OBS 独立源！')">
            <StudioIcon name="copy" :size="13" /> 复制 OBS 源
          </button>
        </div>
        <div class="preview-stage-frame">
          <iframe :src="`${origin}/overlay/fleet?preview_bg=1`" title="星舰观演席 OBS 预览" />
        </div>
        <div class="muted" style="font-size:12px; line-height:1.5;">
          建议在 OBS 添加浏览器源（<code>1920×1080</code>），仅占用画面最底部安全区，绝不遮挡主播主画面与 Live2D 立绘。
        </div>
      </div>

      <div class="card col" style="gap:8px;">
        <div class="row" style="justify-content:space-between;">
          <div class="card-title" style="margin:0;"><StudioIcon name="guide" :size="16" /> 观众弹幕自助换装指令</div>
          <button class="btn btn-sm" @click="copyText(cmdGuide, '已复制弹幕换装指令！')">复制指令</button>
        </div>
        <div class="muted" style="font-size:12px; line-height:1.6;">
          <div><code>换装 船长 樱花粉 小皇冠 漂浮奶茶</code> — 一句话切换角色/配色/头饰/挂件并永久保存</div>
          <div><code>换装 随机</code> — 随机抽取一套全新造型</div>
          <div><code>贴贴 昵称</code> — 飞奔向指定在舰好友贴贴并爆出爱心粒子</div>
          <div><code>动作 放烟花 / 应援 / 跳舞 / 干杯 / 冲刺 / 挥手 / 休息</code></div>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.fleet-grid {
  display: grid;
  grid-template-columns: 280px minmax(0, 1fr) 390px;
  gap: 14px;
  height: 100%;
  min-height: 0;
}
.roster-row {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 10px;
  border-radius: 8px;
  border: 1px solid var(--hairline);
  background: var(--surface-1);
  color: var(--text);
  cursor: pointer;
  text-align: left;
}
.roster-row.active {
  border-color: var(--brand-blue);
  background: var(--surface-3);
}
.wardrobe-stage {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 10px 14px;
  border-radius: 10px;
  background: radial-gradient(circle at 50% 45%, rgba(56, 189, 248, 0.09), var(--surface-1));
  border: 1px solid var(--hairline);
}
.archetype-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 8px;
}
.arch-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  padding: 7px 6px;
  border-radius: 9px;
  border: 1px solid var(--hairline);
  background: var(--surface-1);
  color: var(--text);
  cursor: pointer;
  transition: border-color 0.14s, transform 0.12s;
}
.arch-card:hover {
  border-color: var(--hairline-strong);
  transform: translateY(-1px);
}
.arch-card.active {
  border-color: var(--brand-blue);
  background: rgba(56, 189, 248, 0.12);
}
.arch-thumb {
  width: 56px;
  height: 56px;
  object-fit: contain;
}
.arch-label {
  font-size: 11.5px;
  font-weight: 700;
}
.swatch-dot {
  display: inline-block;
  width: 10px;
  height: 10px;
  border-radius: 50%;
}
</style>
