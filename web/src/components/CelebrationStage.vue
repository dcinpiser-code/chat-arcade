<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import * as THREE from 'three'
import AnimeIcon from './AnimeIcon.vue'
import {
  createGodRayCone,
  createMagicCircleTexture,
  createSpiralRibbonMesh,
  createStarFlareTexture,
  createToonMaterial,
  disposeScene,
  loadArtTexture,
  withInkOutline,
} from '../vfx/toonEngine'

const props = defineProps<{
  celebration: any
  listLimit?: number
  hasStickers?: boolean
  stickerBase?: string
  stickers?: string[]
  animOn?: boolean
}>()

const stageMode = computed(() => props.celebration?.stage_mode || 'tree')
const limit = computed(() => Math.max(3, Math.min(20, Number(props.listLimit || 8))))
const is3DMode = computed(() => ['cake', 'giftbox', 'snowman', 'tree'].includes(stageMode.value))

const glRef = ref<HTMLCanvasElement | null>(null)
const giftRevealRef = ref<HTMLElement | null>(null)

let renderer: THREE.WebGLRenderer | null = null
let scene: THREE.Scene | null = null
let camera: THREE.PerspectiveCamera | null = null
let stageGroup: THREE.Group | null = null
let rafId = 0
let tickFn: ((t: number) => void) | null = null

function init3D() {
  const c = glRef.value
  if (!c || renderer) return
  renderer = new THREE.WebGLRenderer({ canvas: c, alpha: true, antialias: true, powerPreference: 'high-performance' })
  renderer.outputColorSpace = THREE.SRGBColorSpace
  renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1))
  renderer.setSize(680, 460, false)
  renderer.setClearColor(0x000000, 0)
  scene = new THREE.Scene()
  camera = new THREE.PerspectiveCamera(38, 680 / 460, 0.1, 100)
  camera.position.set(0, 1.1, 6.4)
  camera.lookAt(0, 0.15, 0)

  const amb = new THREE.AmbientLight(0xfff5ff, 1.45)
  const key = new THREE.DirectionalLight(0xfffbeb, 1.85)
  key.position.set(3, 6, 5)
  scene.add(amb, key)
}

function makeArtPlane(url: string, w: number, h: number): THREE.Mesh {
  return new THREE.Mesh(
    new THREE.PlaneGeometry(w, h),
    new THREE.MeshBasicMaterial({ map: loadArtTexture(url), transparent: true, side: THREE.DoubleSide, depthWrite: false }),
  )
}

function rebuild3D() {
  if (!is3DMode.value) return
  init3D()
  if (!scene || !camera) return
  if (stageGroup) {
    scene.remove(stageGroup)
    disposeScene(stageGroup)
    stageGroup = null
  }
  const g = new THREE.Group()
  scene.add(g)
  stageGroup = g

  const magicGold = createMagicCircleTexture('#fde68a', '#f9a8d4')
  const magicAqua = createMagicCircleTexture('#7dd3fc', '#fde68a')
  const flareTex = createStarFlareTexture('#fde68a')
  const m = stageMode.value

  if (m === 'cake') {
    const ring = new THREE.Mesh(
      new THREE.PlaneGeometry(4.4, 4.4),
      new THREE.MeshBasicMaterial({ map: magicGold, transparent: true, opacity: 0.78, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide }),
    )
    ring.rotation.x = -Math.PI / 2
    ring.position.y = -1.35
    const hero = makeArtPlane('/assets/art/cake_hero.png', 2.65, 3.45)
    hero.position.y = 0.15
    const helix = createSpiralRibbonMesh(0xfde68a, 1.65, 2.8, 2.0)
    g.add(ring, hero, helix)

    // Up to 36 Dynamic 3D Candles mapped onto the 3 tiers in front of the cake
    const candles: any[] = props.celebration?.cake?.candles || []
    const blown = Boolean(props.celebration?.cake?.blown_out)
    const flames: THREE.Mesh[] = []
    const n = Math.min(36, candles.length)
    const tiers = [
      { cap: 10, w: 0.95, y: 1.05, z: 0.25 },
      { cap: 12, w: 1.45, y: 0.42, z: 0.3 },
      { cap: 14, w: 1.95, y: -0.25, z: 0.35 },
    ]
    let idx = 0
    for (let ti = 0; ti < tiers.length && idx < n; ti++) {
      const tr = tiers[ti]
      const take = Math.min(tr.cap, n - idx)
      for (let i = 0; i < take; i++) {
        const frac = take === 1 ? 0.5 : i / (take - 1)
        const cx = (frac - 0.5) * tr.w
        const stick = withInkOutline(new THREE.Mesh(new THREE.CylinderGeometry(0.032, 0.032, 0.26, 8), createToonMaterial(i % 2 === 0 ? 0x7dd3fc : 0xf9a8d4, 0x1e293b, 0.2)))
        stick.position.set(cx, tr.y, tr.z)
        g.add(stick)
        if (!blown) {
          const fl = new THREE.Mesh(new THREE.ConeGeometry(0.048, 0.15, 8), new THREE.MeshBasicMaterial({ color: 0xfde047 }))
          fl.position.set(cx, tr.y + 0.21, tr.z)
          g.add(fl)
          flames.push(fl)
        }
        idx++
      }
    }

    tickFn = (t) => {
      ring.rotation.z = t * 0.45
      helix.rotation.y = t * 0.8
      hero.rotation.y = Math.sin(t * 0.9) * 0.12
      flames.forEach((f, i) => {
        f.scale.set(1, 1 + Math.sin(t * 10 + i * 1.7) * 0.2, 1)
      })
    }
  } else if (m === 'giftbox') {
    const ring = new THREE.Mesh(
      new THREE.PlaneGeometry(4.4, 4.4),
      new THREE.MeshBasicMaterial({ map: magicGold, transparent: true, opacity: 0.82, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide }),
    )
    ring.rotation.x = -Math.PI / 2
    ring.position.y = -1.25
    const hero = makeArtPlane('/assets/art/giftbox_hero.png', 2.8, 2.9)
    hero.position.y = 0.15
    g.add(ring, hero)

    const opened = Boolean(props.celebration?.giftbox?.last_reveal)
    const helix = createSpiralRibbonMesh(0xfde68a, 1.65, 2.6, 2.2)
    g.add(helix)
    if (opened) {
      const ray = createGodRayCone(0xfde68a, 0.65, 1.4, 3.2)
      ray.position.y = 0.4
      const gem = withInkOutline(new THREE.Mesh(new THREE.OctahedronGeometry(0.38), createToonMaterial(0xfde047, 0xf59e0b, 0.65)))
      gem.position.y = 1.25
      g.add(ray, gem)
    }
    tickFn = (t) => {
      ring.rotation.z = t * 0.55
      helix.rotation.y = t * 1.2
      hero.rotation.y = Math.sin(t * 0.9) * 0.14
      hero.position.y = 0.15 + Math.sin(t * 2.4) * 0.07
    }
  } else if (m === 'snowman') {
    const disc = new THREE.Mesh(
      new THREE.PlaneGeometry(4.2, 4.2),
      new THREE.MeshBasicMaterial({ map: magicAqua, transparent: true, opacity: 0.78, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide }),
    )
    disc.rotation.x = -Math.PI / 2
    disc.position.y = -1.35
    const hero = makeArtPlane('/assets/art/snowman_hero.png', 2.5, 3.1)
    hero.position.y = 0.15
    const helix = createSpiralRibbonMesh(0x7dd3fc, 1.6, 2.6, 2.0)
    g.add(disc, hero, helix)
    tickFn = (t) => {
      disc.rotation.z = t * 0.45
      helix.rotation.y = -t * 1.0
      hero.rotation.z = Math.sin(t * 1.8) * 0.05
      hero.position.y = 0.15 + Math.sin(t * 2.2) * 0.07
    }
  } else if (m === 'tree') {
    const ring = new THREE.Mesh(
      new THREE.PlaneGeometry(4.3, 4.3),
      new THREE.MeshBasicMaterial({ map: magicGold, transparent: true, opacity: 0.78, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide }),
    )
    ring.rotation.x = -Math.PI / 2
    ring.position.y = -1.35
    const hero = makeArtPlane('/assets/art/tree_hero.png', 2.9, 3.2)
    hero.position.y = 0.15
    const helix = createSpiralRibbonMesh(0xfde68a, 1.55, 2.8, 2.5)
    const flare = new THREE.Sprite(new THREE.SpriteMaterial({ map: flareTex, blending: THREE.AdditiveBlending, transparent: true, opacity: 0.85 }))
    flare.position.set(0, 1.55, 0.2)
    flare.scale.set(1.6, 1.6, 1)
    g.add(ring, hero, helix, flare)

    const ornaments: any[] = props.celebration?.tree?.ornaments || []
    ornaments.slice(-18).forEach((_, i) => {
      const a = i * 2.1
      const y = -0.5 + (i / 18) * 1.6
      const r = 0.95 - (y + 0.5) * 0.42
      const orb = new THREE.Mesh(new THREE.SphereGeometry(0.085, 12, 12), createToonMaterial([0xf472b6, 0x7dd3fc, 0xfde047][i % 3], 0xffffff, 0.45))
      orb.position.set(Math.cos(a) * r, y, Math.sin(a) * r + 0.3)
      g.add(orb)
    })

    tickFn = (t) => {
      ring.rotation.z = t * 0.4
      helix.rotation.y = t * 1.1
      hero.rotation.y = Math.sin(t * 0.8) * 0.1
    }
  }

  if (!rafId) {
    const start = performance.now()
    const loop = (now: number) => {
      if (!is3DMode.value) { rafId = 0; return }
      if (tickFn) tickFn((now - start) * 0.001)
      if (renderer && scene && camera) renderer.render(scene, camera)
      rafId = requestAnimationFrame(loop)
    }
    rafId = requestAnimationFrame(loop)
  }
}

watch(
  () => [stageMode.value, props.celebration?.cake?.candles?.length, props.celebration?.cake?.blown_out, props.celebration?.giftbox?.last_reveal?.id, props.celebration?.snowman?.stage, props.celebration?.tree?.ornaments?.length],
  () => rebuild3D(),
)

onMounted(() => rebuild3D())
onUnmounted(() => {
  if (rafId) cancelAnimationFrame(rafId)
  if (scene && stageGroup) disposeScene(stageGroup)
  if (renderer) renderer.dispose()
})
</script>

<template>
  <div v-if="is3DMode" class="stage-3d-transparent">
    <div class="ov-head" style="justify-content:center;">
      <span class="anime-pill">
        <AnimeIcon :name="stageMode" :size="17" />
        <template v-if="stageMode === 'cake'">{{ celebration?.cake?.title || '星光生日蛋糕' }} · {{ celebration?.cake?.candles?.length || 0 }} 根蜡烛</template>
        <template v-else-if="stageMode === 'giftbox'">{{ celebration?.giftbox?.title || '冬日神秘盲盒' }}</template>
        <template v-else-if="stageMode === 'snowman'">{{ celebration?.snowman?.title || '全员合力堆雪人' }} ({{ celebration?.snowman?.progress || 0 }}/{{ celebration?.snowman?.target || 20 }})</template>
        <template v-else>{{ celebration?.tree?.title || '星光许愿树' }} ({{ celebration?.tree?.ornaments?.length || 0 }}/{{ celebration?.tree?.target || 12 }})</template>
      </span>
    </div>

    <canvas ref="glRef" class="stage-3d-canvas" />

    <div v-if="stageMode === 'cake' && celebration?.cake?.blown_out" class="anime-ssr-card" style="margin-top:4px;">
      <div style="font-size:19px; font-weight:900; color:#fde68a;"><AnimeIcon name="sparkle" :size="16" /> {{ celebration.cake.host_wish }}</div>
    </div>
    <div v-else-if="stageMode === 'giftbox' && celebration?.giftbox?.last_reveal" ref="giftRevealRef" class="anime-ssr-card" style="margin-top:4px;">
      <div style="font-size:12px; letter-spacing:1.5px; color:#fde68a; font-weight:800;">SSR REVEAL</div>
      <div style="font-size:20px; font-weight:900; color:#fff;">{{ celebration.giftbox.last_reveal.text }}</div>
    </div>
    <div class="stage-hint-pill">
      <template v-if="stageMode === 'cake'">{{ celebration?.cake?.blown_out ? '愿望已许下！愿岁岁年年常伴彼此' : '发「生日快乐 / 点灯」点亮你的专属蜡烛！' }}</template>
      <template v-else-if="stageMode === 'giftbox'">{{ celebration?.giftbox?.last_reveal ? '盲盒已开启！' : '等待主播拆开神秘盲盒…' }}</template>
      <template v-else-if="stageMode === 'snowman'">{{ celebration?.snowman?.last_action || '发「滚雪球 / 戴围巾 / 戴帽子」一起堆雪人！' }}</template>
      <template v-else>发「挂愿望 内容」即可挂上专属星光球</template>
    </div>
  </div>

  <div v-else class="anime-card" style="text-align:center;">
    <template v-if="stageMode === 'wishes'">
      <div class="ov-head" style="justify-content:center;">
        <span class="anime-pill"><AnimeIcon name="heart" :size="17" /> 万众祝福星河墙 ({{ celebration?.wishes?.length || 0 }})</span>
      </div>
      <div class="ov-queue" style="text-align:left;">
        <div v-for="w in (celebration?.wishes || []).slice(-limit).reverse()" :key="w.id" class="ov-qrow" style="white-space:pre-wrap; word-break:break-word;">
          <strong>{{ w.user }}</strong>：{{ w.text }}
        </div>
      </div>
    </template>

    <template v-else-if="stageMode === 'certificate'">
      <div style="padding:20px; border:2px solid #f3d08b; border-radius:16px; background:rgba(15,24,46,0.92);">
        <div style="font-size:13px; color:#f3d08b; letter-spacing:2px; font-weight:800;"><AnimeIcon name="crown" :size="15" /> 荣誉纪念奖状 <AnimeIcon name="crown" :size="15" /></div>
        <div style="font-size:24px; font-weight:900; margin:8px 0; color:#9be4ff;">{{ celebration?.certificate?.recipient }}</div>
        <div style="font-size:15px; font-weight:800; color:#fde68a; margin-bottom:8px;">荣获「{{ celebration?.certificate?.award_title }}」</div>
        <div style="font-size:13.5px; opacity:0.92; line-height:1.6; white-space:pre-wrap;">{{ celebration?.certificate?.message }}</div>
        <div style="font-size:11px; opacity:0.65; margin-top:10px;">{{ celebration?.certificate?.issuer }} · {{ celebration?.certificate?.date_str }}</div>
      </div>
    </template>

    <div v-else-if="stageMode === 'floral'">
      <iframe src="/games/floral/index.html?obs=1" style="width:min(92vw, 760px); aspect-ratio:760 / 620; max-height:80vh; border:0; background:transparent;" allowtransparency="true" />
    </div>
  </div>
</template>

<style scoped>
.stage-3d-transparent { width: min(92vw, 680px); display: flex; flex-direction: column; align-items: center; text-align: center; background: transparent; }
.stage-3d-canvas { width: min(90vw, 680px); height: auto; aspect-ratio: 680 / 460; pointer-events: none; }
.stage-hint-pill {
  margin-top: 6px; padding: 6px 16px; border-radius: 999px; background: rgba(12, 18, 38, 0.72);
  border: 1px solid rgba(155, 228, 255, 0.35); color: #e2e8f0; font-size: 14px; font-weight: 700; backdrop-filter: blur(8px);
}
</style>
