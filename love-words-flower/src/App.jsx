import { useCallback, useEffect, useState } from 'react'
import { Canvas } from '@react-three/fiber'
import languages from './utils/languageData.json'
import { loadFonts } from './utils/fonts'
import { buildAtlas } from './utils/textAtlas'
import { buildFlower } from './utils/petalCoordinates'
import { getQuality, hasWebGL2, QUALITY } from './utils/device'
import Experience from './components/Experience'
import LanguagePicker from './components/LanguagePicker'
import FpsBadge from './components/FpsBadge'

export default function App() {
  const [supported] = useState(hasWebGL2)
  const [quality] = useState(getQuality)
  const [data, setData] = useState(null)
  const [playId, setPlayId] = useState(0)
  const [bloomed, setBloomed] = useState(false)
  const [pick, setPick] = useState(null)
  const [skipId, setSkipId] = useState(0)
  const [fps, setFps] = useState(0)
  const [showFps, setShowFps] = useState(() => new URLSearchParams(window.location.search).has('fps'))
  const config = QUALITY[quality]

  const onBloom = useCallback(() => setBloomed(true), [])
  const onFps = useCallback((value) => setFps(value), [])

  const replay = useCallback(() => {
    setBloomed(false)
    setPick(null)
    setSkipId(0)
    setPlayId((n) => n + 1)
  }, [])

  const skip = useCallback(() => {
    setBloomed(true)
    setSkipId((n) => n + 1)
  }, [])

  useEffect(() => {
    if (!supported) return
    let alive = true
    loadFonts().then((stacks) => {
      const atlas = buildAtlas(languages, stacks, quality)
      const t0 = performance.now()
      const flower = buildFlower(atlas.entries, { density: config.density })
      console.info(`[flower] ${flower.count} sentences · ${flower.languages} languages · ${(performance.now() - t0) | 0} ms`)
      if (alive) setData({ atlas, flower, stacks })
    })
    return () => { alive = false }
  }, [supported, quality, config.density])

  useEffect(() => {
    const onKey = (e) => {
      if (e.target instanceof HTMLInputElement || e.ctrlKey || e.metaKey || e.altKey) return
      if (e.key === 'r' || e.key === 'R') replay()
      if (e.key === '`' || e.key === 'f' || e.key === 'F') setShowFps((v) => !v)
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [replay])

  if (!supported) {
    return (
      <div className="fallback">
        <div>
          <strong>3D graphics unavailable</strong>
          <p>This flower needs WebGL 2. Try a current version of Chrome, Safari, Firefox or Edge.</p>
        </div>
      </div>
    )
  }

  return (
    <>
      <Canvas
        dpr={config.dpr}
        gl={{ antialias: false, powerPreference: 'high-performance' }}
        camera={{ fov: 38, near: 0.05, far: 250, position: [3, 2, 4] }}
      >
        {data && (
          <Experience
            key={playId}
            atlas={data.atlas}
            flower={data.flower}
            playId={playId}
            pick={pick}
            onBloom={onBloom}
            quality={quality}
            skipId={skipId}
            onFps={onFps}
          />
        )}
      </Canvas>
      {!data && (
        <div className="loading">
          <span className="loading-heart">♡</span>
          <span>gathering the words</span>
        </div>
      )}
      {data && !bloomed && (
        <div className="skip-layer" onClick={skip}>
          <button
            className="skip-chip"
            type="button"
            onClick={(e) => { e.stopPropagation(); skip() }}
          >
            skip
          </button>
        </div>
      )}
      {data && (
        <LanguagePicker
          languages={languages}
          stacks={data.stacks}
          ready={bloomed}
          pick={pick}
          onPick={setPick}
          onReplay={replay}
        />
      )}
      <FpsBadge visible={showFps} fps={fps} quality={quality} />
    </>
  )
}
