<script setup lang="ts">
import { onMounted, onUnmounted, ref, watch } from 'vue'
import * as THREE from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { VRMLoaderPlugin, VRMUtils, type VRM } from '@pixiv/three-vrm'
import { createStarFlareTexture } from '../vfx/toonEngine'

const props = withDefaults(
  defineProps<{
    vrmUrl?: string
    mode?: 'standalone' | 'dock'
    singing?: boolean
    cheerSignal?: number
    petSignal?: number
    hypeFever?: boolean
    animOn?: boolean
  }>(),
  { vrmUrl: '', mode: 'standalone', singing: false, cheerSignal: 0, petSignal: 0, hypeFever: false, animOn: true },
)

const canvasRef = ref<HTMLCanvasElement | null>(null)

let renderer: THREE.WebGLRenderer | null = null
let scene: THREE.Scene | null = null
let camera: THREE.PerspectiveCamera | null = null
let currentVrm: VRM | null = null
let fallbackGroup: THREE.Group | null = null
let sparkleGroup: THREE.Group | null = null
let raf = 0
let lastTime = 0
let cheerUntil = 0
let petUntil = 0
let nextBlinkAt = 2.5

function clearCurrentModel() {
  if (!scene) return
  if (currentVrm) {
    scene.remove(currentVrm.scene)
    VRMUtils.deepDispose(currentVrm.scene)
    currentVrm = null
  }
  if (fallbackGroup) {
    scene.remove(fallbackGroup)
    fallbackGroup = null
  }
}

function buildFallbackSpirit() {
  if (!scene || !camera) return
  clearCurrentModel()
  const g = new THREE.Group()

  const bodyMat = new THREE.MeshToonMaterial({ color: 0x9be4ff })
  const accentMat = new THREE.MeshToonMaterial({ color: 0xf472b6 })
  const goldMat = new THREE.MeshToonMaterial({ color: 0xfde68a })
  const eyeMat = new THREE.MeshBasicMaterial({ color: 0x1e1b4b })

  const body = new THREE.Mesh(new THREE.SphereGeometry(0.55, 28, 24), bodyMat)
  body.scale.set(1, 1.08, 0.92)
  body.position.y = 0.72

  const earL = new THREE.Mesh(new THREE.ConeGeometry(0.18, 0.44, 14), accentMat)
  earL.position.set(-0.34, 1.32, 0.05)
  earL.rotation.z = 0.35

  const earR = new THREE.Mesh(new THREE.ConeGeometry(0.18, 0.44, 14), accentMat)
  earR.position.set(0.34, 1.32, 0.05)
  earR.rotation.z = -0.35

  const eyeL = new THREE.Mesh(new THREE.SphereGeometry(0.065, 12, 12), eyeMat)
  eyeL.position.set(-0.19, 0.78, 0.47)
  const eyeR = new THREE.Mesh(new THREE.SphereGeometry(0.065, 12, 12), eyeMat)
  eyeR.position.set(0.19, 0.78, 0.47)

  const specMat = new THREE.MeshBasicMaterial({ color: 0xffffff })
  const specL = new THREE.Mesh(new THREE.SphereGeometry(0.022, 8, 8), specMat)
  specL.position.set(-0.21, 0.81, 0.525)
  const specR = specL.clone()
  specR.position.x = 0.17

  const cheekL = new THREE.Mesh(new THREE.SphereGeometry(0.075, 10, 10), accentMat)
  cheekL.scale.set(1.2, 0.65, 0.4)
  cheekL.position.set(-0.29, 0.66, 0.44)
  const cheekR = cheekL.clone()
  cheekR.position.x = 0.29

  const halo = new THREE.Mesh(new THREE.TorusGeometry(0.42, 0.04, 12, 36), goldMat)
  halo.rotation.x = Math.PI / 2.2
  halo.position.y = 1.62

  const armL = new THREE.Mesh(new THREE.CapsuleGeometry(0.09, 0.24, 8, 12), bodyMat)
  armL.position.set(-0.6, 0.68, 0.08)
  armL.rotation.z = 0.55
  const armR = armL.clone()
  armR.position.x = 0.6
  armR.rotation.z = -0.55

  g.add(body, earL, earR, eyeL, eyeR, specL, specR, cheekL, cheekR, halo, armL, armR)
  g.userData = { halo, armL, armR }
  scene.add(g)
  fallbackGroup = g

  camera.position.set(0, 0.96, 4.35)
  camera.lookAt(0, 0.92, 0)
}

function loadVrmModel(url: string) {
  if (!url) {
    buildFallbackSpirit()
    return
  }
  const loader = new GLTFLoader()
  loader.register((parser) => new VRMLoaderPlugin(parser))
  loader.load(
    url,
    (gltf) => {
      if (!scene || !camera) return
      clearCurrentModel()
      const vrm = gltf.userData.vrm as VRM | undefined
      if (!vrm) {
        buildFallbackSpirit()
        return
      }
      try {
        VRMUtils.removeUnnecessaryVertices(gltf.scene)
        VRMUtils.combineSkeletons(gltf.scene)
      } catch {}
      try {
        VRMUtils.rotateVRM0(vrm)
      } catch {}

      currentVrm = vrm
      scene.add(vrm.scene)

      // Auto-frame camera to full chibi silhouette with breathing room
      const box = new THREE.Box3().setFromObject(vrm.scene)
      const size = new THREE.Vector3()
      const center = new THREE.Vector3()
      box.getSize(size)
      box.getCenter(center)
      const maxDim = Math.max(size.y, size.x, 0.8)
      const dist = (maxDim * 0.58) / Math.tan((camera.fov * Math.PI) / 360)
      camera.position.set(center.x, center.y + size.y * 0.04, center.z + dist * 1.18)
      camera.lookAt(center.x, center.y, center.z)
    },
    undefined,
    () => {
      buildFallbackSpirit()
    },
  )
}

function buildSparkles() {
  if (!scene) return
  const g = new THREE.Group()
  const tex = createStarFlareTexture('#fde68a')
  const mat = new THREE.SpriteMaterial({ map: tex, transparent: true, opacity: 0.92, blending: THREE.AdditiveBlending, depthWrite: false })
  for (let i = 0; i < 10; i++) {
    const s = new THREE.Sprite(mat)
    const a = (i / 10) * Math.PI * 2
    s.scale.set(0.24, 0.24, 1)
    s.position.set(Math.cos(a) * 1.05, 0.25 + (i % 3) * 0.38, Math.sin(a) * 0.55 - 0.15)
    g.add(s)
  }
  g.visible = false
  scene.add(g)
  sparkleGroup = g
}

function initThree() {
  const canvas = canvasRef.value
  if (!canvas || renderer) return
  const w = canvas.clientWidth || (props.mode === 'dock' ? 320 : 640)
  const h = canvas.clientHeight || (props.mode === 'dock' ? 360 : 720)
  renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true, powerPreference: 'high-performance' })
  renderer.outputColorSpace = THREE.SRGBColorSpace
  renderer.toneMapping = THREE.ACESFilmicToneMapping
  renderer.toneMappingExposure = 1.08
  renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1))
  renderer.setSize(w, h, false)
  renderer.setClearColor(0x000000, 0)

  scene = new THREE.Scene()
  camera = new THREE.PerspectiveCamera(34, w / h, 0.1, 50)
  camera.position.set(0, 0.95, 3.0)

  const hemi = new THREE.HemisphereLight(0xfff7ff, 0x3b82f6, 1.15)
  const key = new THREE.DirectionalLight(0xfffbeb, 1.35)
  key.position.set(2.5, 4.0, 3.5)
  const rim = new THREE.DirectionalLight(0x7dd3fc, 0.85)
  rim.position.set(-3.0, 2.0, -2.5)
  scene.add(hemi, key, rim)

  buildSparkles()
  loadVrmModel(props.vrmUrl || '')

  lastTime = performance.now()
  const loop = (now: number) => {
    const dt = Math.min(0.05, Math.max(0.001, (now - lastTime) * 0.001))
    lastTime = now
    const t = now * 0.001
    const cheering = t < cheerUntil
    const petting = t < petUntil

    if (sparkleGroup) {
      sparkleGroup.visible = cheering || petting || Boolean(props.hypeFever)
      if (sparkleGroup.visible) {
        sparkleGroup.rotation.y = t * 1.8
        sparkleGroup.position.y = Math.sin(t * 3.2) * 0.08
      }
    }

    if (currentVrm) {
      const hum = currentVrm.humanoid
      const spine = hum?.getNormalizedBoneNode('spine')
      const head = hum?.getNormalizedBoneNode('head')
      const lArm = hum?.getNormalizedBoneNode('leftUpperArm')
      const rArm = hum?.getNormalizedBoneNode('rightUpperArm')

      if (spine) {
        spine.rotation.x = Math.sin(t * 1.8) * 0.025
        spine.rotation.z = props.singing ? Math.sin(t * 3.2) * 0.06 : Math.sin(t * 1.1) * 0.02
      }
      if (head) {
        head.rotation.z = props.singing ? Math.sin(t * 3.2 + 0.4) * 0.08 : Math.sin(t * 1.2) * 0.04
        head.rotation.y = petting ? Math.sin(t * 5.0) * 0.14 : Math.sin(t * 0.7) * 0.06
      }
      if (lArm && rArm) {
        if (cheering) {
          lArm.rotation.z = 0.25 + Math.sin(t * 9) * 0.25
          rArm.rotation.z = -0.25 - Math.sin(t * 9) * 0.25
        } else if (petting) {
          lArm.rotation.z = 1.15
          rArm.rotation.z = -0.35 + Math.sin(t * 8) * 0.22
        } else {
          lArm.rotation.z = 1.15 + Math.sin(t * 1.6) * 0.03
          rArm.rotation.z = -1.15 - Math.sin(t * 1.6) * 0.03
        }
      }
      currentVrm.scene.position.y = cheering ? Math.abs(Math.sin(t * 7.5)) * 0.16 : 0

      if (currentVrm.expressionManager) {
        const happyVal = cheering ? 0.95 : petting ? 0.85 : props.singing ? 0.6 : 0.15
        try {
          currentVrm.expressionManager.setValue('happy', happyVal)
        } catch {}
        if (t >= nextBlinkAt) {
          const blinkPhase = (t - nextBlinkAt) / 0.18
          if (blinkPhase <= 1) {
            try {
              currentVrm.expressionManager.setValue('blink', Math.sin(blinkPhase * Math.PI))
            } catch {}
          } else {
            try {
              currentVrm.expressionManager.setValue('blink', 0)
            } catch {}
            nextBlinkAt = t + 3.4 + Math.random() * 2.2
          }
        }
      }
      currentVrm.update(dt)
    } else if (fallbackGroup) {
      fallbackGroup.position.y = cheering ? Math.abs(Math.sin(t * 7.0)) * 0.22 : Math.sin(t * 2.1) * 0.05
      fallbackGroup.rotation.y = props.singing ? Math.sin(t * 2.6) * 0.22 : Math.sin(t * 0.9) * 0.12
      const { halo, armL, armR } = fallbackGroup.userData as any
      if (halo) halo.rotation.z = t * 1.4
      if (armL && armR) {
        armL.rotation.z = cheering ? 2.2 + Math.sin(t * 10) * 0.3 : 0.55 + Math.sin(t * 2) * 0.08
        armR.rotation.z = cheering ? -2.2 - Math.sin(t * 10) * 0.3 : -0.55 - Math.sin(t * 2) * 0.08
      }
    }

    if (renderer && scene && camera) renderer.render(scene, camera)
    raf = requestAnimationFrame(loop)
  }
  raf = requestAnimationFrame(loop)
}

watch(() => props.vrmUrl, (u) => {
  if (scene) loadVrmModel(u || '')
})
watch(() => props.cheerSignal, () => {
  cheerUntil = performance.now() * 0.001 + 2.8
})
watch(() => props.petSignal, () => {
  petUntil = performance.now() * 0.001 + 2.4
})

onMounted(() => {
  initThree()
  ;(window as any).__triggerMascotReaction = (kind: 'cheer' | 'pet' | 'sing') => {
    const now = performance.now() * 0.001
    if (kind === 'cheer') cheerUntil = now + 3.2
    else if (kind === 'pet') petUntil = now + 3.0
  }
})

onUnmounted(() => {
  if (raf) cancelAnimationFrame(raf)
  clearCurrentModel()
  if (renderer) renderer.dispose()
})
</script>

<template>
  <div class="vrm-stage-wrap" :class="mode === 'dock' ? 'is-dock' : 'is-standalone'">
    <canvas ref="canvasRef" class="vrm-canvas" />
  </div>
</template>

<style scoped>
.vrm-stage-wrap {
  pointer-events: none;
  display: flex;
  align-items: flex-end;
  justify-content: center;
}
.vrm-stage-wrap.is-standalone {
  position: fixed;
  inset: 0;
}
.vrm-stage-wrap.is-dock {
  position: fixed;
  right: 2%;
  bottom: 2%;
  width: clamp(110px, 16vw, 260px);
  height: clamp(120px, 28vh, 300px);
  z-index: 42;
}
.vrm-canvas {
  width: 100%;
  height: 100%;
  display: block;
}
</style>
