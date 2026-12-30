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
    cameraPreset?: 'full' | 'bust' | 'peek'
    singing?: boolean
    cheerSignal?: number
    petSignal?: number
    propSignal?: number
    propKind?: string
    bubbleText?: string
    beatEnergy?: number
    lipSyncLevel?: number
    hypeFever?: boolean
    animOn?: boolean
  }>(),
  {
    vrmUrl: '',
    mode: 'standalone',
    cameraPreset: 'full',
    singing: false,
    cheerSignal: 0,
    petSignal: 0,
    propSignal: 0,
    propKind: 'milktea',
    bubbleText: '',
    beatEnergy: 0.25,
    lipSyncLevel: 0,
    hypeFever: false,
    animOn: true,
  },
)

const canvasRef = ref<HTMLCanvasElement | null>(null)
const activeBubble = ref('')
let bubbleTimer: number | undefined

let renderer: THREE.WebGLRenderer | null = null
let scene: THREE.Scene | null = null
let camera: THREE.PerspectiveCamera | null = null
let currentVrm: VRM | null = null
let fallbackGroup: THREE.Group | null = null
let sparkleGroup: THREE.Group | null = null
let lightsticksGroup: THREE.Group | null = null
let propGroup: THREE.Group | null = null
let modelCenter = new THREE.Vector3(0, 0.9, 0)
let modelSize = new THREE.Vector3(1, 1.4, 1)
let raf = 0
let lastTime = 0
let cheerUntil = 0
let petUntil = 0
let propUntil = 0
let nextBlinkAt = 2.5

function applyCameraPreset(preset: 'full' | 'bust' | 'peek' = props.cameraPreset || 'full') {
  if (!camera) return
  const maxDim = Math.max(modelSize.y, modelSize.x, 0.8)
  const baseDist = (maxDim * 0.58) / Math.tan((camera.fov * Math.PI) / 360)
  const isTall = modelSize.y > 1.25
  if (isTall) {
    if (preset === 'bust') {
      camera.position.set(modelCenter.x, modelCenter.y + modelSize.y * 0.28, modelCenter.z + baseDist * 0.56)
      camera.lookAt(modelCenter.x, modelCenter.y + modelSize.y * 0.26, modelCenter.z)
    } else if (preset === 'peek') {
      camera.position.set(modelCenter.x, modelCenter.y + modelSize.y * 0.34, modelCenter.z + baseDist * 0.62)
      camera.lookAt(modelCenter.x, modelCenter.y + modelSize.y * 0.14, modelCenter.z)
    } else {
      camera.position.set(modelCenter.x, modelCenter.y + modelSize.y * 0.04, modelCenter.z + baseDist * 1.15)
      camera.lookAt(modelCenter.x, modelCenter.y + modelSize.y * 0.02, modelCenter.z)
    }
    return
  }
  if (preset === 'bust') {
    camera.position.set(modelCenter.x, modelCenter.y + modelSize.y * 0.18, modelCenter.z + baseDist * 0.68)
    camera.lookAt(modelCenter.x, modelCenter.y + modelSize.y * 0.16, modelCenter.z)
  } else if (preset === 'peek') {
    camera.position.set(modelCenter.x, modelCenter.y + modelSize.y * 0.28, modelCenter.z + baseDist * 0.85)
    camera.lookAt(modelCenter.x, modelCenter.y - modelSize.y * 0.08, modelCenter.z)
  } else {
    camera.position.set(modelCenter.x, modelCenter.y + modelSize.y * 0.04, modelCenter.z + baseDist * 1.18)
    camera.lookAt(modelCenter.x, modelCenter.y, modelCenter.z)
  }
}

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

  modelCenter.set(0, 0.92, 0)
  modelSize.set(1.2, 1.85, 1.0)
  applyCameraPreset(props.cameraPreset)
  ;(window as any).__vrmReady = true
}

function loadVrmModel(url: string) {
  ;(window as any).__vrmReady = false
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
      vrm.scene.traverse((obj: any) => {
        if (obj.isMesh && obj.material) {
          const mats = Array.isArray(obj.material) ? obj.material : [obj.material]
          let hasTranslucent = false
          for (const m of mats) {
            if (m.transparent && (!m.alphaTest || m.alphaTest === 0)) {
              m.depthWrite = false
              m.side = THREE.DoubleSide
              hasTranslucent = true
            }
          }
          if (hasTranslucent) obj.renderOrder = 2
        }
      })
      scene.add(vrm.scene)

      const box = new THREE.Box3().setFromObject(vrm.scene)
      box.getSize(modelSize)
      box.getCenter(modelCenter)
      applyCameraPreset(props.cameraPreset)
      ;(window as any).__vrmReady = true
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

function buildLightsticksAndProp() {
  if (!scene) return
  const lg = new THREE.Group()
  const stickGeo = new THREE.CylinderGeometry(0.025, 0.025, 0.42, 10)
  const stickL = new THREE.Mesh(stickGeo, new THREE.MeshBasicMaterial({ color: 0x5cc8ff }))
  stickL.position.set(-0.55, 0.85, 0.35)
  const stickR = new THREE.Mesh(stickGeo, new THREE.MeshBasicMaterial({ color: 0xf472b6 }))
  stickR.position.set(0.55, 0.85, 0.35)
  lg.add(stickL, stickR)
  lg.visible = false
  scene.add(lg)
  lightsticksGroup = lg

  const pg = new THREE.Group()
  const propMesh = new THREE.Mesh(new THREE.OctahedronGeometry(0.14, 0), new THREE.MeshToonMaterial({ color: 0xfde68a }))
  pg.add(propMesh)
  pg.visible = false
  scene.add(pg)
  propGroup = pg
}

function initThree() {
  const canvas = canvasRef.value
  if (!canvas || renderer) return
  const w = canvas.clientWidth || (props.mode === 'dock' ? 320 : 640)
  const h = canvas.clientHeight || (props.mode === 'dock' ? 360 : 720)
  renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true, powerPreference: 'high-performance' })
  renderer.outputColorSpace = THREE.SRGBColorSpace
  renderer.toneMapping = THREE.NoToneMapping
  renderer.toneMappingExposure = 1.0
  renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1))
  renderer.setSize(w, h, false)
  renderer.setClearColor(0x000000, 0)

  scene = new THREE.Scene()
  camera = new THREE.PerspectiveCamera(34, w / h, 0.1, 50)
  camera.position.set(0, 0.95, 3.0)

  const hemi = new THREE.HemisphereLight(0xffffff, 0x94a3b8, 0.95)
  const key = new THREE.DirectionalLight(0xfffaf0, 0.95)
  key.position.set(2.5, 4.0, 3.5)
  const rim = new THREE.DirectionalLight(0x7dd3fc, 0.65)
  rim.position.set(-3.0, 2.0, -2.5)
  scene.add(hemi, key, rim)

  buildSparkles()
  buildLightsticksAndProp()
  loadVrmModel(props.vrmUrl || '')

  lastTime = performance.now()
  const loop = (now: number) => {
    const dt = Math.min(0.05, Math.max(0.001, (now - lastTime) * 0.001))
    lastTime = now
    const t = now * 0.001
    const cheering = t < cheerUntil
    const petting = t < petUntil
    const hasProp = t < propUntil

    if (lightsticksGroup) {
      lightsticksGroup.visible = Boolean(props.singing)
      if (lightsticksGroup.visible) {
        const beat = props.beatEnergy ?? 0.3
        lightsticksGroup.children[0].rotation.z = 0.35 + Math.sin(t * 7.5) * (0.25 + beat * 0.4)
        lightsticksGroup.children[1].rotation.z = -0.35 - Math.sin(t * 7.5) * (0.25 + beat * 0.4)
      }
    }
    if (propGroup) {
      propGroup.visible = hasProp
      if (hasProp) {
        const p = 1 - Math.min(1, (propUntil - t) / 2.6)
        propGroup.position.set(Math.sin(p * Math.PI) * 0.45, 0.55 + Math.sin(p * Math.PI) * 0.55, 0.65 - p * 0.3)
        propGroup.rotation.y = t * 4.0
      }
    }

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
          if ((props.lipSyncLevel || 0) > 0.04) {
            currentVrm.expressionManager.setValue('aa', Math.min(1, (props.lipSyncLevel || 0) * 1.4))
          } else {
            currentVrm.expressionManager.setValue('aa', 0)
          }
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
watch(() => props.cameraPreset, (p) => {
  applyCameraPreset(p || 'full')
})
watch(() => props.cheerSignal, () => {
  cheerUntil = performance.now() * 0.001 + 2.8
})
watch(() => props.petSignal, () => {
  petUntil = performance.now() * 0.001 + 2.4
})
watch(() => props.propSignal, () => {
  propUntil = performance.now() * 0.001 + 2.6
  petUntil = performance.now() * 0.001 + 2.4
  if (props.bubbleText) {
    activeBubble.value = props.bubbleText
    if (bubbleTimer) window.clearTimeout(bubbleTimer)
    bubbleTimer = window.setTimeout(() => { activeBubble.value = '' }, 2800)
  }
})

onMounted(() => {
  initThree()
  ;(window as any).__triggerMascotReaction = (kind: 'cheer' | 'pet' | 'sing') => {
    const now = performance.now() * 0.001
    if (kind === 'cheer') cheerUntil = now + 3.2
    else if (kind === 'pet') petUntil = now + 3.0
  }
  ;(window as any).__triggerMascotProp = (kind: string, text: string) => {
    const now = performance.now() * 0.001
    propUntil = now + 3.0
    petUntil = now + 2.6
    activeBubble.value = text || `收到投喂 ${kind}！`
    if (bubbleTimer) window.clearTimeout(bubbleTimer)
    bubbleTimer = window.setTimeout(() => { activeBubble.value = '' }, 3200)
  }
  ;(window as any).__setMascotCamera = (preset: 'full' | 'bust' | 'peek') => {
    applyCameraPreset(preset)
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
    <transition name="pop">
      <div v-if="activeBubble" class="mascot-comic-bubble liquid-glass">
        {{ activeBubble }}
      </div>
    </transition>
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
.mascot-comic-bubble {
  position: absolute;
  top: 12%;
  left: 50%;
  transform: translateX(-50%);
  padding: 10px 18px;
  border-radius: 999px;
  color: #fff;
  font-size: 16px;
  font-weight: 900;
  white-space: nowrap;
  z-index: 50;
  border: 1.5px solid #fde68a;
  box-shadow: 0 10px 28px rgba(0, 0, 0, 0.45);
}
</style>
