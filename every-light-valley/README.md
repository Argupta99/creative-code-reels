# 🌄 Every light was waiting for you · a valley written in Python

*"POV: you said you wanted to see the mountains. He built you a whole valley."*

A glowing sunset valley built entirely in code. The camera falls through a sea of pink clouds, dives down to a winding river and skims over golden lotus, while lanterns rise into the evening sky and the mountains glow at the far end.

Made by **[@arpita_techai](https://instagram.com/arpita_techai)**.

## ✨ What's inside
- 🏔️ a whole landscape generated from noise: river bed, hills, snowy mountains
- 🌊 a river that mirrors the world above it, with a golden path of sunlight
- 🌸 19 cherry trees, 72,000 flowers and 220,000 blades of grass that move in the wind
- 🪷 800 lotus with a golden shine that travels over every petal, and lily pads
- 🏮 420 lanterns rising into the sky, 5,000 fireflies, 150 butterflies, falling petals
- ☁️ the cloud sea you fall through, bloom and sun rays at the end

Everything is drawn with **Python + ModernGL (OpenGL 3.3)**. The only images are a few painted sprites (flower, lotus, cherry blossom, lantern, butterfly) and the sunset sky in `assets/`.

## Run it
You need **Python 3.10+**.

```bash
cd every-light-valley
pip install -r requirements.txt
python main.py
```

Keys: **Space** pause/play · **R** restart · **F** fullscreen · **← →** jump 2 seconds · **Esc** close

Slow laptop? Lower the numbers in `QUALITY` at the top of `valley.py` (grass and flowers first).

## Save it as a video
```bash
python render.py              # valley.mp4, 1080 x 1350
python render.py 5.5 10.0     # stills at those seconds
```
(needs `ffmpeg` installed for the video)

## Files
- `valley.py` — the whole world: land, river, camera journey, shaders
- `main.py` — opens the window
- `render.py` — saves video / stills
- `assets/` — the painted sprites and the sunset sky

## Change it
- the journey: edit `KEYS` in `valley.py` (time, distance down the river, height, where the camera looks)
- the river's path: `river_x()`
- how much of everything: `QUALITY`
