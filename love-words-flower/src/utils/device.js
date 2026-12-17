const qs = typeof window === 'undefined' ? null : new URLSearchParams(window.location.search)
const forced = qs?.get('quality')

export const QUALITY = {
  high: {
    dpr: [1, 2],
    density: 1,
    atlas: 4096,
    segments: 8,
    mirror: 1024,
    multisampling: 4,
    bloom: true,
    particles: 700,
    glowAfterBloom: true,
  },
  medium: {
    dpr: [1, 1.5],
    density: 0.6,
    atlas: 2048,
    segments: 2,
    mirror: 512,
    multisampling: 0,
    bloom: true,
    particles: 350,
    glowAfterBloom: false,
  },
  low: {
    dpr: [1, 1],
    density: 0.42,
    atlas: 2048,
    segments: 2,
    mirror: 256,
    multisampling: 0,
    bloom: false,
    particles: 160,
    glowAfterBloom: false,
  },
}

export function isTouch() {
  if (typeof window === 'undefined') return false
  return window.matchMedia('(pointer: coarse)').matches || navigator.maxTouchPoints > 0
}

export function getQuality() {
  if (forced && QUALITY[forced]) return forced
  if (typeof window === 'undefined') return 'high'
  const coarse = isTouch()
  const short = Math.min(window.innerWidth, window.innerHeight) < 700
  const cores = navigator.hardwareConcurrency || 8
  const memory = navigator.deviceMemory || 8
  if (coarse || short || cores <= 4 || memory <= 4) {
    if (cores <= 2 || memory <= 2) return 'low'
    return 'medium'
  }
  return 'high'
}

export function hasWebGL2() {
  try {
    return Boolean(document.createElement('canvas').getContext('webgl2'))
  } catch {
    return false
  }
}
