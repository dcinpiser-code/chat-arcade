import * as THREE from 'three'

const gradientCache = new Map<number, THREE.DataTexture>()
const magicCircleCache = new Map<string, THREE.CanvasTexture>()
const starFlareCache = new Map<string, THREE.CanvasTexture>()
const petalCache = new Map<string, THREE.CanvasTexture>()
const artTexCache = new Map<string, THREE.Texture>()
const texLoader = new THREE.TextureLoader()

export function loadArtTexture(url: string): THREE.Texture {
  const cached = artTexCache.get(url)
  if (cached) return cached
  const tex = texLoader.load(url)
  tex.colorSpace = THREE.SRGBColorSpace
  tex.minFilter = THREE.LinearFilter
  tex.magFilter = THREE.LinearFilter
  artTexCache.set(url, tex)
  return tex
}

export function createGodRayCone(
  colorHex: number,
  radiusTop = 0.6,
  radiusBot = 1.6,
  height = 4.2,
): THREE.Mesh {
  const geom = new THREE.CylinderGeometry(radiusTop, radiusBot, height, 24, 1, true)
  const mat = new THREE.MeshBasicMaterial({
    color: colorHex,
    transparent: true,
    opacity: 0.22,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
    side: THREE.DoubleSide,
  })
  return new THREE.Mesh(geom, mat)
}

export function createSpiralRibbonMesh(
  colorHex: number,
  radius = 1.7,
  height = 2.6,
  turns = 2.2,
): THREE.Mesh {
  const pts: THREE.Vector3[] = []
  const steps = 64
  for (let i = 0; i <= steps; i++) {
    const t = i / steps
    const a = t * Math.PI * 2 * turns
    pts.push(new THREE.Vector3(Math.cos(a) * radius, (t - 0.5) * height, Math.sin(a) * radius))
  }
  const curve = new THREE.CatmullRomCurve3(pts)
  const geom = new THREE.TubeGeometry(curve, 64, 0.032, 8, false)
  const mat = new THREE.MeshBasicMaterial({
    color: colorHex,
    transparent: true,
    opacity: 0.72,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
  })
  return new THREE.Mesh(geom, mat)
}

export function createToonGradientMap(steps = 4): THREE.DataTexture {
  const cached = gradientCache.get(steps)
  if (cached) return cached
  const colors = new Uint8Array(steps * 4)
  for (let i = 0; i < steps; i++) {
    const shade = Math.round(96 + (i / Math.max(1, steps - 1)) * 159)
    colors[i * 4] = shade
    colors[i * 4 + 1] = shade
    colors[i * 4 + 2] = shade
    colors[i * 4 + 3] = 255
  }
  const tex = new THREE.DataTexture(colors, steps, 1, THREE.RGBAFormat)
  tex.minFilter = THREE.NearestFilter
  tex.magFilter = THREE.NearestFilter
  tex.needsUpdate = true
  gradientCache.set(steps, tex)
  return tex
}

export function createToonMaterial(
  hexColor: number,
  emissiveHex = 0x241038,
  emissiveIntensity = 0.28,
): THREE.MeshToonMaterial {
  return new THREE.MeshToonMaterial({
    color: hexColor,
    gradientMap: createToonGradientMap(4),
    emissive: emissiveHex,
    emissiveIntensity,
  })
}

export function withInkOutline(
  mesh: THREE.Mesh,
  thickness = 1.045,
  outlineColor = 0x26153d,
): THREE.Mesh {
  const outlineMat = new THREE.MeshBasicMaterial({
    color: outlineColor,
    side: THREE.BackSide,
  })
  const outline = new THREE.Mesh(mesh.geometry, outlineMat)
  outline.scale.setScalar(thickness)
  mesh.add(outline)
  return mesh
}

export function createMagicCircleTexture(
  primaryColor = '#fde68a',
  secondaryColor = '#5cc8ff',
): THREE.CanvasTexture {
  const key = `${primaryColor}|${secondaryColor}`
  const cached = magicCircleCache.get(key)
  if (cached) return cached

  const size = 512
  const canvas = document.createElement('canvas')
  canvas.width = size
  canvas.height = size
  const ctx = canvas.getContext('2d')!
  const cx = size / 2
  const cy = size / 2

  ctx.clearRect(0, 0, size, size)
  ctx.save()
  ctx.translate(cx, cy)

  // Outer glow
  const rg = ctx.createRadialGradient(0, 0, 80, 0, 0, 245)
  rg.addColorStop(0, 'rgba(255,255,255,0)')
  rg.addColorStop(0.75, primaryColor + '22')
  rg.addColorStop(1, 'rgba(0,0,0,0)')
  ctx.fillStyle = rg
  ctx.beginPath()
  ctx.arc(0, 0, 245, 0, Math.PI * 2)
  ctx.fill()

  // Concentric rings
  const rings = [232, 218, 178, 166, 108, 62]
  rings.forEach((r, idx) => {
    ctx.strokeStyle = idx % 2 === 0 ? primaryColor : secondaryColor
    ctx.lineWidth = idx === 0 || idx === 2 ? 3.5 : 1.8
    ctx.globalAlpha = idx === 0 ? 0.95 : 0.78
    ctx.beginPath()
    ctx.arc(0, 0, r, 0, Math.PI * 2)
    ctx.stroke()
  })

  // Astrological tick marks
  ctx.strokeStyle = primaryColor
  ctx.lineWidth = 2
  for (let i = 0; i < 36; i++) {
    const a = (i / 36) * Math.PI * 2
    const r1 = i % 3 === 0 ? 202 : 210
    const r2 = 218
    ctx.beginPath()
    ctx.moveTo(Math.cos(a) * r1, Math.sin(a) * r1)
    ctx.lineTo(Math.cos(a) * r2, Math.sin(a) * r2)
    ctx.stroke()
  }

  // 8-point & 12-point geometric star seals
  for (const pts of [8, 12]) {
    ctx.strokeStyle = pts === 8 ? primaryColor : secondaryColor
    ctx.lineWidth = pts === 8 ? 2.6 : 1.6
    ctx.globalAlpha = pts === 8 ? 0.9 : 0.65
    const r = pts === 8 ? 166 : 108
    ctx.beginPath()
    for (let i = 0; i <= pts; i++) {
      const a = (i * 2 * Math.PI) / pts
      const x = Math.cos(a) * r
      const y = Math.sin(a) * r
      if (i === 0) ctx.moveTo(x, y)
      else ctx.lineTo(x, y)
    }
    ctx.stroke()
    ctx.beginPath()
    for (let i = 0; i <= pts; i++) {
      const a = ((i * 3) * 2 * Math.PI) / pts
      const x = Math.cos(a) * r
      const y = Math.sin(a) * r
      if (i === 0) ctx.moveTo(x, y)
      else ctx.lineTo(x, y)
    }
    ctx.stroke()
  }

  // Orbiting rune dots
  for (let i = 0; i < 12; i++) {
    const a = (i / 12) * Math.PI * 2
    ctx.fillStyle = i % 2 === 0 ? '#ffffff' : primaryColor
    ctx.beginPath()
    ctx.arc(Math.cos(a) * 192, Math.sin(a) * 192, 4.5, 0, Math.PI * 2)
    ctx.fill()
  }

  ctx.restore()
  const tex = new THREE.CanvasTexture(canvas)
  tex.needsUpdate = true
  magicCircleCache.set(key, tex)
  return tex
}

export function createStarFlareTexture(color = '#fde68a'): THREE.CanvasTexture {
  const cached = starFlareCache.get(color)
  if (cached) return cached
  const size = 256
  const canvas = document.createElement('canvas')
  canvas.width = size
  canvas.height = size
  const ctx = canvas.getContext('2d')!
  const cx = size / 2
  const cy = size / 2

  const rg = ctx.createRadialGradient(cx, cy, 2, cx, cy, 110)
  rg.addColorStop(0, '#ffffff')
  rg.addColorStop(0.22, color)
  rg.addColorStop(1, 'rgba(0,0,0,0)')
  ctx.fillStyle = rg
  ctx.beginPath()
  ctx.arc(cx, cy, 110, 0, Math.PI * 2)
  ctx.fill()

  ctx.fillStyle = '#ffffff'
  ctx.beginPath()
  ctx.moveTo(cx, cy - 118)
  ctx.quadraticCurveTo(cx + 10, cy - 10, cx + 118, cy)
  ctx.quadraticCurveTo(cx + 10, cy + 10, cx, cy + 118)
  ctx.quadraticCurveTo(cx - 10, cy + 10, cx - 118, cy)
  ctx.quadraticCurveTo(cx - 10, cy - 10, cx, cy - 118)
  ctx.fill()

  const tex = new THREE.CanvasTexture(canvas)
  tex.needsUpdate = true
  starFlareCache.set(color, tex)
  return tex
}

export function createPetalTexture(color = '#ff9ec7'): THREE.CanvasTexture {
  const cached = petalCache.get(color)
  if (cached) return cached
  const size = 128
  const canvas = document.createElement('canvas')
  canvas.width = size
  canvas.height = size
  const ctx = canvas.getContext('2d')!
  ctx.translate(64, 64)
  const g = ctx.createLinearGradient(0, -48, 0, 48)
  g.addColorStop(0, '#fff5f9')
  g.addColorStop(1, color)
  ctx.fillStyle = g
  ctx.beginPath()
  ctx.moveTo(0, 44)
  ctx.bezierCurveTo(-36, 18, -32, -32, -8, -42)
  ctx.lineTo(0, -28)
  ctx.lineTo(8, -42)
  ctx.bezierCurveTo(32, -32, 36, 18, 0, 44)
  ctx.fill()
  const tex = new THREE.CanvasTexture(canvas)
  tex.needsUpdate = true
  petalCache.set(color, tex)
  return tex
}

export function disposeScene(root: THREE.Object3D, renderer?: THREE.WebGLRenderer): void {
  root.traverse((obj) => {
    const mesh = obj as THREE.Mesh
    if (mesh.geometry) {
      mesh.geometry.dispose()
    }
    const mat = mesh.material
    if (Array.isArray(mat)) {
      mat.forEach((m) => m.dispose())
    } else if (mat) {
      mat.dispose()
    }
  })
  if (renderer) {
    renderer.dispose()
  }
}
