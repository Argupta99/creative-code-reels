import { useEffect, useRef } from 'react'
import gsap from 'gsap'

/**
 * Drives the shader when a language is picked: the rest of the flower dims and the chosen
 * sentences light up from the heart outward. `pick` is a phrase id, or null for none.
 */
export default function useLanguageHighlight(uniforms, pick, ready) {
  const slot = useRef(1)

  useEffect(() => {
    if (!ready) return
    const { uFocus, uPickId, uPickWave, uPickFade } = uniforms
    const still = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    const time = (s) => (still ? 0.01 : s)

    gsap.killTweensOf([uFocus, uPickWave.value, uPickFade.value])

    if (pick === null) {
      gsap.to(uFocus, { value: 0, duration: time(1.4), ease: 'sine.inOut' })
      gsap.to(uPickFade.value, { x: 0, y: 0, duration: time(1), ease: 'sine.inOut' })
      return
    }

    // use the other slot, so the previous language can fade while this one spreads
    slot.current = 1 - slot.current
    const key = slot.current ? 'y' : 'x'
    const old = slot.current ? 'x' : 'y'
    uPickId.value[key] = pick
    uPickWave.value[key] = 0
    uPickFade.value[key] = 1
    gsap.to(uPickWave.value, { [key]: 1, [old]: 1, duration: time(2.4), ease: 'sine.out' })
    gsap.to(uPickFade.value, { [old]: 0, duration: time(0.7), ease: 'sine.inOut' })
    gsap.to(uFocus, { value: 1, duration: time(0.9), ease: 'sine.inOut' })
  }, [uniforms, pick, ready])
}
