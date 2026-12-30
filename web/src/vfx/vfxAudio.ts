import { state } from '../api'

let vfxAudioCtx: AudioContext | null = null

function getCtx(): AudioContext | null {
  if (state.settings?.asmr_quiet_mode || state.settings?.sound_enabled === false) return null
  const AC = window.AudioContext || (window as any).webkitAudioContext
  if (!AC) return null
  if (!vfxAudioCtx || vfxAudioCtx.state === 'closed') {
    vfxAudioCtx = new AC()
  }
  if (vfxAudioCtx.state === 'suspended') {
    vfxAudioCtx.resume().catch(() => {})
  }
  return vfxAudioCtx
}

function playNote(
  ctx: AudioContext,
  freq: number,
  startAt: number,
  dur: number,
  gainVal: number,
  type: OscillatorType = 'triangle',
) {
  const osc = ctx.createOscillator()
  const gain = ctx.createGain()
  osc.type = type
  osc.frequency.setValueAtTime(freq, startAt)
  gain.gain.setValueAtTime(0.0001, startAt)
  gain.gain.exponentialRampToValueAtTime(Math.max(0.005, gainVal), startAt + 0.025)
  gain.gain.exponentialRampToValueAtTime(0.0001, startAt + dur)
  osc.connect(gain)
  gain.connect(ctx.destination)
  osc.start(startAt)
  osc.stop(startAt + dur + 0.02)
}

export function playVfxFanfare(effect: string, volume = 0.6): void {
  try {
    const ctx = getCtx()
    if (!ctx) return
    const v = Math.max(0.05, Math.min(1, volume)) * 0.22
    const now = ctx.currentTime

    if (effect === 'royal_governor') {
      // Grand major-9th royal bell + harp sweep
      const notes = [261.63, 329.63, 392.0, 493.88, 587.33, 783.99, 1046.5]
      notes.forEach((f, i) => playNote(ctx, f, now + i * 0.075, 0.95, v * 0.9, i % 2 === 0 ? 'triangle' : 'sine'))
    } else if (effect === 'royal_admiral' || effect === 'royal_captain') {
      const notes = [392.0, 493.88, 587.33, 783.99, 987.77]
      notes.forEach((f, i) => playNote(ctx, f, now + i * 0.07, 0.7, v * 0.85, 'sine'))
    } else if (effect === 'gacha_ssr' || effect === 'confetti') {
      const notes = [523.25, 659.25, 783.99, 1046.5, 1318.5]
      notes.forEach((f, i) => playNote(ctx, f, now + i * 0.06, 0.65, v * 0.8, 'triangle'))
    } else if (effect === 'space_ark') {
      const osc = ctx.createOscillator()
      const g = ctx.createGain()
      osc.type = 'sawtooth'
      osc.frequency.setValueAtTime(180, now)
      osc.frequency.exponentialRampToValueAtTime(880, now + 0.35)
      g.gain.setValueAtTime(0.001, now)
      g.gain.exponentialRampToValueAtTime(v * 0.45, now + 0.12)
      g.gain.exponentialRampToValueAtTime(0.0001, now + 0.55)
      osc.connect(g)
      g.connect(ctx.destination)
      osc.start(now)
      osc.stop(now + 0.58)
      playNote(ctx, 1046.5, now + 0.3, 0.6, v * 0.8, 'sine')
    } else if (effect === 'love_balloons') {
      [523.25, 659.25, 783.99, 659.25].forEach((f, i) => playNote(ctx, f, now + i * 0.11, 0.55, v * 0.7, 'sine'))
    } else if (effect === 'combo_toast' || effect === 'banner') {
      playNote(ctx, 880, now, 0.22, v * 0.75, 'sine')
      playNote(ctx, 1174.66, now + 0.06, 0.26, v * 0.65, 'sine')
    } else {
      [440, 554.37, 659.25, 880].forEach((f, i) => playNote(ctx, f, now + i * 0.07, 0.5, v * 0.75, 'sine'))
    }
  } catch {
    // ignore audio errors
  }
}

export function playWheelTick(volume = 0.5): void {
  try {
    const ctx = getCtx()
    if (!ctx) return
    playNote(ctx, 1180, ctx.currentTime, 0.045, Math.max(0.04, Math.min(1, volume)) * 0.14, 'triangle')
  } catch {}
}
