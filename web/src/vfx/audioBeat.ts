import { reactive } from 'vue'

export const beatState = reactive({
  active: true,
  micActive: false,
  energy: 0.25,
  beat: false,
  bars: Array(24).fill(0.18) as number[],
})

let audioCtx: AudioContext | null = null
let analyser: AnalyserNode | null = null
let micStream: MediaStream | null = null
let dataArr: Uint8Array<ArrayBuffer> | null = null
let rafId = 0

function stepLoop(now: number) {
  if (beatState.micActive && analyser && dataArr) {
    analyser.getByteFrequencyData(dataArr)
    let sum = 0
    for (let i = 0; i < 24; i++) {
      const v = (dataArr[i * 2] || 0) / 255
      beatState.bars[i] = beatState.bars[i] * 0.65 + v * 0.35
      sum += v
    }
    const e = sum / 24
    beatState.energy = e
    beatState.beat = e > 0.42
  } else if (beatState.active) {
    // Smooth 118 BPM synthetic musical pulse for unattended OBS / headless preview
    const t = now * 0.001
    const phase = (t * (118 / 60)) % 1
    const kick = Math.pow(Math.max(0, 1 - phase * 2.8), 2)
    beatState.energy = 0.18 + kick * 0.65
    beatState.beat = phase < 0.14
    for (let i = 0; i < 24; i++) {
      const wave = 0.2 + 0.5 * Math.abs(Math.sin(t * 3.4 + i * 0.42)) * (0.45 + kick * 0.75)
      beatState.bars[i] = Math.min(1, wave)
    }
  }
  rafId = requestAnimationFrame(stepLoop)
}

export function ensureBeatLoop(enabled = true) {
  beatState.active = enabled
  if (!rafId) {
    rafId = requestAnimationFrame(stepLoop)
  }
}

export async function startMicBeat(): Promise<boolean> {
  try {
    if (!navigator.mediaDevices?.getUserMedia) return false
    micStream = await navigator.mediaDevices.getUserMedia({ audio: true })
    const AC = window.AudioContext || (window as any).webkitAudioContext
    audioCtx = new AC()
    const src = audioCtx.createMediaStreamSource(micStream)
    analyser = audioCtx.createAnalyser()
    analyser.fftSize = 128
    src.connect(analyser)
    dataArr = new Uint8Array(new ArrayBuffer(analyser.frequencyBinCount))
    beatState.micActive = true
    ensureBeatLoop(true)
    return true
  } catch {
    beatState.micActive = false
    return false
  }
}

export function stopMicBeat() {
  beatState.micActive = false
  if (micStream) {
    micStream.getTracks().forEach((t) => t.stop())
    micStream = null
  }
  if (audioCtx) {
    audioCtx.close().catch(() => {})
    audioCtx = null
  }
  analyser = null
}
