# 🧩 wrap of 2026 · your year, built tile by tile

All your photos from the year turn into tiny 3D tiles. On every beat of your song a tile tumbles in from the dark and lands with a little golden flash. They start at the eye and spread outward, slowly at first and then faster and faster. When the last one lands, the whole wall settles flat... and it's you.

Python + ModernGL (OpenGL) + OpenCV. Output is a 1080 × 1920 reel with your song on it.

## Run it

```bash
pip install -r requirements.txt
python wrap2026.py --photos my_photos/ --face me.jpg --music song.mp3
```

You need `ffmpeg` installed for the video.

| option | what it does |
|---|---|
| `--photos` | folder with your photos of the year (30+ looks best, the more the better) |
| `--face` | the photo all the tiles turn into |
| `--music` | your song; the tiles land on its beats (without it, 160 bpm) |
| `--seconds` | length of the reel (default 18) |
| `--still 10` | save just one frame at 10 s, to check the look quickly |

## How it works

- **The mosaic:** every photo is cut into many square crops. For each of the 3,618 cells of the wall (54 × 67), the crop whose colours best match that part of your face is picked (LAB colour distance), with a penalty so the same memory doesn't repeat next to itself, and every photo gets a fair share of the wall: flowers, skies and friends, not just selfies.
- **The beat:** `librosa` finds the beats of your song. The first tiles land one per beat, then more per beat, and the four strongest beats throw a whole burst.
- **The 3D tiles:** one cube mesh drawn 3,618 times (instancing). The vertex shader flies each tile in, spinning, and lands it at its own depth; a golden edge and a landing flash are done in the fragment shader.
- **Real photos first:** while the wall is building every tile shows its actual photo, so you can see each memory. Only as the wall settles do the tiles blend toward the face.
- **The camera** starts right at the first tiles and pulls back as the wall grows, then faces it square-on for the reveal.
- **The background** is a midnight-teal to plum dream: light beams, gold and rose bokeh, stars.

made by @arpita_techai ♥
