/**
 * 60fps High-DPI Canvas2D Anime Dormitory Renderer for Starlight Fleet Lounge.
 * Renders studio-painted chibi sprites with 2.5D spring squash-and-stretch,
 * rotating rank magic circles, layered luminous halos, orbital companions,
 * concert lightstick sync, and particle bursts.
 */

export interface FleetAvatarSpec {
  archetype?: string
  palette?: string
  halo?: string
  companion?: string
}

export interface Particle {
  x: number
  y: number
  vx: number
  vy: number
  life: number
  maxLife: number
  size: number
  color: string
  kind: 'spark' | 'heart' | 'note' | 'dust' | 'zzz'
}

export const PALETTE_FILTERS: Record<string, string> = {
  original: '',
  dawn_gold: 'hue-rotate(-24deg) saturate(1.12) brightness(1.04)',
  glacier: 'hue-rotate(18deg) saturate(1.1) brightness(1.04)',
  sakura: 'hue-rotate(128deg) saturate(1.08) brightness(1.05)',
  midnight: 'hue-rotate(58deg) saturate(1.12)',
  mint: 'hue-rotate(-72deg) saturate(1.06)',
  crimson: 'hue-rotate(155deg) saturate(1.18)',
  obsidian: 'contrast(1.08) saturate(0.82) brightness(0.95)',
}

const _imgCache = new Map<string, HTMLImageElement>()

export function getArchetypeImage(archetype?: string): HTMLImageElement | null {
  const id = archetype || 'commander'
  let img = _imgCache.get(id)
  if (!img) {
    img = new Image()
    img.src = `/fleet_art/${id}.png`
    _imgCache.set(id, img)
  }
  return img.complete && img.naturalWidth > 0 ? img : null
}

export function preloadAllArchetypes() {
  const ids = ['commander', 'knight', 'virtuoso', 'nekomage', 'florist', 'traveler', 'mechanic', 'butler']
  for (const id of ids) getArchetypeImage(id)
}

export function spawnBurst(
  particles: Particle[],
  x: number,
  y: number,
  kind: 'firework' | 'heart' | 'sparkle' | 'dust' | 'toast',
) {
  if (particles.length > 260) return
  if (kind === 'firework') {
    const cols = ['#FDE68A', '#38BDF8', '#F472B6', '#A78BFA', '#34D399']
    for (let i = 0; i < 20; i++) {
      const a = (Math.PI * 2 * i) / 20 + Math.random() * 0.2
      const sp = 60 + Math.random() * 90
      particles.push({
        x,
        y,
        vx: Math.cos(a) * sp,
        vy: Math.sin(a) * sp - 25,
        life: 0.9 + Math.random() * 0.4,
        maxLife: 1.2,
        size: 3 + Math.random() * 2.5,
        color: cols[i % cols.length],
        kind: 'spark',
      })
    }
  } else if (kind === 'heart') {
    for (let i = 0; i < 6; i++) {
      particles.push({
        x: x + (Math.random() - 0.5) * 28,
        y: y - 10,
        vx: (Math.random() - 0.5) * 24,
        vy: -36 - Math.random() * 26,
        life: 1.1,
        maxLife: 1.1,
        size: 9 + Math.random() * 4,
        color: i % 2 === 0 ? '#F472B6' : '#FB7185',
        kind: 'heart',
      })
    }
  } else if (kind === 'toast' || kind === 'sparkle') {
    const cols = kind === 'toast' ? ['#FDE68A', '#F59E0B', '#FFFBEB'] : ['#9BE4FF', '#FDE68A', '#C4B5FD']
    for (let i = 0; i < 10; i++) {
      particles.push({
        x: x + (Math.random() - 0.5) * 34,
        y: y - Math.random() * 20,
        vx: (Math.random() - 0.5) * 40,
        vy: -28 - Math.random() * 40,
        life: 0.85,
        maxLife: 0.85,
        size: 2.5 + Math.random() * 2.5,
        color: cols[i % cols.length],
        kind: 'spark',
      })
    }
  } else if (kind === 'dust') {
    for (let i = 0; i < 4; i++) {
      particles.push({
        x: x + (Math.random() - 0.5) * 16,
        y,
        vx: (Math.random() - 0.5) * 30,
        vy: -12 - Math.random() * 14,
        life: 0.45,
        maxLife: 0.45,
        size: 3.5 + Math.random() * 2,
        color: 'rgba(203, 213, 225, 0.55)',
        kind: 'dust',
      })
    }
  }
}

export function stepAndDrawParticles(ctx: CanvasRenderingContext2D, particles: Particle[], dt: number) {
  for (let i = particles.length - 1; i >= 0; i--) {
    const p = particles[i]
    p.life -= dt
    if (p.life <= 0) {
      particles.splice(i, 1)
      continue
    }
    p.x += p.vx * dt
    p.y += p.vy * dt
    if (p.kind === 'spark') p.vy += 120 * dt
    const alpha = Math.max(0, Math.min(1, p.life / p.maxLife))
    ctx.save()
    ctx.globalAlpha = alpha
    if (p.kind === 'heart') {
      ctx.fillStyle = p.color
      ctx.font = `bold ${Math.round(p.size)}px sans-serif`
      ctx.textAlign = 'center'
      ctx.fillText('♥', p.x, p.y)
    } else if (p.kind === 'note') {
      ctx.fillStyle = p.color
      ctx.font = `bold ${Math.round(p.size)}px sans-serif`
      ctx.textAlign = 'center'
      ctx.fillText('♪', p.x, p.y)
    } else if (p.kind === 'zzz') {
      ctx.fillStyle = p.color
      ctx.font = `bold ${Math.round(p.size)}px sans-serif`
      ctx.textAlign = 'center'
      ctx.fillText('Z', p.x, p.y)
    } else {
      ctx.fillStyle = p.color
      ctx.beginPath()
      ctx.arc(p.x, p.y, p.size * (p.kind === 'dust' ? 1.2 : 0.8), 0, Math.PI * 2)
      ctx.fill()
    }
    ctx.restore()
  }
}

export function drawRankPedestal(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  guardLevel: number | null | undefined,
  t: number,
  scale = 1,
) {
  ctx.save()
  ctx.translate(x, y)

  // Soft ground contact shadow
  const sg = ctx.createRadialGradient(0, 0, 2, 0, 0, 38 * scale)
  sg.addColorStop(0, 'rgba(0, 0, 0, 0.45)')
  sg.addColorStop(1, 'rgba(0, 0, 0, 0)')
  ctx.fillStyle = sg
  ctx.beginPath()
  ctx.ellipse(0, 0, 38 * scale, 10 * scale, 0, 0, Math.PI * 2)
  ctx.fill()

  if (guardLevel === 1 || guardLevel === 2 || guardLevel === 3) {
    const col = guardLevel === 1 ? '#F59E0B' : guardLevel === 2 ? '#A78BFA' : '#38BDF8'
    const glow = guardLevel === 1 ? 'rgba(245, 158, 11, 0.25)' : guardLevel === 2 ? 'rgba(167, 139, 250, 0.22)' : 'rgba(56, 189, 248, 0.2)'

    ctx.fillStyle = glow
    ctx.beginPath()
    ctx.ellipse(0, 0, 42 * scale, 11 * scale, 0, 0, Math.PI * 2)
    ctx.fill()

    // Outer rotating rune ring
    ctx.save()
    ctx.scale(1, 0.28)
    ctx.rotate(t * 0.9)
    ctx.strokeStyle = col
    ctx.lineWidth = 2.2 * scale
    ctx.setLineDash([10 * scale, 6 * scale])
    ctx.beginPath()
    ctx.arc(0, 0, 40 * scale, 0, Math.PI * 2)
    ctx.stroke()

    if (guardLevel === 1 || guardLevel === 2) {
      ctx.rotate(-t * 1.8)
      ctx.setLineDash([4 * scale, 8 * scale])
      ctx.lineWidth = 1.6 * scale
      ctx.beginPath()
      ctx.arc(0, 0, 30 * scale, 0, Math.PI * 2)
      ctx.stroke()
    }
    ctx.restore()
  }
  ctx.restore()
}

export function drawHaloBack(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  haloId: string,
  t: number,
  scale = 1,
) {
  if (!haloId || haloId === 'none') return
  ctx.save()
  ctx.translate(x, y - 62 * scale)
  if (haloId === 'astrolabe') {
    ctx.rotate(t * 0.45)
    ctx.strokeStyle = 'rgba(253, 230, 138, 0.55)'
    ctx.lineWidth = 1.8 * scale
    ctx.beginPath()
    ctx.arc(0, 0, 44 * scale, 0, Math.PI * 2)
    ctx.stroke()
    ctx.setLineDash([4 * scale, 6 * scale])
    ctx.beginPath()
    ctx.arc(0, 0, 36 * scale, 0, Math.PI * 2)
    ctx.stroke()
    ctx.setLineDash([])
    for (let i = 0; i < 4; i++) {
      const a = (Math.PI / 2) * i
      ctx.fillStyle = '#FDE68A'
      ctx.beginPath()
      ctx.arc(Math.cos(a) * 44 * scale, Math.sin(a) * 44 * scale, 3 * scale, 0, Math.PI * 2)
      ctx.fill()
    }
  } else if (haloId === 'crimson_wings') {
    const flap = Math.sin(t * 4.5) * 0.14
    for (const dir of [-1, 1]) {
      ctx.save()
      ctx.scale(dir, 1)
      ctx.rotate(flap)
      ctx.fillStyle = 'rgba(244, 63, 94, 0.85)'
      ctx.strokeStyle = '#FFE4E6'
      ctx.lineWidth = 1.2 * scale
      ctx.beginPath()
      ctx.moveTo(14 * scale, 8 * scale)
      ctx.quadraticCurveTo(46 * scale, -18 * scale, 52 * scale, 6 * scale)
      ctx.quadraticCurveTo(36 * scale, 18 * scale, 14 * scale, 16 * scale)
      ctx.closePath()
      ctx.fill()
      ctx.stroke()
      ctx.restore()
    }
  }
  ctx.restore()
}

export function drawHaloFront(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  haloId: string,
  t: number,
  scale = 1,
) {
  if (!haloId || haloId === 'none' || haloId === 'astrolabe' || haloId === 'crimson_wings') return
  const bob = Math.sin(t * 3.1) * 2.5 * scale
  ctx.save()
  ctx.translate(x, y - 118 * scale + bob)

  if (haloId === 'gold_crown') {
    ctx.fillStyle = '#FBBF24'
    ctx.strokeStyle = '#FEF3C7'
    ctx.lineWidth = 1.5 * scale
    ctx.beginPath()
    ctx.moveTo(-14 * scale, 4 * scale)
    ctx.lineTo(-16 * scale, -10 * scale)
    ctx.lineTo(-6 * scale, -2 * scale)
    ctx.lineTo(0, -14 * scale)
    ctx.lineTo(6 * scale, -2 * scale)
    ctx.lineTo(16 * scale, -10 * scale)
    ctx.lineTo(14 * scale, 4 * scale)
    ctx.closePath()
    ctx.fill()
    ctx.stroke()
  } else if (haloId === 'aqua_halo') {
    ctx.strokeStyle = '#7DD3FC'
    ctx.lineWidth = 3 * scale
    ctx.shadowColor = '#38BDF8'
    ctx.shadowBlur = 10
    ctx.beginPath()
    ctx.ellipse(0, 0, 22 * scale, 6 * scale, 0, 0, Math.PI * 2)
    ctx.stroke()
  } else if (haloId === 'music_ring') {
    ctx.strokeStyle = '#C084FC'
    ctx.lineWidth = 2.4 * scale
    ctx.beginPath()
    ctx.ellipse(0, 0, 24 * scale, 6.5 * scale, -0.08, 0, Math.PI * 2)
    ctx.stroke()
    ctx.fillStyle = '#F472B6'
    ctx.font = `bold ${Math.round(13 * scale)}px sans-serif`
    ctx.fillText('♪', -22 * scale, -4 * scale)
    ctx.fillText('♫', 14 * scale, -2 * scale)
  } else if (haloId === 'aurora_stars') {
    for (const dx of [-15 * scale, 15 * scale]) {
      ctx.fillStyle = '#FDE68A'
      ctx.shadowColor = '#F59E0B'
      ctx.shadowBlur = 8
      ctx.font = `bold ${Math.round(14 * scale)}px sans-serif`
      ctx.textAlign = 'center'
      ctx.fillText('✦', dx, Math.sin(t * 4 + dx) * 3 * scale)
    }
  } else if (haloId === 'snow_crest') {
    ctx.fillStyle = '#E0F2FE'
    ctx.shadowColor = '#7DD3FC'
    ctx.shadowBlur = 8
    ctx.font = `bold ${Math.round(17 * scale)}px sans-serif`
    ctx.textAlign = 'center'
    ctx.fillText('❄', 0, 2 * scale)
  }
  ctx.restore()
}

export function drawCompanion(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  companionId: string,
  t: number,
  scale = 1,
  concertMode = false,
) {
  if (!companionId || companionId === 'none') return
  const bob = Math.sin(t * 3.4) * 5 * scale
  const cx = x + 42 * scale
  const cy = y - 62 * scale + bob

  ctx.save()
  ctx.translate(cx, cy)

  if (companionId === 'star_spirit') {
    const g = ctx.createRadialGradient(0, 0, 2, 0, 0, 14 * scale)
    g.addColorStop(0, '#FFFFFF')
    g.addColorStop(0.45, '#9BE4FF')
    g.addColorStop(1, 'rgba(56, 189, 248, 0)')
    ctx.fillStyle = g
    ctx.beginPath()
    ctx.arc(0, 0, 14 * scale, 0, Math.PI * 2)
    ctx.fill()
    ctx.fillStyle = '#FDE68A'
    ctx.font = `bold ${Math.round(10 * scale)}px sans-serif`
    ctx.textAlign = 'center'
    ctx.fillText('✦', 0, 3.5 * scale)
  } else if (companionId === 'lightsticks') {
    const beat = concertMode ? Math.sin(t * 12) * 0.35 : Math.sin(t * 5) * 0.18
    for (const dir of [-1, 1]) {
      ctx.save()
      ctx.translate(dir * 5 * scale, 0)
      ctx.rotate(dir * 0.32 + beat)
      ctx.fillStyle = dir < 0 ? '#38BDF8' : '#F472B6'
      ctx.shadowColor = ctx.fillStyle
      ctx.shadowBlur = concertMode ? 14 : 7
      ctx.beginPath()
      ctx.roundRect(-2.5 * scale, -15 * scale, 5 * scale, 16 * scale, 2.5 * scale)
      ctx.fill()
      ctx.restore()
    }
  } else if (companionId === 'milktea_pet') {
    ctx.fillStyle = '#FDE68A'
    ctx.strokeStyle = '#78350F'
    ctx.lineWidth = 1.4 * scale
    ctx.beginPath()
    ctx.roundRect(-7 * scale, -7 * scale, 14 * scale, 16 * scale, 3 * scale)
    ctx.fill()
    ctx.stroke()
    ctx.strokeStyle = '#F472B6'
    ctx.lineWidth = 2.2 * scale
    ctx.beginPath()
    ctx.moveTo(2 * scale, -7 * scale)
    ctx.lineTo(5 * scale, -14 * scale)
    ctx.stroke()
  } else if (companionId === 'note_bubble') {
    ctx.fillStyle = 'rgba(167, 139, 250, 0.28)'
    ctx.strokeStyle = '#C4B5FD'
    ctx.lineWidth = 1.4 * scale
    ctx.beginPath()
    ctx.arc(0, 0, 11 * scale, 0, Math.PI * 2)
    ctx.fill()
    ctx.stroke()
    ctx.fillStyle = '#FDE68A'
    ctx.font = `bold ${Math.round(12 * scale)}px sans-serif`
    ctx.textAlign = 'center'
    ctx.fillText('♫', 0, 4 * scale)
  } else if (companionId === 'paper_crane') {
    ctx.fillStyle = '#FEF3C7'
    ctx.strokeStyle = '#F59E0B'
    ctx.lineWidth = 1.2 * scale
    ctx.beginPath()
    ctx.moveTo(-11 * scale, 2 * scale)
    ctx.lineTo(0, -8 * scale)
    ctx.lineTo(11 * scale, 0)
    ctx.lineTo(0, 6 * scale)
    ctx.closePath()
    ctx.fill()
    ctx.stroke()
  }

  ctx.restore()
}

export function drawChibiCharacter(
  ctx: CanvasRenderingContext2D,
  opts: {
    x: number
    y: number
    avatar: FleetAvatarSpec
    guardLevel?: number | null
    action?: string
    facing?: 'left' | 'right'
    speaking?: boolean
    concertMode?: boolean
    t: number
    scale?: number
    squashY?: number
    hopY?: number
    tilt?: number
  },
) {
  const s = opts.scale ?? 1
  const av = opts.avatar || {}
  const act = opts.action || 'idle'
  const t = opts.t

  let sy = opts.squashY ?? 1 + Math.sin(t * 2.8) * 0.018
  let sx = 1 / sy
  let hy = opts.hopY ?? 0
  let rot = opts.tilt ?? 0

  if (act === 'dance' || opts.concertMode) {
    hy -= Math.abs(Math.sin(t * 7.5)) * 10 * s
    rot += Math.sin(t * 7.5) * 0.06
  } else if (act === 'cheer' || act === 'firework') {
    hy -= Math.abs(Math.sin(t * 9.5)) * 15 * s
    sy = 1 + Math.sin(t * 9.5) * 0.04
    sx = 1 / sy
  } else if (act === 'wave') {
    rot += Math.sin(t * 6) * 0.04
  } else if (act === 'rest') {
    sy = 1 + Math.sin(t * 1.6) * 0.025
    sx = 1 / sy
  }

  if (opts.speaking) {
    sy += 0.025 * Math.abs(Math.sin(t * 14))
  }

  drawRankPedestal(ctx, opts.x, opts.y, opts.guardLevel, t, s)
  drawHaloBack(ctx, opts.x, opts.y + hy, av.halo || 'none', t, s)

  const img = getArchetypeImage(av.archetype)
  const spriteSize = 128 * s

  ctx.save()
  ctx.translate(opts.x, opts.y + hy)
  ctx.rotate(rot)
  ctx.scale((opts.facing === 'left' ? -1 : 1) * sx, sy)
  const filterStr = PALETTE_FILTERS[av.palette || 'original'] || ''
  if (filterStr) ctx.filter = filterStr

  if (img) {
    ctx.drawImage(img, -spriteSize / 2, -spriteSize + 4 * s, spriteSize, spriteSize)
  } else {
    // Minimal clean loading silhouette while PNG decodes
    ctx.fillStyle = 'rgba(155, 228, 255, 0.28)'
    ctx.beginPath()
    ctx.arc(0, -48 * s, 26 * s, 0, Math.PI * 2)
    ctx.fill()
  }
  ctx.restore()

  drawHaloFront(ctx, opts.x, opts.y + hy, av.halo || 'none', t, s)
  drawCompanion(ctx, opts.x, opts.y + hy, av.companion || 'none', t, s, opts.concertMode)
}

export function drawNameplate(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  member: { display_name: string; guard_level?: number | null; custom_title?: string },
) {
  ctx.save()
  ctx.font = '700 11.5px "HarmonyOS Sans SC", "Microsoft YaHei", sans-serif'
  const badge =
    member.guard_level === 1 ? '总督' : member.guard_level === 2 ? '提督' : member.guard_level === 3 ? '舰长' : ''
  const badgeCol = member.guard_level === 1 ? '#F59E0B' : member.guard_level === 2 ? '#A78BFA' : '#38BDF8'

  const nameW = ctx.measureText(member.display_name).width
  const badgeW = badge ? 34 : 0
  const totalW = Math.min(200, nameW + badgeW + 20)
  const h = 22
  const left = x - totalW / 2
  const top = y + 4

  ctx.fillStyle = 'rgba(13, 14, 18, 0.88)'
  ctx.strokeStyle = 'rgba(255, 255, 255, 0.16)'
  ctx.lineWidth = 1
  ctx.beginPath()
  ctx.roundRect(left, top, totalW, h, 999)
  ctx.fill()
  ctx.stroke()

  let curX = left + 8
  if (badge) {
    ctx.fillStyle = badgeCol
    ctx.beginPath()
    ctx.roundRect(curX, top + 3.5, 28, 15, 999)
    ctx.fill()
    ctx.fillStyle = '#0D0E12'
    ctx.font = '800 9.5px "HarmonyOS Sans SC", "Microsoft YaHei", sans-serif'
    ctx.textAlign = 'center'
    ctx.fillText(badge, curX + 14, top + 14)
    curX += 33
  }

  ctx.fillStyle = '#F8FAFC'
  ctx.font = '700 11.5px "HarmonyOS Sans SC", "Microsoft YaHei", sans-serif'
  ctx.textAlign = 'left'
  ctx.fillText(member.display_name, curX, top + 15)
  ctx.restore()
}

export function drawSpeechBubble(ctx: CanvasRenderingContext2D, x: number, y: number, text: string) {
  if (!text) return
  ctx.save()
  ctx.font = '600 12px "HarmonyOS Sans SC", "Microsoft YaHei", sans-serif'
  const shown = text.length > 22 ? text.slice(0, 21) + '…' : text
  const tw = ctx.measureText(shown).width
  const w = Math.max(60, tw + 22)
  const h = 28
  const left = x - w / 2
  const top = y - 154

  ctx.fillStyle = 'rgba(15, 23, 42, 0.92)'
  ctx.strokeStyle = 'rgba(155, 228, 255, 0.35)'
  ctx.lineWidth = 1.2
  ctx.beginPath()
  ctx.roundRect(left, top, w, h, 10)
  ctx.fill()
  ctx.stroke()

  // Pointer
  ctx.beginPath()
  ctx.moveTo(x - 5, top + h)
  ctx.lineTo(x + 5, top + h)
  ctx.lineTo(x, top + h + 6)
  ctx.closePath()
  ctx.fill()

  ctx.fillStyle = '#F8FAFC'
  ctx.textAlign = 'center'
  ctx.fillText(shown, x, top + 18)
  ctx.restore()
}
