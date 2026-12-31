<script setup lang="ts">
import { computed, onUnmounted, ref } from 'vue'
import { api, showToast, state } from '../api'
import StudioIcon from './StudioIcon.vue'

const adapter = ref<string>(state.connection?.source || 'blivedm_web')
const roomInput = ref<string>(state.settings?.room_id || '')
const busy = ref(false)

const qrOpen = ref(false)
const qrImage = ref('')
const qrStatus = ref('请使用 B 站手机客户端扫码登录')
let pollTimer: number | undefined

const isConnected = computed(() => state.connection?.state === 'connected')
const isAuthed = computed(() => Boolean(state.auth?.has_cookie || state.auth?.logged_in))

async function connectRoom() {
  if (adapter.value !== 'simulator' && adapter.value !== 'jlivertool' && !roomInput.value.trim()) {
    return showToast('请输入 B 站房间号或直播间链接')
  }
  busy.value = true
  try {
    await api('/api/connection/connect', {
      method: 'POST',
      body: JSON.stringify({
        adapter: adapter.value,
        room_id: roomInput.value.trim() || 'sim-local',
      }),
    })
    showToast('已发起直播间连接')
  } catch (e: any) {
    showToast(e.message)
  } finally {
    busy.value = false
  }
}

async function disconnectRoom() {
  busy.value = true
  try {
    await api('/api/connection/disconnect', { method: 'POST', body: '{}' })
    showToast('已断开直播间连接')
  } catch (e: any) {
    showToast(e.message)
  } finally {
    busy.value = false
  }
}

async function openQrLogin() {
  qrOpen.value = true
  qrImage.value = ''
  qrStatus.value = '正在生成 B 站登录二维码…'
  try {
    const res = await api<{ qrcode_key: string; image_base64: string }>('/api/auth/qr/generate', {
      method: 'POST',
      body: '{}',
    })
    qrImage.value = res.image_base64
    qrStatus.value = '请打开手机 B 站扫码并确认登录（用于解锁完整观众昵称与大航海名单）'
    if (pollTimer) clearInterval(pollTimer)
    pollTimer = window.setInterval(async () => {
      try {
        const p = await api<{ status: string; message?: string }>(`/api/auth/qr/poll?qrcode_key=${encodeURIComponent(res.qrcode_key)}`)
        if (p.status === 'confirmed') {
          qrStatus.value = '✅ 登录成功！已解锁完整昵称与大航海名单'
          if (pollTimer) clearInterval(pollTimer)
          setTimeout(() => { qrOpen.value = false }, 1200)
          showToast('B 站扫码登录成功！')
        } else if (p.status === 'expired') {
          qrStatus.value = '二维码已过期，请关闭后重新生成'
          if (pollTimer) clearInterval(pollTimer)
        }
      } catch {}
    }, 2000)
  } catch (e: any) {
    qrStatus.value = `生成失败：${e.message}`
  }
}

async function logoutAuth() {
  try {
    await api('/api/auth/logout', { method: 'POST', body: '{}' })
    showToast('已退出 B 站账号登录')
  } catch (e: any) {
    showToast(e.message)
  }
}

onUnmounted(() => {
  if (pollTimer) clearInterval(pollTimer)
})
</script>

<template>
  <section class="connect-bar">
    <div class="row" style="gap:8px; flex:1; flex-wrap:nowrap; min-width:0;">
      <span class="badge" :class="isConnected ? 'badge-ok' : 'badge-warn'">
        {{ isConnected ? '● 已连接' : '○ 未连接' }}
      </span>
      <select v-model="adapter" class="select" style="width:155px; flex-shrink:0;">
        <option value="blivedm_web">B站免插件直连</option>
        <option value="jlivertool">JLiverTool 桥接</option>
        <option value="bilibili_official">官方开放平台</option>
        <option value="simulator">本地拟真演练</option>
      </select>
      <input
        v-if="adapter !== 'simulator'"
        v-model="roomInput"
        class="input"
        style="max-width:260px;"
        placeholder="输入房间号或 live.bilibili.com 链接"
        @keyup.enter="connectRoom"
      />
      <button class="btn btn-sm btn-primary" :disabled="busy" @click="connectRoom">
        {{ isConnected ? '重连' : '一键直连' }}
      </button>
      <button v-if="isConnected" class="btn btn-sm" :disabled="busy" @click="disconnectRoom">断开</button>
    </div>

    <div class="row" style="gap:8px; flex-shrink:0;">
      <span v-if="isAuthed" class="badge badge-ok">✓ 已解锁完整昵称/大航海</span>
      <button v-if="!isAuthed" class="btn btn-sm" @click="openQrLogin">
        <StudioIcon name="checkin" :size="13" /> 扫码解锁昵称头像
      </button>
      <button v-else class="btn btn-sm" @click="logoutAuth">退出登录</button>
    </div>

    <teleport to="body">
      <div v-if="qrOpen" class="qr-backdrop" @click.self="qrOpen = false">
        <div class="card col" style="width:340px; align-items:center; text-align:center; gap:12px;">
          <div class="card-title" style="margin:0;">B 站扫码解锁完整身份</div>
          <img v-if="qrImage" :src="qrImage" alt="B站登录二维码" style="width:190px;height:190px;border-radius:12px;background:#fff;padding:8px;" />
          <div class="muted" style="font-size:12.5px; line-height:1.5;">{{ qrStatus }}</div>
          <button class="btn btn-sm" @click="qrOpen = false">关闭</button>
        </div>
      </div>
    </teleport>
  </section>
</template>

<style scoped>
.connect-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 9px 14px;
  border-radius: 12px;
  background: var(--surface-2);
  border: 1px solid var(--hairline);
  flex-shrink: 0;
}
.qr-backdrop {
  position: fixed;
  inset: 0;
  z-index: 1100;
  background: rgba(4, 8, 18, 0.72);
  backdrop-filter: blur(8px);
  display: flex;
  align-items: center;
  justify-content: center;
}
</style>
