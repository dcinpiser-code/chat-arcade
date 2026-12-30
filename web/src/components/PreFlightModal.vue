<script setup lang="ts">
import { ref, watch } from 'vue'
import { api, wsConnected } from '../api'
import StudioIcon from './StudioIcon.vue'

const props = defineProps<{ open: boolean }>()
const emit = defineEmits<{ (e: 'close'): void }>()

const loading = ref(false)
const report = ref<any>(null)
const webglOk = ref(false)

async function runCheck() {
  loading.value = true
  try {
    const c = document.createElement('canvas')
    webglOk.value = Boolean(c.getContext('webgl2') || c.getContext('webgl'))
  } catch {
    webglOk.value = false
  }
  try {
    report.value = await api('/api/preflight')
  } catch {
    report.value = null
  } finally {
    loading.value = false
  }
}

watch(() => props.open, (v) => {
  if (v) runCheck()
})
</script>

<template>
  <teleport to="body">
    <div v-if="open" class="modal-backdrop" @click.self="emit('close')">
      <div class="card modal-box spotlight-card">
        <div class="row" style="justify-content:space-between; margin-bottom:12px;">
          <div class="card-title" style="margin:0;"><StudioIcon name="checkin" :size="18" /> 开播前 10 秒全链路自检</div>
          <button class="btn btn-sm" @click="emit('close')">关闭</button>
        </div>

        <div v-if="loading" class="muted" style="padding:20px 0;">正在检测本地服务、WebGL2 与实时通道…</div>
        <div v-else class="check-list">
          <div class="check-row">
            <span>本地后端引擎 (v{{ report?.version || '?' }})</span>
            <span class="badge" :class="report?.server_ok ? 'badge-ok' : 'badge-err'">{{ report?.server_ok ? '✓ 正常' : '✗ 异常' }}</span>
          </div>
          <div class="check-row">
            <span>WebSocket 实时状态同步</span>
            <span class="badge" :class="wsConnected ? 'badge-ok' : 'badge-err'">{{ wsConnected ? '✓ 已连接' : '✗ 断开' }}</span>
          </div>
          <div class="check-row">
            <span>WebGL2 3D/VFX 渲染上下文</span>
            <span class="badge" :class="webglOk ? 'badge-ok' : 'badge-warn'">{{ webglOk ? '✓ 就绪' : '⚠ 降级' }}</span>
          </div>
          <div class="check-row">
            <span>直播间事件源 ({{ report?.adapter || 'simulator' }})</span>
            <span class="badge" :class="report?.connection_state === 'connected' ? 'badge-ok' : 'badge-warn'">{{ report?.connection_state || '待连接' }}</span>
          </div>
          <div class="check-row">
            <span>主题包与 3D VRM 桌宠</span>
            <span class="badge badge-info">{{ report?.theme_pack_id || 'default' }} · {{ report?.has_vrm ? 'VRM 就绪' : '星光兜底' }}</span>
          </div>
          <div class="check-row">
            <span>当前渲染画质档位</span>
            <span class="badge badge-info">{{ report?.render_tier || 'balanced' }}</span>
          </div>
        </div>

        <div class="row" style="justify-content:flex-end; margin-top:14px;">
          <button class="btn btn-sm btn-primary" @click="runCheck">重新检测</button>
        </div>
      </div>
    </div>
  </teleport>
</template>

<style scoped>
.modal-backdrop { position: fixed; inset: 0; background: rgba(6, 12, 26, 0.72); display: flex; align-items: center; justify-content: center; z-index: 1100; }
.modal-box { width: 460px; max-width: 94vw; }
.check-list { display: flex; flex-direction: column; gap: 8px; }
.check-row { display: flex; justify-content: space-between; align-items: center; padding: 9px 12px; border-radius: 10px; background: var(--input-bg); border: 1px solid var(--border); font-size: 13px; }
</style>
