<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { Search } from 'lucide-vue-next'
import { api, copyText, showToast, state } from '../api'

const props = defineProps<{ open: boolean }>()
const emit = defineEmits<{ (e: 'close'): void; (e: 'open-guide'): void }>()

const router = useRouter()
const query = ref('')
const inputRef = ref<HTMLInputElement | null>(null)

watch(() => props.open, async (v) => {
  if (v) {
    query.value = ''
    await nextTick()
    inputRef.value?.focus()
  }
})

interface CmdItem {
  id: string
  group: string
  title: string
  sub: string
  run: () => void | Promise<void>
}

const items = computed<CmdItem[]>(() => {
  const list: CmdItem[] = [
    { id: 'act-panic', group: '快捷控制', title: state.panic_active ? '✅ 恢复 OBS 画面显示' : '🚨 紧急清屏并暂停上屏', sub: '快捷键 Ctrl+Shift+X', run: async () => { await api(state.panic_active ? '/api/safety/resume' : '/api/safety/panic', { method: 'POST', body: '{}' }); showToast(state.panic_active ? '已恢复上屏' : '已紧急清屏！') } },
    { id: 'act-quiet', group: '快捷控制', title: '🌙 切换助眠静音模式', sub: '静音提示音与游戏音效', run: async () => { const r = await api<{ asmr_quiet_mode: boolean }>('/api/safety/quiet', { method: 'POST', body: '{}' }); showToast(r.asmr_quiet_mode ? '已开启助眠静音' : '已关闭助眠静音') } },
    { id: 'act-hl', group: '快捷控制', title: '📌 记录高能切片打点', sub: '快捷键 Ctrl+Shift+M', run: async () => { const r = await api<{ offset_str: string }>('/api/session/highlight', { method: 'POST', body: '{}' }); showToast(`已打点 @ ${r.offset_str}`) } },
    { id: 'act-ov', group: '快捷控制', title: '📋 复制 OBS 总画面地址 (/overlay)', sub: '粘贴到 OBS 浏览器源即可', run: () => copyText(`${location.origin}/overlay`, '已复制 OBS 总画面地址') },
    { id: 'act-guide', group: '快捷控制', title: '📖 打开新手开播向导', sub: '3 分钟快速上手教程', run: () => emit('open-guide') },
    { id: 'nav-guide', group: '快捷控制', title: '📚 完整图文教程与指令手册', sub: '全页面、13款游戏、OBS配置与开播自检清单', run: () => router.push('/guide') },
    { id: 'nav-home', group: '页面跳转', title: '开播总控台', sub: '连接直播间、一键切场景、OBS 实时预览', run: () => router.push('/') },
    { id: 'nav-games', group: '页面跳转', title: '互动游乐场', sub: '管理与切换 13 款弹幕小游戏', run: () => router.push('/games') },
    { id: 'nav-widgets', group: '页面跳转', title: 'OBS 氛围挂件', sub: '舰长目标进度条、开播倒计时、暂离 BRB', run: () => router.push('/widgets') },
    { id: 'nav-songs', group: '页面跳转', title: '歌回点歌姬', sub: '点歌队列、舰长优先、伴奏搜索', run: () => router.push('/songs') },
    { id: 'nav-marsh', group: '页面跳转', title: '观众棉花糖箱', sub: '审阅弹幕提问、批量导入外站棉花糖', run: () => router.push('/marshmallow') },
    { id: 'nav-raffle', group: '页面跳转', title: '弹幕抽奖', sub: '公平加密随机抽奖与导出', run: () => router.push('/raffle') },
    { id: 'nav-imp', group: '页面跳转', title: '数据与切片复盘', sub: '词云、下播战报 (.md) 与剪映打点 (.srt)', run: () => router.push('/impression') },
    { id: 'nav-int', group: '页面跳转', title: 'OBS / VTS / 遥控联动', sub: '一键装源、Live2D 热键、Stream Deck 触发器', run: () => router.push('/integrations') },
    { id: 'nav-set', group: '页面跳转', title: '外观与系统设置', sub: '切换主题包、导入导出备份、清空观众数据', run: () => router.push('/settings') },
  ]
  for (const g of (state.games || [])) {
    list.push({
      id: `game-${g.id}`,
      group: '一键切换小游戏',
      title: `🎮 ${g.name}`,
      sub: `指令：${(g.commands || []).slice(0, 4).join(' / ')}`,
      run: async () => {
        await api('/api/settings', { method: 'PUT', body: JSON.stringify({ active_view: `game:${g.id}`, active_game_id: g.id }) })
        showToast(`OBS 已切换至：${g.name}`)
        router.push('/games')
      },
    })
  }
  return list
})

const filtered = computed(() => {
  const q = query.value.trim().toLowerCase()
  if (!q) return items.value.slice(0, 12)
  return items.value.filter((it) => it.title.toLowerCase().includes(q) || it.sub.toLowerCase().includes(q) || it.group.toLowerCase().includes(q)).slice(0, 12)
})

async function exec(it: CmdItem) {
  emit('close')
  await it.run()
}
</script>

<template>
  <teleport to="body">
    <div v-if="open" class="palette-backdrop" @click.self="emit('close')" @keydown.esc="emit('close')">
      <div class="palette-box">
        <div class="palette-search">
          <Search :size="16" style="opacity:0.6;" />
          <input ref="inputRef" v-model="query" placeholder="搜索页面、小游戏或快捷操作（如：点歌、清屏、茶诡）…" @keyup.enter="filtered[0] && exec(filtered[0])" />
          <span class="badge">ESC</span>
        </div>
        <div class="palette-list">
          <div v-for="it in filtered" :key="it.id" class="palette-item" @click="exec(it)">
            <div>
              <div style="font-size:13.5px;font-weight:700;">{{ it.title }}</div>
              <div class="muted" style="font-size:11.5px;">{{ it.sub }}</div>
            </div>
            <span class="badge">{{ it.group }}</span>
          </div>
          <div v-if="!filtered.length" class="muted" style="padding:16px;text-align:center;">没有匹配的功能或小游戏</div>
        </div>
      </div>
    </div>
  </teleport>
</template>

<style scoped>
.palette-backdrop {
  position: fixed; inset: 0; z-index: 1000;
  background: rgba(4, 8, 18, 0.65); backdrop-filter: blur(6px);
  display: flex; align-items: flex-start; justify-content: center; padding-top: 12vh;
}
.palette-box {
  width: min(560px, 94vw); border-radius: 18px; overflow: hidden;
  background: var(--bg-soft); border: 1px solid var(--border-strong);
  box-shadow: 0 24px 60px rgba(0,0,0,0.55);
}
.palette-search {
  display: flex; align-items: center; gap: 10px; padding: 12px 16px;
  border-bottom: 1px solid var(--border);
}
.palette-search input {
  flex: 1; background: transparent; border: none; outline: none; color: var(--text); font-size: 14px;
}
.palette-list { max-height: 360px; overflow: auto; padding: 6px; }
.palette-item {
  display: flex; align-items: center; justify-content: space-between; gap: 10px;
  padding: 9px 12px; border-radius: 10px; cursor: pointer;
}
.palette-item:hover { background: rgba(92, 200, 255, 0.12); }
</style>
