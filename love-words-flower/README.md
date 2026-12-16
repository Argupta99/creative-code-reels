# The language of love — a cinematic 3D typographic flower

A peony-rose drawn entirely with sentences that mean "I love you" in 117 languages, each in its native script.
About 23,000 sentences gather out of the dark. They form a tiny closed bud, which rises on a growing stem and opens layer by layer into a full bloom above a glossy black mirror. The whole sequence takes about 30 seconds.

There is no flower mesh anywhere. Every petal, sepal, leaf, the stem and the spiral centre are sentence quads. The parametric surfaces in `src/utils/petalCoordinates.js` only tell sentences where to stand and are never rendered. Remove the text and nothing remains.

## Run

```bash
npm start              # installs, then starts Vite and opens the browser
npm run dev            # dev server only
npm run build          # production build in dist/
npm run build:single   # one self-contained HTML file in dist-single/
```

Vercel: set the project Root Directory to `love-words-flower`. Vite is detected automatically; Build Command `npm run build` and Output Directory `dist`. `vercel.json` adds long-lived asset caching.

After the 30-second sequence you can drag to orbit and scroll to zoom. On a phone, tap anywhere or the skip chip to reach the bloom immediately. Press **R** or the ↺ button to replay.
A faint ♡ in the corner opens the language search; click it or press **/** to search. Its sentences light up across the flower and the phrase appears below. **Esc** clears it. On touch devices the search opens as a bottom sheet and the keyboard appears only after you tap the field.
Dev-only URL helpers: `?seek=18&pause` freezes a moment, `&view=radius,azimuth,elevation,targetY` sets the camera, `?fps` shows a hidden frame-rate readout, and `?quality=low|medium|high` forces a quality tier.

## Structure

```
src/
  App.jsx                         fonts -> atlas -> flower guides -> <Experience>
  components/
    Experience.jsx                scene, lights, fog, post-processing, master timeline
    TypographyFlower.jsx          all sentences: one instanced geometry, 2 draw calls
    ReflectiveFloor.jsx           real planar reflection (drei MeshReflectorMaterial) + contact shadows
    ParticleSystem.jsx            fine floating light motes
    CameraController.jsx          scripted cinematography, then OrbitControls and the drift toward a chosen language
    LanguagePicker.jsx            the hidden language search and the large phrase
  animations/growthTimeline.js    the 30 s GSAP timeline (flower + camera in one)
  animations/languageHighlight.js dimming and the wave of light for a chosen language
  shaders/wordShaders.js          flight, assembly, unfolding, bending, growth, sway, lighting
  utils/
    languageData.json             117 verified translations
    petalCoordinates.js           invisible guides: stem, leaves, sepals, 72 phyllotaxis petals, spiral centre
    typographyPlacement.js        lays sentences end-to-end along guide lines, packs GPU attributes
    textAtlas.js / fonts.js       shaped multilingual glyph atlas from subsetted Noto fonts
tools/build_fonts.py              re-subsets fonts after editing languageData.json
```

### Timeline
| s | What happens |
|---|---|
| 0–5 | A tiny closed bud of sentences appears on a short stem |
| 5–10 | The bud grows and rises, sepals and leaves form, the camera follows |
| 10–16 | Outer petals unfold one at a time |
| 16–23 | Inner petals assemble and bloom, and the spiral centre closes in |
| 23–27 | Full bloom settles and starts a gentle sway |
| 27–30 | The camera pulls back to reveal the flower and its reflection, then hands over to free orbit |

### Why not troika-three-text for the sentences
troika doesn't apply full OpenType shaping to Indic and Southeast Asian scripts, so Hindi, Bengali, Tamil, Telugu, Khmer, Burmese and others would render incorrectly. Each sentence is shaped once by the browser into a texture atlas. It is then drawn as a real 3D quad, bent onto its guide surface, which keeps every script correct and the whole flower to two draw calls.

## Tuning
- Petal count, shape and opening: the `NP` loop in `petalCoordinates.js` (`phi` / `bend` are bud→bloom angles)
- Density: `buildFlower(..., { density })` in `App.jsx`, driven by the quality tiers in `src/utils/device.js`
- Timing and camera: `growthTimeline.js`
- Mirror: `ReflectiveFloor.jsx` (`mixStrength`, `blur`, `mixBlur`)
