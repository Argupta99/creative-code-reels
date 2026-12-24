import { useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import { EffectComposer, Bloom, Vignette } from '@react-three/postprocessing'
import * as THREE from 'three'
import TypographyFlower from './TypographyFlower'
import ReflectiveFloor from './ReflectiveFloor'
import ParticleSystem from './ParticleSystem'
import CameraController from './CameraController'
import { createGrowthTimeline } from '../animations/growthTimeline'
import useLanguageHighlight from '../animations/languageHighlight'
import { QUALITY } from '../utils/device'
import { STEM } from '../utils/petalCoordinates'

function Lighting() {
  // lights for the glossy floor; the sentences carry their own pink key / champagne rim in-shader
  return (
    <>
      <ambientLight intensity={1} color="#ffe6ee" />
      <pointLight position={[3, 8, 5]} intensity={40} distance={30} color="#ffb3c8" />
      <spotLight position={[-6, 10, -4]} angle={0.5} penumbra={1} intensity={60} color="#ffe2b8" />
    </>
  )
}

export default function Experience({ atlas, flower, playId, pick, onBloom, quality = 'high', skipId = 0, onFps }) {
  const [free, setFree] = useState(false)
  const setDpr = useThree((s) => s.setDpr)
  const gl = useThree((s) => s.gl)
  const timeline = useRef(null)
  const perf = useRef({ frames: 0, elapsed: 0, slow: 0 })
  const uniforms = useMemo(
    () => ({
      uTime: { value: 0 }, uGrow: { value: 0 }, uAssemble: { value: 0 }, uBudScale: { value: 0.16 },
      uBloom: { value: 0 }, uLeaf: { value: 0 }, uLeafOpen: { value: 0 }, uSway: { value: 0 }, uDust: { value: 0 },
      uB0: { value: STEM.P0 }, uB1: { value: STEM.P1 }, uB2: { value: STEM.P2 }, uB3: { value: STEM.P3 },
      uHeadBase: { value: flower.headBase },
      uFocus: { value: 0 }, uPickId: { value: new THREE.Vector2(-1, -1) },
      uPickWave: { value: new THREE.Vector2() }, uPickFade: { value: new THREE.Vector2() },
    }),
    [flower]
  )
  const cam = useMemo(() => ({}), [])

  useLayoutEffect(() => {
    setFree(false)
    const tl = createGrowthTimeline(uniforms, cam, {
      onComplete: () => {
        setFree(true)
        onBloom()
      },
    })
    timeline.current = tl
    // dev helpers: ?seek=12 jumps into the growth, &pause freezes it there
    const q = new URLSearchParams(window.location.search)
    const seek = Number(q.get('seek'))
    if (seek && playId === 0) {
      tl.seek(seek)
      if (q.has('pause')) tl.pause()
    }
    return () => {
      tl.kill()
      if (timeline.current === tl) timeline.current = null
    }
  }, [uniforms, cam, playId, onBloom])

  useEffect(() => {
    if (skipId > 0 && timeline.current) timeline.current.progress(1)
  }, [skipId])

  useLanguageHighlight(uniforms, pick, free)

  useFrame((_, dt) => {
    uniforms.uTime.value += Math.min(dt, 0.05)
    const p = perf.current
    p.frames++
    p.elapsed += Math.min(dt, 0.25)
    if (p.elapsed < 0.75) return
    const fps = Math.round(p.frames / p.elapsed)
    onFps?.(fps)
    if (quality !== 'high' && free && fps < 42) {
      p.slow++
    } else {
      p.slow = 0
    }
    if (p.slow >= 3) {
      const current = gl.getPixelRatio()
      const min = QUALITY[quality].dpr[0]
      if (current > min + 0.01) setDpr(Math.max(min, Math.round((current - 0.25) * 100) / 100))
      p.slow = 0
    }
    p.frames = 0
    p.elapsed = 0
  })

  return (
    <>
      <color attach="background" args={['#070306']} />
      <fogExp2 attach="fog" args={['#070306', 0.03]} />
      <Lighting />
      <TypographyFlower
        atlas={atlas}
        flower={flower}
        uniforms={uniforms}
        quality={quality}
        free={free}
        focus={pick !== null}
      />
      <ParticleSystem uniforms={uniforms} count={QUALITY[quality].particles} />
      <ReflectiveFloor quality={quality} />
      <CameraController cam={cam} uniforms={uniforms} free={free} focus={pick !== null} />
      <EffectComposer multisampling={QUALITY[quality].multisampling}>
        {QUALITY[quality].bloom && (
          <Bloom mipmapBlur luminanceThreshold={0.86} luminanceSmoothing={0.2} intensity={0.35} radius={0.6} />
        )}
        <Vignette eskil={false} offset={0.3} darkness={0.6} />
      </EffectComposer>
    </>
  )
}
