import { useEffect, useMemo, useRef } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import { OrbitControls } from '@react-three/drei'
import * as THREE from 'three'
import gsap from 'gsap'
import { STEM } from '../utils/petalCoordinates'

const DEG = Math.PI / 180

// where the camera drifts when a language is chosen: close on the bloom, leaves still in view,
// and the bottom of the screen left clear for the phrase
const FOCUS = { radius: 10, el: 22 * DEG, ty: 5 }

function frameRadius(radius, aspect) {
  return Math.min(30, radius * Math.min(1.45, Math.max(1, 0.82 / Math.max(0.1, aspect))))
}

/**
 * Scripted cinematography while the flower grows (values tweened by the master timeline),
 * then hands over to mouse/touch orbit + zoom with a slow auto-orbit.
 */
export default function CameraController({ cam, uniforms, free, focus }) {
  const { camera, size } = useThree()
  const controls = useRef()
  const before = useRef(null) // the view to return to when the chosen language is cleared
  const drift = useRef(null)
  const target = useRef(new THREE.Vector3(0, 1, 0))
  const curve = useMemo(() => new THREE.CubicBezierCurve3(STEM.P0, STEM.P1, STEM.P2, STEM.P3), [])
  const tmp = useMemo(() => new THREE.Vector3(), [])

  const view = useMemo(() => new URLSearchParams(window.location.search).get('view')?.split(',').map(Number), [])

  useEffect(() => {
    const aspect = size.width / Math.max(1, size.height)
    const fov = aspect < 0.75 ? 54 : aspect < 1.15 ? 44 : 38
    if (camera.fov !== fov) {
      camera.fov = fov
      camera.updateProjectionMatrix()
    }
  }, [camera, size.width, size.height])

  useFrame(() => {
    if (free) return
    if (view) Object.assign(cam, { radius: view[0], az: view[1], el: view[2], ty: view[3], follow: 0 })
    // follow the bud as the stem lifts it; keep the whole sculpture in frame on any aspect
    curve.getPoint(uniforms.uGrow.value, tmp)
    tmp.y += 0.3 + 0.5 * uniforms.uBudScale.value
    const fixed = new THREE.Vector3(0, cam.ty, 0)
    target.current.copy(fixed).lerp(tmp, cam.follow)
    const aspect = size.width / Math.max(1, size.height)
    const r = frameRadius(cam.radius, aspect)
    const az = cam.az * DEG, el = cam.el * DEG
    camera.position.set(
      target.current.x + r * Math.cos(el) * Math.sin(az),
      Math.max(0.25, target.current.y + r * Math.sin(el)),
      target.current.z + r * Math.cos(el) * Math.cos(az)
    )
    camera.lookAt(target.current)
  })

  useEffect(() => {
    if (free && controls.current) {
      controls.current.target.copy(target.current)
      controls.current.update()
    }
  }, [free])

  // ease in on the bloom when a language is picked, and back out again afterwards
  useEffect(() => {
    const c = controls.current
    if (!free || !c) return
    if (!focus && !before.current) return

    const read = () => {
      const s = new THREE.Spherical().setFromVector3(camera.position.clone().sub(c.target))
      return { radius: s.radius, phi: s.phi, theta: s.theta, ty: c.target.y, tx: c.target.x, tz: c.target.z }
    }
    const now = read()
    let goal
    if (focus) {
      before.current ||= now
      const aspect = size.width / Math.max(1, size.height)
      goal = { radius: frameRadius(FOCUS.radius, aspect), phi: Math.PI / 2 - FOCUS.el, ty: FOCUS.ty, tx: 0, tz: 0 }
    } else {
      const { theta, ...rest } = before.current // keep the current heading, so nothing spins
      goal = rest // forgotten only on arrival, so a quick re-pick still remembers it
    }

    const state = { ...now }
    const still = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    drift.current = gsap.to(state, {
      ...goal,
      duration: still ? 0.01 : 2.6,
      ease: 'sine.inOut',
      onUpdate: () => {
        // follow any orbiting done since the last frame, so auto-rotate and dragging still work
        const theta = read().theta
        c.target.set(state.tx, state.ty, state.tz)
        camera.position.setFromSphericalCoords(state.radius, state.phi, theta).add(c.target)
        c.update()
      },
      onComplete: () => {
        if (!focus) before.current = null
      },
    })
    // the viewer's own drag or scroll always wins
    const takeOver = () => {
      drift.current?.kill()
      if (!focus) before.current = null
    }
    c.addEventListener('start', takeOver)
    return () => {
      drift.current?.kill()
      c.removeEventListener('start', takeOver)
    }
  }, [focus, free]) // eslint-disable-line react-hooks/exhaustive-deps

  return (
    <OrbitControls
      ref={controls}
      enabled={free}
      enableDamping
      dampingFactor={0.06}
      autoRotate={free}
      autoRotateSpeed={focus ? 0.12 : 0.35}
      minDistance={2.5}
      maxDistance={40}
      maxPolarAngle={Math.PI / 2 - 0.04}
      enablePan={false}
    />
  )
}
