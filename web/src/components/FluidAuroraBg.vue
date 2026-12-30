<script setup lang="ts">
import { onMounted, onUnmounted, ref, watch } from 'vue'

const props = withDefaults(
  defineProps<{
    energy?: number
    fever?: boolean
    renderTier?: string
  }>(),
  { energy: 0.25, fever: false, renderTier: 'balanced' },
)

const canvasRef = ref<HTMLCanvasElement | null>(null)
let gl: WebGLRenderingContext | null = null
let program: WebGLProgram | null = null
let uTime: WebGLUniformLocation | null = null
let uEnergy: WebGLUniformLocation | null = null
let uFever: WebGLUniformLocation | null = null
let raf = 0

function initGL() {
  const c = canvasRef.value
  if (!c || props.renderTier === 'eco') return
  gl = c.getContext('webgl', { alpha: true, premultipliedAlpha: false })
  if (!gl) return
  const scale = props.renderTier === 'cinema' ? 1 : 0.5
  c.width = Math.round((window.innerWidth || 1920) * scale)
  c.height = Math.round((window.innerHeight || 1080) * scale)
  gl.viewport(0, 0, c.width, c.height)

  const vs = `attribute vec2 p; varying vec2 vUv; void main(){ vUv=p*0.5+0.5; gl_Position=vec4(p,0.,1.); }`
  const fs = `
    precision mediump float;
    varying vec2 vUv;
    uniform float uTime;
    uniform float uEnergy;
    uniform float uFever;
    void main() {
      vec2 p = vUv * 2.0 - 1.0;
      float t = uTime * (0.45 + uEnergy * 0.55);
      float w1 = sin(p.x * 2.6 + t + sin(p.y * 2.2 - t * 0.7));
      float w2 = cos(p.y * 3.1 - t * 0.9 + sin(p.x * 1.9 + t * 0.5));
      float flow = 0.5 + 0.5 * sin(w1 + w2);
      vec3 c1 = vec3(0.18, 0.58, 0.95);
      vec3 c2 = vec3(0.86, 0.36, 0.74);
      vec3 c3 = vec3(0.98, 0.82, 0.42);
      vec3 col = mix(c1, c2, flow);
      col = mix(col, c3, uFever * 0.35 * smoothstep(0.4, 0.95, flow));
      float edge = smoothstep(1.35, 0.25, length(p));
      float alpha = (0.14 + uEnergy * 0.16 + uFever * 0.10) * edge;
      gl_FragColor = vec4(col, alpha);
    }
  `
  const compile = (type: number, src: string) => {
    const s = gl!.createShader(type)!
    gl!.shaderSource(s, src)
    gl!.compileShader(s)
    return s
  }
  program = gl.createProgram()!
  gl.attachShader(program, compile(gl.VERTEX_SHADER, vs))
  gl.attachShader(program, compile(gl.FRAGMENT_SHADER, fs))
  gl.linkProgram(program)
  gl.useProgram(program)

  const buf = gl.createBuffer()
  gl.bindBuffer(gl.ARRAY_BUFFER, buf)
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW)
  const loc = gl.getAttribLocation(program, 'p')
  gl.enableVertexAttribArray(loc)
  gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0)

  uTime = gl.getUniformLocation(program, 'uTime')
  uEnergy = gl.getUniformLocation(program, 'uEnergy')
  uFever = gl.getUniformLocation(program, 'uFever')

  const loop = (now: number) => {
    if (!gl || !program || props.renderTier === 'eco') return
    gl.clearColor(0, 0, 0, 0)
    gl.clear(gl.COLOR_BUFFER_BIT)
    gl.uniform1f(uTime, now * 0.001)
    gl.uniform1f(uEnergy, props.energy ?? 0.25)
    gl.uniform1f(uFever, props.fever ? 1.0 : 0.0)
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4)
    raf = requestAnimationFrame(loop)
  }
  raf = requestAnimationFrame(loop)
}

watch(() => props.renderTier, (t) => {
  if (t === 'eco' && raf) {
    cancelAnimationFrame(raf)
    raf = 0
  } else if (t !== 'eco' && !raf) {
    initGL()
  }
})

onMounted(() => initGL())
onUnmounted(() => {
  if (raf) cancelAnimationFrame(raf)
})
</script>

<template>
  <canvas v-show="renderTier !== 'eco'" ref="canvasRef" class="fluid-aurora-canvas" />
</template>

<style scoped>
.fluid-aurora-canvas {
  position: fixed;
  inset: 0;
  width: 100vw;
  height: 100vh;
  pointer-events: none;
  z-index: 1;
}
</style>
