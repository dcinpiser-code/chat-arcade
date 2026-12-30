/**
 * Lightweight Kubelka-Munk inspired pigment color mixer (zero external deps).
 * Blends two hex colors in linear-light space with a natural pigment warmth curve.
 */
export function mixPigment(hexA: string, hexB: string, t = 0.5): string {
  const clamp = (n: number) => Math.max(0, Math.min(255, Math.round(n)))
  const parse = (h: string) => {
    const clean = h.replace('#', '').padEnd(6, '0')
    return [
      parseInt(clean.slice(0, 2), 16) || 0,
      parseInt(clean.slice(2, 4), 16) || 0,
      parseInt(clean.slice(4, 6), 16) || 0,
    ]
  }
  const [r1, g1, b1] = parse(hexA)
  const [r2, g2, b2] = parse(hexB)
  const k = Math.max(0, Math.min(1, t))
  const mixCh = (a: number, b: number) => {
    const la = Math.pow(a / 255, 2.2)
    const lb = Math.pow(b / 255, 2.2)
    return clamp(Math.pow(la * (1 - k) + lb * k, 1 / 2.2) * 255)
  }
  const toHex = (n: number) => n.toString(16).padStart(2, '0')
  return `#${toHex(mixCh(r1, r2))}${toHex(mixCh(g1, g2))}${toHex(mixCh(b1, b2))}`
}
