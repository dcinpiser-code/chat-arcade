<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import * as THREE from 'three'
import gsap from 'gsap'
import confetti from 'canvas-confetti'
import lottie, { type AnimationItem } from 'lottie-web'
import type { GiftTrigger } from '../api'
import { state } from '../api'
import AnimeIcon from './AnimeIcon.vue'
import RollingNumber from './RollingNumber.vue'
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
import { playVfxFanfare } from '../vfx/vfxAudio'

const props = defineProps<{
  trigger: GiftTrigger | null
  animOn?: boolean
  quietMode?: boolean
  soundVolume?: number
  renderTier?: string
}>()

const glCanvasRef = ref<HTMLCanvasElement | null>(null)
const fx2dCanvasRef = ref<HTMLCanvasElement | null>(null)
const lottieRef = ref<HTMLElement | null>(null)
const nameplateRef = ref<HTMLElement | null>(null)
const comboNumRef = ref<HTMLElement | null>(null)
const avatarFailed = ref(false)
let lottieAnim: AnimationItem | null = null

function normalizeEffect(eff?: string): string {
  const map: Record<string, string> = {
    confetti: 'gacha_ssr',
    sakura: 'sakura_storm',
    bubble: 'royal_captain',
    spotlight: 'sc_spotlight',
    banner: 'combo_toast',
  }
  return map[eff || ''] || eff || 'gacha_ssr'
}

const activeEffect = computed(() => normalizeEffect(props.trigger?.effect))
const displayMode = computed(() => {
  if (props.trigger?.display_mode) return props.trigger.display_mode
  if (activeEffect.value === 'combo_toast') return 'corner_combo'
  return 'fullscreen'
})

const guardTierLabel = computed(() => {
  const gl = props.trigger?.guard_level
  if (gl === 1 || activeEffect.value === 'royal_governor') return 'SUPREME GOVERNOR · 总督登舰'
  if (gl === 2 || activeEffect.value === 'royal_admiral') return 'STARFLEET ADMIRAL · 提督登舰'
  return 'CAPTAIN ABOARD · 舰长登舰'
})

const isGuardPass = computed(() =>
  ['royal_governor', 'royal_admiral', 'royal_captain'].includes(activeEffect.value),
)

const guardEmoteUrl = computed(() => {
  const pack = state.theme_pack || {}
  const em = pack.emote_map || {}
  const eff = activeEffect.value
  let fname = ''
  if (eff === 'royal_governor') fname = em.boss || em.arrive || em.clap
  else if (eff === 'royal_admiral') fname = em.cool || em.love || em.clap
  else if (eff === 'royal_captain') fname = em.heart || em.love || em.clap
  else if (eff === 'sc_spotlight') fname = em.cool || em.spark || em.love
  else if (eff === 'gacha_ssr') fname = em.scream || em.arrive || em.spark
  else if (eff === 'combo_toast') fname = em.laugh || em.nice || em.clap
  else fname = em.clap || em.love
  return fname && pack.emotes_base_url ? `${pack.emotes_base_url}/${fname}` : ''
})

const featuredCard = computed(() => {
  const cards = state.theme_pack?.cards || []
  if (!cards.length) return null
  const eff = activeEffect.value
  let idx = 0
  for (let i = 0; i < eff.length; i++) idx = (idx * 31 + eff.charCodeAt(i)) % cards.length
  return cards[idx] || cards[0]
})

const tierBadge = computed(() => {
  const map: Record<string, string> = {
    royal_governor: '★ SUPREME GOVERNOR · 总督君临 ★',
    royal_admiral: '★ STARFLEET ADMIRAL · 提督降临 ★',
    royal_captain: '★ CAPTAIN ABOARD · 舰长登舰 ★',
    space_ark: '★ STAR CRUISER · 星际巡航 ★',
    sky_castle: '★ SKY CASTLE · 幻梦星城 ★',
    love_balloons: '★ LOVE BALLOONS · 心动告白 ★',
    gacha_ssr: '★ SSR GOLDEN WISH · 金色传说 ★',
    magic_circle: '★ ARCANE WISH · 星象祈愿 ★',
  }
  return map[activeEffect.value] || '★ EXCLUSIVE GIFT · 专属祈愿 ★'
})

function createHolyPillarShader(colorHex: number): THREE.Mesh {
  const mat = new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide,
    uniforms: { uTime: { value: 0 }, uColor: { value: new THREE.Color(colorHex) } },
    vertexShader: `varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0); }`,
    fragmentShader: `
      uniform float uTime; uniform vec3 uColor; varying vec2 vUv;
      void main(){
        float radial = 1.0 - abs(vUv.x - 0.5) * 2.0;
        float streak = 0.65 + 0.35 * sin(vUv.x * 28.0 + uTime * 5.0);
        float fade = smoothstep(0.0, 0.25, vUv.y) * smoothstep(1.0, 0.15, vUv.y);
        gl_FragColor = vec4(uColor, pow(radial, 2.0) * streak * fade * 0.42);
      }
    `,
  })
  const m = new THREE.Mesh(new THREE.CylinderGeometry(0.9, 1.5, 6.2, 24, 1, true), mat)
  m.userData.shaderMat = mat
  return m
}

function createSlashArcShader(colorHex: number): THREE.Mesh {
  const mat = new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide,
    uniforms: { uTime: { value: 0 }, uColor: { value: new THREE.Color(colorHex) } },
    vertexShader: `varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0); }`,
    fragmentShader: `
      uniform float uTime; uniform vec3 uColor; varying vec2 vUv;
      void main(){
        float arc = smoothstep(0.45, 0.0, abs(vUv.y - 0.5));
        float sweep = smoothstep(0.0, 0.4, vUv.x) * smoothstep(1.0, 0.6, vUv.x);
        gl_FragColor = vec4(uColor, arc * sweep * 0.75);
      }
    `,
  })
  const m = new THREE.Mesh(new THREE.TorusGeometry(2.3, 0.18, 8, 48, Math.PI * 1.15), mat)
  m.rotation.set(0.35, 0.2, -0.45)
  m.userData.shaderMat = mat
  return m
}

function createPainterlyShards(colorHex: number): THREE.Group {
  const grp = new THREE.Group()
  const mat = createToonMaterial(colorHex, 0x1e1b4b, 0.45)
  for (let i = 0; i < 18; i++) {
    const shard = new THREE.Mesh(new THREE.OctahedronGeometry(0.16 + (i % 3) * 0.06, 0), mat)
    const a = (i / 18) * Math.PI * 2
    const r = 1.6 + (i % 4) * 0.45
    shard.position.set(0, 0, 0)
    gsap.to(shard.position, {
      x: Math.cos(a) * r,
      y: Math.sin(a) * r * 0.7 + (i % 2 === 0 ? 0.35 : -0.2),
      z: ((i % 5) - 2) * 0.35,
      duration: 0.75,
      ease: 'power3.out',
    })
    grp.add(shard)
  }
  return grp
}

function createVortexShaderMesh(colorHex: number, radius = 2.4): THREE.Mesh {
  const mat = new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide,
    uniforms: {
      uTime: { value: 0 },
      uColor: { value: new THREE.Color(colorHex) },
    },
    vertexShader: `
      varying vec2 vUv;
      void main() {
        vUv = uv;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }
    `,
    fragmentShader: `
      uniform float uTime;
      uniform vec3 uColor;
      varying vec2 vUv;
      void main() {
        vec2 p = vUv - 0.5;
        float r = length(p) * 2.0;
        float a = atan(p.y, p.x);
        float ring = smoothstep(0.18, 0.0, abs(r - fract(uTime * 0.45)));
        float spiral = 0.5 + 0.5 * sin(a * 6.0 - r * 12.0 + uTime * 4.5);
        float mask = smoothstep(1.0, 0.2, r) * smoothstep(0.05, 0.25, r);
        float alpha = (ring * 0.7 + spiral * 0.35) * mask * 0.75;
        gl_FragColor = vec4(uColor, alpha);
      }
    `,
  })
  const m = new THREE.Mesh(new THREE.PlaneGeometry(radius * 2, radius * 2), mat)
  m.rotation.x = -Math.PI / 2.4
  m.userData.vortexMat = mat
  return m
}

function fireConfettiBurst(eff: string) {
  if (props.animOn === false || props.quietMode) return
  if (!['royal_governor', 'royal_admiral', 'royal_captain', 'gacha_ssr', 'sky_castle', 'sc_spotlight'].includes(eff)) return
  const colors = eff === 'royal_governor' ? ['#fde68a', '#fb7185', '#ffffff'] : ['#5cc8ff', '#fde68a', '#f472b6']
  try {
    confetti({ particleCount: 42, angle: 60, spread: 58, origin: { x: 0.08, y: 0.68 }, colors, disableForReducedMotion: true })
    confetti({ particleCount: 42, angle: 120, spread: 58, origin: { x: 0.92, y: 0.68 }, colors, disableForReducedMotion: true })
  } catch {}
}

function syncLottie(trig: GiftTrigger) {
  if (lottieAnim) {
    lottieAnim.destroy()
    lottieAnim = null
  }
  if (trig.media_file?.endsWith('.json') && lottieRef.value) {
    try {
      lottieAnim = lottie.loadAnimation({
        container: lottieRef.value,
        renderer: 'svg',
        loop: false,
        autoplay: true,
        path: `/media/${trig.media_file}`,
      })
    } catch {}
  }
}
const scTier = computed(() => {
  const p = Number(props.trigger?.price_cny || 0)
  if (p >= 500) return { cls: 'sc-crimson', label: 'UR 至尊醒目留言', color: 0xf43f5e }
  if (p >= 100) return { cls: 'sc-gold', label: 'SSR 璀璨醒目留言', color: 0xfbbf24 }
  if (p >= 50) return { cls: 'sc-pink', label: 'SR 心动醒目留言', color: 0xf472b6 }
  return { cls: 'sc-blue', label: '醒目留言 SC', color: 0x38bdf8 }
})

let renderer: THREE.WebGLRenderer | null = null
let scene: THREE.Scene | null = null
let camera: THREE.PerspectiveCamera | null = null
let activeGroup: THREE.Group | null = null
let animRaf = 0
let startTime = 0
let updateTickFn: ((t: number) => void) | null = null

interface FxParticle {
  x: number; y: number; vx: number; vy: number
  size: number; rot: number; vrot: number
  color: string; kind: 'petal' | 'star' | 'meteor' | 'bubble' | 'fw'
  life: number; maxLife: number
}
const fxParticles: FxParticle[] = []
let speedlineAlpha = 0

function initRenderer() {
  const canvas = glCanvasRef.value
  if (!canvas || renderer) return
  renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true, powerPreference: 'high-performance' })
  renderer.outputColorSpace = THREE.SRGBColorSpace
  renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1))
  renderer.setSize(window.innerWidth || 1920, window.innerHeight || 1080, false)
  renderer.setClearColor(0x000000, 0)

  scene = new THREE.Scene()
  camera = new THREE.PerspectiveCamera(42, (window.innerWidth || 1920) / (window.innerHeight || 1080), 0.1, 100)
  camera.position.set(0, 0.3, 8.2)

  const amb = new THREE.AmbientLight(0xfff5ff, 1.4)
  const dir = new THREE.DirectionalLight(0xfffbeb, 1.85)
  dir.position.set(3.5, 6, 5)
  const rim = new THREE.DirectionalLight(0x7dd3fc, 0.9)
  rim.position.set(-4, -2, -3)
  scene.add(amb, dir, rim)
}

function makeArtPlane(url: string, w: number, h: number): THREE.Mesh {
  const tex = loadArtTexture(url)
  return new THREE.Mesh(
    new THREE.PlaneGeometry(w, h),
    new THREE.MeshBasicMaterial({ map: tex, transparent: true, side: THREE.DoubleSide, depthWrite: false }),
  )
}

function spawnFireworkBurst(cx: number, cy: number, color: string) {
  const spokes = 28
  for (let i = 0; i < spokes; i++) {
    const a = (i / spokes) * Math.PI * 2
    const spd = 3.2 + (i % 3) * 1.4
    fxParticles.push({
      x: cx, y: cy, vx: Math.cos(a) * spd, vy: Math.sin(a) * spd,
      size: 5 + (i % 2) * 3, rot: a, vrot: 0,
      color, kind: 'fw', life: 0, maxLife: 68,
    })
  }
}

function spawn2DBurst(eff: string, W: number, H: number) {
  fxParticles.length = 0
  speedlineAlpha = ['royal_governor', 'royal_admiral', 'gacha_ssr', 'space_ark'].includes(eff) ? 0.9 : 0

  if (eff === 'sky_castle' || eff === 'royal_governor') {
    spawnFireworkBurst(W * 0.25, H * 0.25, '#fde68a')
    spawnFireworkBurst(W * 0.76, H * 0.22, '#f9a8d4')
    spawnFireworkBurst(W * 0.52, H * 0.16, '#7dd3fc')
  }

  const count = eff === 'combo_toast' ? 20 : 85
  for (let i = 0; i < count; i++) {
    if (eff === 'love_balloons' || eff === 'sakura_storm') {
      fxParticles.push({
        x: Math.random() * W, y: -20 - Math.random() * H * 0.4,
        vx: 1.4 + Math.random() * 2.2, vy: 1.8 + Math.random() * 2.6,
        size: 10 + Math.random() * 10, rot: Math.random() * Math.PI * 2, vrot: (Math.random() - 0.5) * 0.08,
        color: i % 2 === 0 ? '#ff9ec7' : '#ffe4f2', kind: 'petal', life: 0, maxLife: 240,
      })
    } else if (eff === 'royal_captain') {
      fxParticles.push({
        x: Math.random() * W, y: H + Math.random() * 120,
        vx: (Math.random() - 0.5) * 1.2, vy: -2.4 - Math.random() * 3.0,
        size: 8 + Math.random() * 14, rot: 0, vrot: 0,
        color: i % 2 === 0 ? '#7dd3fc' : '#fde68a', kind: 'bubble', life: 0, maxLife: 220,
      })
    } else if (eff === 'royal_governor' || eff === 'royal_admiral') {
      fxParticles.push({
        x: Math.random() * W * 1.2, y: -40 - Math.random() * H * 0.4,
        vx: -5 - Math.random() * 4, vy: 6 + Math.random() * 4.5,
        size: 4 + Math.random() * 4, rot: 0, vrot: 0,
        color: eff === 'royal_governor' ? (i % 2 === 0 ? '#fde68a' : '#fb7185') : '#c4b5fd',
        kind: 'meteor', life: 0, maxLife: 180,
      })
    } else {
      const ang = Math.random() * Math.PI * 2
      const spd = 2.5 + Math.random() * 8
      fxParticles.push({
        x: W * 0.5, y: H * 0.36, vx: Math.cos(ang) * spd, vy: Math.sin(ang) * spd - 1.5,
        size: 6 + Math.random() * 9, rot: Math.random() * Math.PI, vrot: (Math.random() - 0.5) * 0.12,
        color: ['#fde68a', '#7dd3fc', '#f472b6', '#ffffff'][i % 4],
        kind: 'star', life: 0, maxLife: 150,
      })
    }
  }
}

function build3DSceneForTrigger(trig: GiftTrigger) {
  initRenderer()
  if (!scene || !camera) return
  if (activeGroup) {
    scene.remove(activeGroup)
    disposeScene(activeGroup)
    activeGroup = null
  }

  const eff = normalizeEffect(trig.effect)
  const mode = trig.display_mode || (eff === 'combo_toast' ? 'corner_combo' : 'fullscreen')
  const safeY = trig.safe_center !== false && mode === 'fullscreen' ? 0.65 : 0.15

  const g = new THREE.Group()
  g.position.set(mode === 'corner_combo' ? -3.4 : 0, mode === 'corner_combo' ? 1.5 : safeY, 0)
  scene.add(g)
  activeGroup = g

  const magicTexGold = createMagicCircleTexture('#fde68a', '#fb7185')
  const magicTexAqua = createMagicCircleTexture('#7dd3fc', '#fde68a')
  const magicTexViolet = createMagicCircleTexture('#c4b5fd', '#fde68a')
  const flareTex = createStarFlareTexture('#fde68a')

  const makeMagicPlane = (tex: THREE.Texture, size: number, rx = -Math.PI / 2.3) => {
    const m = new THREE.Mesh(
      new THREE.PlaneGeometry(size, size),
      new THREE.MeshBasicMaterial({ map: tex, transparent: true, opacity: 0.9, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide }),
    )
    m.rotation.x = rx
    return m
  }

  if (eff === 'royal_governor') {
    const ring1 = makeMagicPlane(magicTexGold, 5.4)
    ring1.position.y = -0.9
    const ring2 = makeMagicPlane(magicTexGold, 3.8, -Math.PI / 2.6)
    ring2.position.y = -0.35
    const hero = makeArtPlane('/assets/art/vfx_crown_wings.png', 3.8, 2.7)
    hero.position.y = 0.25
    const helix = createSpiralRibbonMesh(0xfde68a, 2.0, 2.6, 2.0)
    const flare = new THREE.Sprite(new THREE.SpriteMaterial({ map: flareTex, blending: THREE.AdditiveBlending, transparent: true, opacity: 0.75 }))
    flare.scale.set(4.5, 4.5, 1)
    const vortex = createVortexShaderMesh(0xfde68a, 3.0)
    vortex.position.y = -0.88
    const pillar = createHolyPillarShader(0xfde68a)
    pillar.position.y = 0.8
    const slash = createSlashArcShader(0xfb7185)
    g.add(ring1, ring2, vortex, pillar, slash, flare, hero, helix)
    if (camera) gsap.fromTo(camera.position, { z: 9.4 }, { z: 8.2, duration: 0.55, ease: 'power3.out' })
    gsap.fromTo(hero.scale, { x: 0.3, y: 0.3, z: 0.3 }, { x: 1, y: 1, z: 1, duration: 0.65, ease: 'back.out(1.7)' })
    updateTickFn = (t) => {
      ;(vortex.userData.vortexMat as THREE.ShaderMaterial).uniforms.uTime.value = t
      ;(pillar.userData.shaderMat as THREE.ShaderMaterial).uniforms.uTime.value = t
      slash.rotation.z = t * 1.1
      ring1.rotation.z = t * 0.6
      ring2.rotation.z = -t * 1.0
      helix.rotation.y = t * 1.4
      hero.rotation.y = Math.sin(t * 1.1) * 0.16
      hero.position.y = 0.25 + Math.sin(t * 2.1) * 0.08
    }
  } else if (eff === 'royal_admiral') {
    const ring = makeMagicPlane(magicTexViolet, 4.9)
    ring.position.y = -0.85
    const armillary = new THREE.Group()
    const core = withInkOutline(new THREE.Mesh(new THREE.OctahedronGeometry(0.62, 0), createToonMaterial(0xc084fc, 0x6b21a8, 0.55)))
    const r1 = withInkOutline(new THREE.Mesh(new THREE.TorusGeometry(1.18, 0.06, 12, 48), createToonMaterial(0xfde68a, 0x92400e, 0.35)))
    const r2 = withInkOutline(new THREE.Mesh(new THREE.TorusGeometry(1.48, 0.05, 12, 48), createToonMaterial(0xa78bfa, 0x4c1d95, 0.35)))
    const r3 = withInkOutline(new THREE.Mesh(new THREE.TorusGeometry(1.78, 0.04, 12, 48), createToonMaterial(0x7dd3fc, 0x0369a1, 0.35)))
    const helix = createSpiralRibbonMesh(0xc4b5fd, 1.9, 2.5, 2.2)
    const pillar = createHolyPillarShader(0xa78bfa)
    pillar.position.y = 0.6
    armillary.add(core, r1, r2, r3, helix)
    g.add(ring, pillar, armillary)
    if (camera) gsap.fromTo(camera.position, { z: 9.2 }, { z: 8.2, duration: 0.55, ease: 'power3.out' })
    gsap.fromTo(armillary.scale, { x: 0.1, y: 0.1, z: 0.1 }, { x: 1, y: 1, z: 1, duration: 0.65, ease: 'back.out(1.6)' })
    updateTickFn = (t) => {
      ring.rotation.z = t * 0.6
      core.rotation.y = t * 1.8
      helix.rotation.y = -t * 1.3
      r1.rotation.set(t * 1.1, t * 0.7, 0)
      r2.rotation.set(-t * 0.8, t * 1.2, 0.5)
      r3.rotation.set(0.7, -t * 0.9, t * 0.6)
    }
  } else if (eff === 'royal_captain') {
    const ring = makeMagicPlane(magicTexAqua, 4.6)
    ring.position.y = -0.8
    const helix = createSpiralRibbonMesh(0x7dd3fc, 1.75, 2.4, 2.0)
    const anchor = new THREE.Group()
    const shaft = withInkOutline(new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.08, 1.8, 10), createToonMaterial(0x7dd3fc, 0x0284c7, 0.35)))
    const cross = withInkOutline(new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.06, 1.1, 10), createToonMaterial(0xfde68a, 0xb45309, 0.35)))
    cross.rotation.z = Math.PI / 2
    cross.position.y = 0.45
    const hook = withInkOutline(new THREE.Mesh(new THREE.TorusGeometry(0.7, 0.09, 10, 32, Math.PI), createToonMaterial(0x38bdf8, 0x0369a1, 0.35)))
    hook.rotation.z = Math.PI
    hook.position.y = -0.25
    const topRing = withInkOutline(new THREE.Mesh(new THREE.TorusGeometry(0.24, 0.06, 10, 24), createToonMaterial(0xfde68a, 0xb45309, 0.35)))
    topRing.position.y = 1.05
    anchor.add(shaft, cross, hook, topRing)
    g.add(ring, helix, anchor)
    gsap.fromTo(anchor.scale, { x: 0.2, y: 0.2, z: 0.2 }, { x: 1, y: 1, z: 1, duration: 0.6, ease: 'back.out(1.6)' })
    updateTickFn = (t) => {
      ring.rotation.z = t * 0.8
      helix.rotation.y = t * 1.4
      anchor.rotation.y = Math.sin(t * 1.5) * 0.55
      anchor.position.y = Math.sin(t * 2.4) * 0.12
    }
  } else if (eff === 'space_ark') {
    const hero = makeArtPlane('/assets/art/vfx_star_cruiser.png', 3.4, 2.35)
    const boostRings: THREE.Mesh[] = []
    for (let i = 0; i < 4; i++) {
      const br = new THREE.Mesh(
        new THREE.TorusGeometry(0.9 + i * 0.35, 0.035, 10, 36),
        new THREE.MeshBasicMaterial({ color: i % 2 === 0 ? 0x7dd3fc : 0xf472b6, transparent: true, opacity: 0.65, blending: THREE.AdditiveBlending }),
      )
      br.position.z = -1.2 - i * 0.6
      g.add(br)
      boostRings.push(br)
    }
    g.add(hero)
    gsap.fromTo(hero.position, { x: -3.5, y: -0.9, z: -2.2 }, { x: 0.1, y: 0.25, z: 0.3, duration: 1.0, ease: 'power3.out' })
    updateTickFn = (t) => {
      hero.rotation.z = Math.sin(t * 2.2) * 0.08
      hero.position.y = 0.25 + Math.sin(t * 3.0) * 0.1
      boostRings.forEach((br, i) => {
        br.rotation.z = t * (1.2 + i * 0.3)
      })
    }
  } else if (eff === 'sky_castle') {
    const ring = makeMagicPlane(magicTexGold, 4.8)
    ring.position.y = -0.95
    const hero = makeArtPlane('/assets/art/vfx_sky_castle.png', 3.1, 3.3)
    hero.position.y = 0.3
    const helix = createSpiralRibbonMesh(0xfde68a, 1.85, 3.0, 2.2)
    g.add(ring, hero, helix)
    gsap.fromTo(hero.position, { y: -1.8 }, { y: 0.3, duration: 0.95, ease: 'power3.out' })
    updateTickFn = (t) => {
      ring.rotation.z = t * 0.5
      helix.rotation.y = t * 1.1
      hero.position.y = 0.3 + Math.sin(t * 1.8) * 0.08
    }
  } else if (eff === 'love_balloons') {
    const ring = makeMagicPlane(magicTexGold, 4.2)
    ring.position.y = -1.0
    const hero = makeArtPlane('/assets/art/vfx_love_balloons.png', 2.7, 3.5)
    hero.position.y = 0.2
    const helix = createSpiralRibbonMesh(0xf9a8d4, 1.75, 2.8, 2.0)
    g.add(ring, hero, helix)
    gsap.fromTo(hero.position, { y: -1.6 }, { y: 0.2, duration: 0.85, ease: 'power2.out' })
    updateTickFn = (t) => {
      ring.rotation.z = t * 0.5
      helix.rotation.y = -t * 1.1
      hero.rotation.z = Math.sin(t * 1.6) * 0.06
      hero.position.y = 0.2 + Math.sin(t * 2.1) * 0.1
    }
  } else if (eff === 'magic_circle') {
    const r1 = makeMagicPlane(magicTexAqua, 4.8)
    r1.position.y = -0.8
    const r2 = makeMagicPlane(magicTexGold, 3.3)
    r2.position.y = 0.1
    const r3 = makeMagicPlane(magicTexViolet, 2.0)
    r3.position.y = 0.95
    const pillar = createGodRayCone(0x7dd3fc, 0.75, 1.45, 3.6)
    const crystal = withInkOutline(new THREE.Mesh(new THREE.OctahedronGeometry(0.55), createToonMaterial(0x7dd3fc, 0x0284c7, 0.55)))
    crystal.position.y = 0.15
    g.add(r1, r2, r3, pillar, crystal)
    updateTickFn = (t) => {
      r1.rotation.z = t * 0.6
      r2.rotation.z = -t * 0.9
      r3.rotation.z = t * 1.3
      crystal.rotation.y = t * 1.5
      crystal.position.y = 0.15 + Math.sin(t * 2.5) * 0.12
    }
  } else if (eff === 'combo_toast') {
    const gem = withInkOutline(new THREE.Mesh(new THREE.OctahedronGeometry(0.52), createToonMaterial(0xff6ea5, 0xbe185d, 0.5)))
    g.add(gem)
    updateTickFn = (t) => {
      gem.rotation.y = t * 2.8
    }
  } else {
    const ring = makeMagicPlane(eff === 'sc_spotlight' ? magicTexGold : magicTexAqua, 4.4)
    ring.position.y = -0.65
    const starColor = eff === 'sc_spotlight' ? scTier.value.color : 0xfde68a
    const mainGem = withInkOutline(new THREE.Mesh(new THREE.OctahedronGeometry(0.72), createToonMaterial(starColor, 0x92400e, 0.45)))
    const flare = new THREE.Sprite(new THREE.SpriteMaterial({ map: flareTex, blending: THREE.AdditiveBlending, transparent: true, opacity: 0.9 }))
    flare.scale.set(4.2, 4.2, 1)
    const helix = createSpiralRibbonMesh(starColor, 1.65, 2.2, 2.0)
    const shards = createPainterlyShards(starColor)
    const slash = createSlashArcShader(0xfde68a)
    g.add(ring, mainGem, flare, helix, shards, slash)
    const satellites: THREE.Mesh[] = []
    for (let i = 0; i < 8; i++) {
      const sat = withInkOutline(new THREE.Mesh(new THREE.OctahedronGeometry(0.18), createToonMaterial(i % 2 === 0 ? 0x7dd3fc : 0xf9a8d4, 0x4c1d95, 0.4)))
      g.add(sat)
      satellites.push(sat)
    }
    gsap.fromTo(mainGem.scale, { x: 0.1, y: 0.1, z: 0.1 }, { x: 1, y: 1, z: 1, duration: 0.55, ease: 'back.out(1.8)' })
    updateTickFn = (t) => {
      ring.rotation.z = t * 0.7
      helix.rotation.y = -t * 1.3
      mainGem.rotation.y = t * 1.4
      satellites.forEach((s, i) => {
        const a = t * 1.5 + (i / 8) * Math.PI * 2
        s.position.set(Math.cos(a) * 1.75, Math.sin(t * 2 + i) * 0.35, Math.sin(a) * 1.75)
        s.rotation.y = t * 2
      })
    }
  }

  startTime = performance.now()
  fireConfettiBurst(eff)
  syncLottie(trig)
  const fxCanvas = fx2dCanvasRef.value
  if (fxCanvas) {
    fxCanvas.width = window.innerWidth || 1920
    fxCanvas.height = window.innerHeight || 1080
    spawn2DBurst(eff, fxCanvas.width, fxCanvas.height)
  }

  if (!animRaf) {
    const loop = (now: number) => {
      if (!props.trigger) {
        animRaf = 0
        return
      }
      const t = (now - startTime) * 0.001
      if (updateTickFn) updateTickFn(t)
      if (renderer && scene && camera) renderer.render(scene, camera)
      render2DFx()
      animRaf = requestAnimationFrame(loop)
    }
    animRaf = requestAnimationFrame(loop)
  }
}

function drawFourPointStar(ctx: CanvasRenderingContext2D, r: number) {
  ctx.beginPath()
  ctx.moveTo(0, -r)
  ctx.quadraticCurveTo(r * 0.16, -r * 0.16, r, 0)
  ctx.quadraticCurveTo(r * 0.16, r * 0.16, 0, r)
  ctx.quadraticCurveTo(-r * 0.16, r * 0.16, -r, 0)
  ctx.quadraticCurveTo(-r * 0.16, -r * 0.16, 0, -r)
  ctx.fill()
}

function render2DFx() {
  const c = fx2dCanvasRef.value
  if (!c) return
  const ctx = c.getContext('2d')
  if (!ctx) return
  const W = c.width
  const H = c.height
  ctx.clearRect(0, 0, W, H)

  if (speedlineAlpha > 0.02) {
    ctx.save()
    ctx.translate(W * 0.5, H * 0.38)
    ctx.strokeStyle = `rgba(253, 230, 138, ${speedlineAlpha * 0.42})`
    for (let i = 0; i < 36; i++) {
      const a = (i / 36) * Math.PI * 2
      ctx.lineWidth = i % 3 === 0 ? 3 : 1.5
      ctx.beginPath()
      ctx.moveTo(Math.cos(a) * 240, Math.sin(a) * 240)
      ctx.lineTo(Math.cos(a) * W * 0.7, Math.sin(a) * W * 0.7)
      ctx.stroke()
    }
    ctx.restore()
    speedlineAlpha *= 0.965
  }

  for (let i = fxParticles.length - 1; i >= 0; i--) {
    const p = fxParticles[i]
    p.x += p.vx
    p.y += p.vy
    if (p.kind === 'fw') p.vy += 0.045
    p.rot += p.vrot
    p.life++
    const alpha = Math.max(0, 1 - p.life / p.maxLife)
    ctx.save()
    ctx.globalAlpha = alpha
    ctx.fillStyle = p.color
    ctx.strokeStyle = p.color
    if (p.kind === 'meteor') {
      ctx.lineWidth = p.size
      ctx.beginPath()
      ctx.moveTo(p.x, p.y)
      ctx.lineTo(p.x + 48, p.y - 54)
      ctx.stroke()
      ctx.translate(p.x, p.y)
      drawFourPointStar(ctx, p.size * 2.2)
    } else if (p.kind === 'bubble') {
      ctx.lineWidth = 2
      ctx.beginPath()
      ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2)
      ctx.stroke()
    } else if (p.kind === 'petal') {
      ctx.translate(p.x, p.y)
      ctx.rotate(p.rot)
      ctx.beginPath()
      ctx.ellipse(0, 0, p.size, p.size * 0.52, 0, 0, Math.PI * 2)
      ctx.fill()
    } else {
      ctx.globalCompositeOperation = 'lighter'
      ctx.translate(p.x, p.y)
      ctx.rotate(p.rot)
      drawFourPointStar(ctx, p.size)
    }
    ctx.restore()
    if (p.life >= p.maxLife) fxParticles.splice(i, 1)
  }
}

watch(
  () => props.trigger?.trigger_id,
  (id) => {
    avatarFailed.value = false
    if (!id || !props.trigger) {
      if (lottieAnim) { lottieAnim.destroy(); lottieAnim = null }
      if (animRaf) { cancelAnimationFrame(animRaf); animRaf = 0 }
      if (scene && activeGroup) { scene.remove(activeGroup); disposeScene(activeGroup); activeGroup = null }
      return
    }
    if (props.animOn !== false) {
      build3DSceneForTrigger(props.trigger)
      if (nameplateRef.value) {
        gsap.fromTo(nameplateRef.value, { y: 24, opacity: 0, scale: 0.9, rotateX: isGuardPass.value ? -28 : 0 }, { y: 0, opacity: 1, scale: 1, rotateX: 0, duration: 0.55, ease: 'back.out(1.6)' })
      }
      if (comboNumRef.value) {
        gsap.fromTo(comboNumRef.value, { scale: 1.5 }, { scale: 1, duration: 0.35, ease: 'elastic.out(1, 0.4)' })
      }
    }
    if (!props.quietMode) playVfxFanfare(activeEffect.value, props.soundVolume ?? 0.6)
  },
)

onMounted(() => {
  (window as any).__previewVfxTrigger = (trig: GiftTrigger) => build3DSceneForTrigger(trig)
  if (props.trigger && props.animOn !== false) build3DSceneForTrigger(props.trigger)
})

onUnmounted(() => {
  if (animRaf) cancelAnimationFrame(animRaf)
  if (scene && activeGroup) disposeScene(activeGroup)
  if (renderer) renderer.dispose()
})
</script>

<template>
  <div v-show="Boolean(trigger)" class="vfx-cinema-root" :class="{ 'vfx-aurora-frame': displayMode === 'fullscreen' }">
    <video
      v-if="trigger?.media_file && trigger?.media_file.endsWith('.webm')"
      :src="`/media/${trigger?.media_file}`"
      autoplay muted playsinline class="vfx-custom-media"
    />
    <div v-show="trigger?.media_file?.endsWith('.json')" ref="lottieRef" class="vfx-custom-media" />
    <img v-if="trigger?.media_file && !trigger?.media_file.endsWith('.json') && !trigger?.media_file.endsWith('.webm')" :src="`/media/${trigger?.media_file}`" class="vfx-custom-media" alt="" />

    <canvas ref="fx2dCanvasRef" class="vfx-layer-2d" />
    <canvas ref="glCanvasRef" class="vfx-layer-3d" :class="{ 'vfx-cinema-bloom': renderTier === 'cinema' }" />

    <div v-if="displayMode === 'corner_combo'" ref="nameplateRef" class="vfx-corner-combo">
      <AnimeIcon name="heart" :size="26" />
      <div>
        <div class="vfx-combo-user">{{ trigger?.user_name }} 投喂 {{ trigger?.gift_name || '礼物' }}</div>
        <div class="vfx-combo-num" ref="comboNumRef">COMBO ×{{ trigger?.count || 1 }}!</div>
      </div>
    </div>

    <div v-else ref="nameplateRef" class="vfx-nameplate-wrap">
      <div v-if="quietMode" class="vfx-asmr-whisper" style="max-width:520px;padding:14px 20px;border-radius:18px;background:rgba(8,12,28,0.72);backdrop-filter:blur(14px);border:1px solid rgba(155,228,255,0.28);box-shadow:0 8px 32px rgba(92,200,255,0.14);display:flex;align-items:center;gap:14px;">
        <img v-if="featuredCard" :src="featuredCard.url" :alt="featuredCard.title" style="width:44px;height:58px;object-fit:cover;object-position:top center;border-radius:8px;opacity:0.85;border:1px solid rgba(253,230,138,0.35);" />
        <div style="text-align:left;min-width:0;">
          <div style="font-size:11px;color:#9be4ff;letter-spacing:0.6px;opacity:0.85;">🌙 深夜护耳 · {{ isGuardPass ? guardTierLabel : tierBadge }}</div>
          <div style="font-size:16px;font-weight:700;color:#e2e8f0;margin-top:2px;">{{ trigger?.user_name }}</div>
          <div v-if="trigger?.text || trigger?.super_chat_text" style="font-size:13px;color:#94a3b8;margin-top:2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">{{ trigger?.super_chat_text || trigger?.text }}</div>
        </div>
      </div>

      <div v-else-if="activeEffect === 'sc_spotlight'" class="vfx-sc-card holo-foil" :class="scTier.cls">
        <div class="vfx-sc-head">
          <div class="vfx-sc-author">
            <img
              v-if="trigger?.avatar_url && !avatarFailed"
              :src="trigger.avatar_url"
              referrerpolicy="no-referrer"
              class="vfx-avatar"
              alt=""
              @error="avatarFailed = true"
            />
            <span v-else class="vfx-avatar-fallback">{{ (trigger?.user_name || '星').slice(0, 1) }}</span>
            <span class="vfx-sc-badge"><AnimeIcon name="sparkle" :size="16" /> {{ scTier.label }}</span>
            <span v-if="trigger?.medal_level" class="vfx-medal-pill">{{ trigger.medal_name || '粉丝' }} {{ trigger.medal_level }}</span>
          </div>
          <span class="vfx-sc-price tabular">￥<RollingNumber :value="Number(trigger?.price_cny || 30)" /></span>
        </div>
        <div class="vfx-sc-user">{{ trigger?.user_name }}</div>
        <div class="vfx-sc-body">{{ trigger?.super_chat_text || trigger?.text }}</div>
      </div>

      <!-- 3D Flip-In Holographic Boarding Pass for Guard Tiers -->
      <div v-else-if="isGuardPass" class="vfx-boarding-pass holo-foil border-beam" :class="`theme-${activeEffect}`">
        <div class="bp-left">
          <div class="bp-avatar-ring">
            <img
              v-if="trigger?.avatar_url && !avatarFailed"
              :src="trigger.avatar_url"
              referrerpolicy="no-referrer"
              class="bp-avatar"
              alt=""
              @error="avatarFailed = true"
            />
            <span v-else class="bp-avatar-fallback">{{ (trigger?.user_name || '星').slice(0, 1) }}</span>
          </div>
          <AnimeIcon :name="activeEffect === 'royal_governor' ? 'crown' : 'anchor'" :size="24" />
        </div>
        <div class="bp-center">
          <div class="bp-tier">{{ guardTierLabel }}</div>
          <div class="bp-user-row">
            <span class="bp-user">{{ trigger?.user_name }}</span>
            <span v-if="trigger?.medal_level" class="vfx-medal-pill">{{ trigger.medal_name || '粉丝' }} Lv.{{ trigger.medal_level }}</span>
          </div>
          <div class="bp-msg">{{ trigger?.text }}</div>
        </div>
        <div class="bp-stub">
          <video v-if="featuredCard?.video_url && renderTier !== 'eco'" :src="featuredCard.video_url" autoplay loop muted playsinline style="width:54px;height:72px;object-fit:cover;object-position:top center;border-radius:8px;border:1.5px solid rgba(253,230,138,0.65);box-shadow:0 0 20px rgba(92,200,255,0.45);" />
          <img v-else-if="featuredCard" :src="featuredCard.url" :alt="featuredCard.title" style="width:54px;height:72px;object-fit:cover;object-position:top center;border-radius:8px;border:1.5px solid rgba(253,230,138,0.65);box-shadow:0 0 20px rgba(92,200,255,0.45);" />
          <img v-if="guardEmoteUrl" :src="guardEmoteUrl" class="bp-emote" alt="" />
          <div class="bp-serial-lbl">BOARDING NO.</div>
          <div class="bp-serial tabular">#<RollingNumber :value="Number(trigger?.captain_serial || 18)" :pad="3" /></div>
        </div>
      </div>

      <div v-else class="vfx-decree-plaque" :class="`theme-${activeEffect}`">
        <div class="vfx-tier-chip">{{ tierBadge }}</div>
        <div class="vfx-decree-banner" :class="`theme-${activeEffect}`">
          <AnimeIcon
            :name="activeEffect === 'royal_governor' ? 'crown' : activeEffect.startsWith('royal_') ? 'anchor' : activeEffect === 'love_balloons' ? 'heart' : 'sparkle'"
            :size="30"
          />
          <div class="vfx-decree-text">{{ trigger?.text }}</div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.vfx-cinema-root { position: fixed; inset: 0; pointer-events: none; z-index: 68; }
.vfx-aurora-frame { box-shadow: inset 0 0 130px rgba(251, 191, 36, 0.22), inset 0 0 60px rgba(244, 114, 182, 0.18); }
.vfx-layer-2d, .vfx-layer-3d, .vfx-custom-media { position: fixed; inset: 0; width: 100vw; height: 100vh; pointer-events: none; }
.vfx-custom-media { object-fit: contain; z-index: 69; }
.vfx-layer-2d { z-index: 70; }
.vfx-layer-3d { z-index: 71; }
.vfx-cinema-bloom {
  filter: drop-shadow(0 0 18px rgba(253, 230, 138, 0.55)) drop-shadow(0 0 36px rgba(92, 200, 255, 0.35)) brightness(1.08) contrast(1.04);
}
.vfx-corner-combo {
  position: fixed; left: 36px; top: 140px; z-index: 75; display: flex; align-items: center; gap: 12px;
  padding: 12px 20px; border-radius: 999px;
  background: linear-gradient(135deg, rgba(24, 18, 48, 0.92), rgba(219, 39, 119, 0.85));
  border: 2px solid #fde68a; box-shadow: 0 12px 32px rgba(219, 39, 119, 0.45); color: #fff;
}
.vfx-combo-user { font-size: 13px; font-weight: 800; color: #ffe4f2; }
.vfx-combo-num { font-size: 24px; font-weight: 900; font-style: italic; color: #fde68a; text-shadow: 0 2px 10px rgba(251, 191, 36, 0.6); }
.vfx-nameplate-wrap { position: fixed; left: 50%; top: 61%; transform: translateX(-50%); z-index: 75; width: min(92vw, 820px); display: flex; justify-content: center; }
.vfx-decree-plaque { display: flex; flex-direction: column; align-items: center; gap: 6px; }
.vfx-tier-chip {
  padding: 3px 16px; border-radius: 999px; font-size: 11.5px; font-weight: 900; letter-spacing: 1.6px;
  background: linear-gradient(90deg, #fde68a, #f9a8d4, #7dd3fc); color: #1e1b4b; box-shadow: 0 4px 16px rgba(253, 230, 138, 0.45);
}
.vfx-decree-banner {
  display: inline-flex; align-items: center; gap: 14px; padding: 14px 32px; border-radius: 999px;
  background: linear-gradient(90deg, rgba(16, 22, 48, 0.94), rgba(109, 40, 217, 0.9), rgba(219, 39, 119, 0.9));
  border: 2px solid #fde68a; box-shadow: 0 14px 44px rgba(251, 191, 36, 0.42); color: #fff;
}
.vfx-decree-banner.theme-royal_governor { background: linear-gradient(90deg, rgba(127, 29, 29, 0.95), rgba(180, 83, 9, 0.92), rgba(127, 29, 29, 0.95)); }
.vfx-decree-banner.theme-royal_captain { background: linear-gradient(90deg, rgba(12, 74, 110, 0.95), rgba(37, 99, 235, 0.9), rgba(12, 74, 110, 0.95)); border-color: #7dd3fc; }
.vfx-decree-text { font-size: 22px; font-weight: 900; letter-spacing: 0.4px; text-shadow: 0 2px 10px rgba(0, 0, 0, 0.5); }
.vfx-sc-card { width: min(88vw, 640px); padding: 18px 24px; border-radius: 20px; color: #fff; border: 2px solid rgba(255, 255, 255, 0.75); box-shadow: 0 18px 48px rgba(0, 0, 0, 0.55); }
.vfx-sc-card.sc-blue { background: linear-gradient(135deg, rgba(29, 78, 216, 0.94), rgba(14, 165, 233, 0.92)); }
.vfx-sc-card.sc-pink { background: linear-gradient(135deg, rgba(190, 24, 93, 0.94), rgba(244, 114, 182, 0.92)); }
.vfx-sc-card.sc-gold { background: linear-gradient(135deg, rgba(180, 83, 9, 0.95), rgba(245, 158, 11, 0.92)); }
.vfx-sc-card.sc-crimson { background: linear-gradient(135deg, rgba(159, 18, 57, 0.95), rgba(225, 29, 72, 0.94)); border-color: #fde68a; }
.vfx-sc-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px; }
.vfx-sc-badge { display: inline-flex; align-items: center; gap: 6px; font-size: 13px; font-weight: 800; opacity: 0.95; }
.vfx-sc-price { font-size: 20px; font-weight: 900; color: #fde68a; }
.vfx-sc-user { font-size: 18px; font-weight: 900; margin-bottom: 4px; }
.vfx-sc-body { font-size: 19px; font-weight: 700; line-height: 1.5; white-space: pre-wrap; word-break: break-word; }
.vfx-sc-author { display: flex; align-items: center; gap: 8px; }
.vfx-avatar, .vfx-avatar-fallback {
  width: 30px; height: 30px; border-radius: 50%; object-fit: cover; border: 1.5px solid #fde68a;
  display: inline-flex; align-items: center; justify-content: center; font-weight: 900; font-size: 14px;
  background: linear-gradient(135deg, #5cc8ff, #f472b6); color: #fff;
}
.vfx-medal-pill {
  padding: 2px 9px; border-radius: 999px; font-size: 11.5px; font-weight: 800;
  background: rgba(255, 255, 255, 0.2); border: 1px solid rgba(255, 255, 255, 0.45);
}
.vfx-boarding-pass {
  display: flex; align-items: center; gap: 18px; width: min(92vw, 760px); padding: 16px 22px;
  border-radius: 22px; color: #fff;
  background: linear-gradient(125deg, rgba(14, 22, 52, 0.94), rgba(88, 28, 135, 0.90), rgba(190, 24, 93, 0.88));
  border: 2px solid rgba(253, 230, 138, 0.75);
  box-shadow: 0 20px 54px rgba(0, 0, 0, 0.58), 0 0 32px rgba(92, 200, 255, 0.32);
}
.vfx-boarding-pass.theme-royal_governor {
  background: linear-gradient(125deg, rgba(127, 29, 29, 0.95), rgba(180, 83, 9, 0.92), rgba(88, 28, 135, 0.90));
}
.vfx-boarding-pass.theme-royal_captain {
  background: linear-gradient(125deg, rgba(12, 74, 110, 0.95), rgba(37, 99, 235, 0.90), rgba(79, 70, 229, 0.90));
  border-color: #7dd3fc;
}
.bp-left { display: flex; flex-direction: column; align-items: center; gap: 6px; flex-shrink: 0; }
.bp-avatar-ring {
  width: 62px; height: 62px; border-radius: 50%; padding: 3px;
  background: linear-gradient(135deg, #fde68a, #f472b6, #5cc8ff);
}
.bp-avatar, .bp-avatar-fallback {
  width: 100%; height: 100%; border-radius: 50%; object-fit: cover;
  display: flex; align-items: center; justify-content: center; font-size: 24px; font-weight: 900;
  background: #1e1b4b; color: #fde68a;
}
.bp-center { flex: 1; min-width: 0; text-align: left; }
.bp-tier { font-size: 11.5px; font-weight: 900; letter-spacing: 1.4px; color: #fde68a; margin-bottom: 4px; }
.bp-user-row { display: flex; align-items: center; gap: 8px; margin-bottom: 4px; }
.bp-user { font-size: 21px; font-weight: 900; }
.bp-msg { font-size: 15px; font-weight: 700; opacity: 0.94; }
.bp-stub {
  padding-left: 16px; border-left: 2px dashed rgba(255, 255, 255, 0.38);
  display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 4px; flex-shrink: 0;
}
.bp-emote { width: 46px; height: 46px; object-fit: contain; border-radius: 10px; }
.bp-serial-lbl { font-size: 10px; font-weight: 800; letter-spacing: 1px; opacity: 0.8; }
.bp-serial { font-size: 22px; font-weight: 900; color: #fde68a; }
</style>
