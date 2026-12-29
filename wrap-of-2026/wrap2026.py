"""
wrap of 2026  —  your year, built tile by tile
made by @arpita_techai

Every photo from your year becomes a tiny 3D tile. On every beat of your song a tile
flies in and lands, the pieces spread out from the eyes, and when the last one lands
the whole wall settles flat... and turns out to be you.

  python wrap2026.py --photos my_photos/ --face me.jpg --music song.mp3

Python + ModernGL (OpenGL 3.3) + OpenCV.  Output: wrap_of_2026.mp4 (1080 x 1920).
"""
import argparse, glob, math, os, random, subprocess
import numpy as np, cv2
import moderngl
from PIL import Image, ImageOps

# ───────────────────────────── settings ─────────────────────────────
W, H, FPS = 1080, 1920, 30
CW, CH = 54, 67           # the wall: 54 x 67 = 3,618 tiles
TS = 48                   # pixels per tile in the texture atlas


def sstep(a, b, t):
    x = min(max((t - a) / (b - a), 0.0), 1.0); return x * x * (3 - 2 * x)


def eio(x):
    x = min(max(x, 0.0), 1.0); return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2


# ───────────────────────────── your photos ─────────────────────────────
def load_photos(folder):
    files = sorted(f for f in glob.glob(os.path.join(folder, "*")) if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp")))
    out = []
    for f in files:
        im = ImageOps.exif_transpose(Image.open(f)).convert("RGB")
        im.thumbnail((1200, 1200))
        out.append(np.asarray(im))
    if not out:
        raise SystemExit(f"no photos found in {folder}")
    print(f"loaded {len(out)} memories")
    return out


def random_crops(photos, rng, per_photo=12):
    """many square crops from every photo: each one is a possible tile"""
    crops = []
    for i, p in enumerate(photos):
        h, w = p.shape[:2]; m = min(w, h)
        for _ in range(per_photo):
            side = m / rng.uniform(1.0, 2.2)
            cx = rng.uniform(side / 2, w - side / 2); cy = rng.uniform(side / 2, h - side / 2)
            crops.append((i, cx, cy, side))
    return crops


def cut(photos, c, size):
    i, cx, cy, side = c; s = side / 2
    return cv2.resize(photos[i][int(cy - s):int(cy + s), int(cx - s):int(cx + s)], (size, size), interpolation=cv2.INTER_AREA)


def to_lab(a):
    return cv2.cvtColor(np.clip(a, 0, 255).astype("u1").reshape(-1, 1, 3), cv2.COLOR_RGB2LAB).reshape(-1, 3).astype("f4")


def build_mosaic(photos, face, seed=2026):
    """choose, for every cell of the wall, the memory whose colours fit that part of the face best"""
    rng = random.Random(seed)
    fh, fw = face.shape[:2]
    cw = int(fh * CW / CH)
    if cw <= fw:
        x0 = (fw - cw) // 2; target = face[:, x0:x0 + cw]
    else:
        ch = int(fw * CH / CW); y0 = (fh - ch) // 2; target = face[y0:y0 + ch]
    crops = random_crops(photos, rng)
    mean = np.array([cut(photos, c, 8).reshape(-1, 3).mean(0) for c in crops], "f4")
    cell = cv2.resize(target, (CW, CH), interpolation=cv2.INTER_AREA).astype("f4")
    clab, tlab = to_lab(mean), to_lab(cell.reshape(-1, 3)).reshape(CH, CW, 3)
    used = np.zeros(len(crops)); pick = -np.ones((CH, CW), int)
    photo_of = np.array([c[0] for c in crops]); used_photo = np.zeros(len(photos))
    order = [(j, i) for j in range(CH) for i in range(CW)]; rng.shuffle(order)
    for j, i in order:
        d = np.sum((clab - tlab[j, i]) ** 2, 1) + used * 180.0            # colour match, and don't repeat a tile too often
        d += used_photo[photo_of] * 90.0                                   # every memory gets its fair share of the wall
        for dj in (-1, 0, 1):
            for di in (-1, 0, 1):                                          # never the same tile next to itself
                jj, ii = j + dj, i + di
                if 0 <= jj < CH and 0 <= ii < CW and pick[jj, ii] >= 0:
                    d[pick[jj, ii]] += 4000
        k = int(np.argmin(d)); pick[j, i] = k; used[k] += 1; used_photo[photo_of[k]] += 1
    atlas = np.zeros((CH * TS, CW * TS, 3), "f4"); raw = np.zeros_like(atlas)
    for j in range(CH):
        for i in range(CW):
            t = cut(photos, crops[pick[j, i]], TS).astype("f4")
            raw[j * TS:(j + 1) * TS, i * TS:(i + 1) * TS] = np.power(t / 255, 0.78) * 1.06 * 255   # the real photo, a bit brighter
            atlas[j * TS:(j + 1) * TS, i * TS:(i + 1) * TS] = t + (cell[j, i] - mean[pick[j, i]]) * 0.5   # nudged toward the face
    big = cv2.resize(target, (CW * TS, CH * TS), interpolation=cv2.INTER_AREA)
    u8 = lambda a: np.clip(a, 0, 255).astype("u1")
    return u8(atlas), u8(raw), big


# ───────────────────────────── the beat ─────────────────────────────
def find_beats(music, seconds):
    if music:
        try:
            import librosa
            y, sr = librosa.load(music, sr=22050, duration=seconds)
            _, beats = librosa.beat.beat_track(y=y, sr=sr, units="time")
            env = librosa.onset.onset_strength(y=y, sr=sr); times = librosa.times_like(env, sr=sr)
            strength = np.array([env[np.argmin(np.abs(times - b))] for b in beats])
            hits = sorted(beats[np.argsort(strength)[-4:]])               # the four strongest beats get a burst
            print(f"{len(beats)} beats found")
            return list(beats), list(hits)
        except Exception as e:
            print("could not read beats, using 160 bpm:", e)
    beats = list(np.arange(0.2, seconds, 60 / 160))
    return beats, beats[8::12][:4]


def schedule(beats, hits, t_build0, t_flat, eye):
    """when each tile lands: one per beat at first, then faster and faster, spreading out from the eye"""
    rng = random.Random(7)
    land = np.full((CH, CW), 1e9)
    inner = [b for b in beats if t_build0 < b < t_flat - 0.1]
    bl = float(np.median(np.diff(beats)))
    cells = [(j, i) for j in range(CH) for i in range(CW)]
    cells.sort(key=lambda c: math.hypot(c[0] - eye[0], (c[1] - eye[1]) * 1.1) * (0.75 + 0.5 * rng.random()))
    singles, rest = cells[:6], cells[6:]
    for k, c in enumerate(singles):
        land[c] = inner[k]
    idx = 0
    for bi in range(len(singles), len(inner)):
        b = inner[bi]
        x = (b - inner[len(singles)]) / max(inner[-1] - inner[len(singles)], 1e-3)
        n = max(1, int(1 + 300 * x ** 2.8))
        if bi == len(inner) - 1:
            n = len(rest) - idx
        hit = any(abs(b - h) < 0.05 for h in hits)
        if hit:
            n = int(n * 2.2)
        for m in range(n):
            if idx >= len(rest):
                break
            land[rest[idx]] = b + (0 if n <= 2 else (m / n) * bl * (0.35 if hit else 0.95)); idx += 1
    return land


# ───────────────────────────── 3D tiles ─────────────────────────────
TILE_VS = """
#version 330
uniform mat4 vp; uniform float t, flatk;
in vec3 p; in vec3 n; in float isfront;
in vec2 cell; in float lt; in vec4 rnd;
out vec3 wn; out vec3 lp; out vec2 uv; out float front, age;
mat3 rot(vec3 a, float g){ a = normalize(a); float s = sin(g), c = cos(g), o = 1.-c;
  return mat3(o*a.x*a.x+c, o*a.x*a.y+a.z*s, o*a.z*a.x-a.y*s, o*a.x*a.y-a.z*s, o*a.y*a.y+c, o*a.y*a.z+a.x*s,
              o*a.z*a.x+a.y*s, o*a.y*a.z-a.x*s, o*a.z*a.z+c); }
void main(){
  float zoff = rnd.w * 2.6 * (1. - flatk);                // each tile sits at its own depth while the wall is building
  vec3 q = vec3(p.x*0.93+0.035, p.y*0.93+0.035, (p.z - 1.)*0.45 + zoff);
  lp = p; vec3 nn = n;
  float a = t - lt, fly = 0.55;
  float e = 1. - pow(1. - clamp((a + fly)/fly, 0., 1.), 3.);
  vec3 c = vec3(0.5, 0.5, zoff);
  mat3 R = rot(rnd.xyz*2.-1. + vec3(0.01), (1.-e)*4.0);   // tumbling in through the air
  q = R*(q - c) + c; nn = R*nn;
  vec2 dir = normalize(vec2(rnd.x-.5, rnd.y-.5) + vec2(0.001));
  q += vec3(dir*(9. + rnd.z*8.), 3. + rnd.z*4.) * (1.-e);
  if (a < -fly) q = vec3(-9999.);
  wn = nn; uv = (cell + p.xy) / vec2(54., 67.); front = isfront; age = a;
  gl_Position = vp * vec4(q + vec3(cell, 0.), 1.);
}"""
TILE_FS = """
#version 330
uniform sampler2D atlas, targ, raw; uniform float ov, tk;
in vec3 wn; in vec3 lp; in vec2 uv; in float front, age;
out vec4 o;
void main(){
  vec3 L = normalize(vec3(-0.45, 0.65, 0.8)); vec3 N = normalize(wn);
  float dif = 0.55 + 0.45*max(dot(N, L), 0.);
  vec3 col;
  if (front > 0.5){
    col = mix(mix(texture(raw, uv).rgb, texture(atlas, uv).rgb, tk), texture(targ, uv).rgb, ov);   // real photos while building, the face at the end
    vec2 g = min(lp.xy, 1.-lp.xy);
    col *= mix(0.74, 1.0, smoothstep(0.0, 0.06, min(g.x, g.y)));
    col *= mix(dif, 1.0, 0.6);
  } else {
    col = textureLod(raw, uv, 5.).rgb * 0.38 * dif + vec3(0.02,0.02,0.05);
    float e = (abs(N.x) > 0.5) ? min(lp.y, 1.-lp.y) : min(lp.x, 1.-lp.x);
    col += vec3(1.0, 0.8, 0.45) * smoothstep(0.06, 0.0, e) * 0.25;           // a golden edge on every tile
  }
  col += vec3(1.0, 0.86, 0.6) * exp(-max(age, 0.)/0.22) * step(0., age) * 0.6;   // a flash as it lands on the beat
  o = vec4(col, 1.);
}"""


def cube():
    F = []

    def quad(a, b, c, d, n, f):
        for v in (a, b, c, a, c, d):
            F.extend([*v, *n, f])
    quad((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1), (0, 0, 1), 1)
    quad((1, 0, 0), (1, 0, 1), (1, 1, 1), (1, 1, 0), (1, 0, 0), 0)
    quad((0, 0, 1), (0, 0, 0), (0, 1, 0), (0, 1, 1), (-1, 0, 0), 0)
    quad((0, 1, 1), (1, 1, 1), (1, 1, 0), (0, 1, 0), (0, 1, 0), 0)
    quad((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1), (0, -1, 0), 0)
    return np.array(F, "f4")


def persp(fovy, aspect, near, far):
    f = 1 / math.tan(math.radians(fovy) / 2)
    return np.array([[f / aspect, 0, 0, 0], [0, f, 0, 0], [0, 0, (far + near) / (near - far), 2 * far * near / (near - far)], [0, 0, -1, 0]], "f4")


def look(eye, tgt):
    eye, tgt = np.array(eye, "f4"), np.array(tgt, "f4")
    f = tgt - eye; f /= np.linalg.norm(f)
    s = np.cross(f, np.array((0, 1, 0), "f4")); s /= np.linalg.norm(s); u = np.cross(s, f)
    m = np.eye(4, dtype="f4"); m[0, :3], m[1, :3], m[2, :3] = s, u, -f
    m[:3, 3] = -m[:3, :3] @ eye
    return m


# ───────────────────────────── the dream behind the wall ─────────────────────────────
def dream_backdrop():
    """midnight teal fading to plum, gold and rose bokeh, soft beams of light, a few stars"""
    yy, xx = np.mgrid[0:H, 0:W].astype("f4"); v = yy / H
    bg = np.array([10, 26, 34], "f4") * (1 - v[..., None]) + np.array([22, 14, 32], "f4") * v[..., None]
    bg += np.exp(-(((xx - W * 0.5) / (W * 0.75)) ** 2 + ((yy - H * 0.38) / (H * 0.42)) ** 2))[..., None] * np.array([44, 34, 36], "f4")
    for ang, wd, a in ((0.42, 70, 0.30), (0.52, 120, 0.22), (0.63, 55, 0.25), (0.72, 95, 0.16)):
        d = (xx - 120) * math.cos(ang) - (yy + 200) * math.sin(ang)
        bg += (np.exp(-(d / wd) ** 2) * np.clip(1 - yy / (H * 0.95), 0, 1))[..., None] * np.array([255, 214, 160], "f4") * a * 0.45
    lay = np.zeros((H // 2, W // 2, 3), "f4"); rs = np.random.RandomState(11)
    cols = [(255, 196, 120), (255, 150, 160), (255, 222, 180), (120, 200, 210), (255, 170, 110)]
    for _ in range(38):
        x, y, r = rs.rand() * W / 2, rs.rand() * H / 2, 6 + rs.rand() ** 2 * 42
        c = np.array(cols[rs.randint(len(cols))], "f4") * (0.10 + 0.22 * rs.rand())
        tmp = np.zeros_like(lay)
        cv2.circle(tmp, (int(x), int(y)), int(r), tuple(float(k) for k in c), -1, lineType=cv2.LINE_AA)
        cv2.circle(tmp, (int(x), int(y)), int(r), tuple(float(k) * 1.4 for k in c), 2, lineType=cv2.LINE_AA)
        lay = np.maximum(lay, cv2.GaussianBlur(tmp, (0, 0), 1.5 + rs.rand() * 4))
    bg += cv2.resize(lay, (W, H))
    rs = np.random.RandomState(5)
    for _ in range(500):
        b = rs.rand() ** 3 * 200 + 20
        cv2.circle(bg, (int(rs.rand() * W), int(rs.rand() * H)), 1, (b, b * 0.92, b * 0.8), -1, lineType=cv2.LINE_AA)
    vig = 1 - 0.55 * (((xx - W / 2) / W) ** 2 + ((yy - H / 2) / H) ** 2) * 2.4
    return np.clip(bg * vig[..., None], 0, 255)


def bloom(a, thresh=190, sigma=22, strength=0.5):
    lum = a.mean(axis=2, keepdims=True)
    b = np.clip(a * np.clip((lum - thresh) / (255 - thresh), 0, 1), 0, 255)
    sm = cv2.GaussianBlur(cv2.resize(b, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), sigma / 4)
    return np.clip(a + cv2.resize(sm, (W, H)) * strength, 0, 255)


# ───────────────────────────── the film ─────────────────────────────
class Wrap:
    def __init__(self, photos, face, music, seconds):
        self.T = seconds
        atlas, raw, target = build_mosaic(photos, face)
        beats, self.hits = find_beats(music, seconds)
        self.t_flat = seconds - 4.0
        eye = (int(CH * 0.36), int(CW * 0.6))                   # the build starts near her eye
        self.land = schedule(beats, self.hits, 0.6, self.t_flat, eye)
        self.ex, self.ey = eye[1] + 0.5, CH - 1 - eye[0] + 0.5
        ctx = self.ctx = moderngl.create_standalone_context(backend="egl") if os.name != "nt" else moderngl.create_standalone_context()
        self.ms = ctx.framebuffer(color_attachments=[ctx.renderbuffer((W, H), 4, samples=4)], depth_attachment=ctx.depth_renderbuffer((W, H), samples=4))
        self.fbo = ctx.framebuffer(color_attachments=[ctx.texture((W, H), 4)])

        def tex(a):
            t = ctx.texture((a.shape[1], a.shape[0]), 3, np.ascontiguousarray(a[::-1]).tobytes())
            t.build_mipmaps(); t.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR); t.anisotropy = 16
            return t
        self.ta, self.tt, self.tr = tex(atlas), tex(target), tex(raw)
        inst = []
        for j in range(CH):
            for i in range(CW):
                r = random.Random(j * 131 + i)
                inst.append((i, CH - 1 - j, self.land[j, i], r.random(), r.random(), r.random(), r.random()))
        self.prog = ctx.program(vertex_shader=TILE_VS, fragment_shader=TILE_FS)
        self.vao = ctx.vertex_array(self.prog, [(ctx.buffer(cube().tobytes()), "3f 3f 1f", "p", "n", "isfront"),
                                                (ctx.buffer(np.array(inst, "f4").tobytes()), "2f 1f 4f/i", "cell", "lt", "rnd")])
        self.sky = dream_backdrop()
        cx, cy = CW / 2, CH / 2 - 4.0
        df = (CW / 2 + 1.5) / (W / H) / math.tan(math.radians(15))
        T, ex, ey = self.T, self.ex, self.ey
        # the camera: close on the first tiles, drifting back as the wall grows, then square on to the face
        self.keys = [
            (0.0, (ex + 0.5, ey - 0.5, 5.5), (ex, ey, 0), 52),
            (T * 0.22, (ex + 2.0, ey - 1.5, 8.5), (ex - 0.5, ey - 0.5, 0), 50),
            (T * 0.40, (ex + 7, ey - 4, 14), (ex - 2, ey - 2.5, 0), 48),
            (T * 0.55, (ex - 6, ey - 9, 20), (ex - 3, ey - 7, 0), 46),
            (T * 0.68, (cx - 14, cy - 3, 36), (cx - 1, cy, 0), 43),
            (self.t_flat + 0.5, (cx, cy, df), (cx, cy, 0), 30),
            (T, (cx, cy, df * 0.95), (cx, cy, 0), 30),
        ]

    def cam(self, t):
        K = self.keys
        for a, b in zip(K, K[1:]):
            if a[0] <= t <= b[0]:
                u = (t - a[0]) / (b[0] - a[0]); u = eio(u) * 0.6 + u * 0.4
                mix = lambda p, q: np.array(p) * (1 - u) + np.array(q) * u
                return mix(a[1], b[1]), mix(a[2], b[2]), a[3] * (1 - u) + b[3] * u
        return np.array(K[-1][1]), np.array(K[-1][2]), K[-1][3]

    def frame(self, t):
        eye, tgt, fov = self.cam(t)
        vp = persp(fov, W / H, 0.3, 800) @ look(eye, tgt)
        self.ms.use(); self.ctx.clear(0, 0, 0, 0); self.ctx.enable(moderngl.DEPTH_TEST)
        p = self.prog
        p["vp"].write(vp.T.tobytes()); p["t"].value = t
        p["flatk"].value = eio((t - self.t_flat) / 0.75)                       # the wall settles flat...
        p["tk"].value = sstep(self.t_flat - 1.0, self.t_flat + 0.5, t)
        p["ov"].value = 0.48 * sstep(self.t_flat + 0.4, self.t_flat + 1.8, t)   # ...and becomes the face
        p["atlas"].value = 0; p["targ"].value = 1; p["raw"].value = 2; self.ta.use(0); self.tt.use(1); self.tr.use(2)
        self.vao.render(moderngl.TRIANGLES, instances=CW * CH)
        self.ctx.copy_framebuffer(self.fbo, self.ms)
        rgba = np.frombuffer(self.fbo.color_attachments[0].read(), "u1").reshape(H, W, 4)[::-1].astype("f4")
        a = np.clip(rgba[..., 3:4] / 255 * 4, 0, 1)
        sky = np.roll(self.sky, -int(t * 5), axis=0)
        out = sky * (1 - a) + rgba[..., :3] * a
        fl = sum(math.exp(-max(t - h, 0) / 0.18) * (t >= h) for h in self.hits)
        out = bloom(out * (1 + 0.15 * fl), 190, 22, 0.45 + 0.4 * fl)
        if t < 0.4:
            out *= t / 0.4
        return out.astype("u1")


def main():
    ap = argparse.ArgumentParser(description="wrap of 2026: your year, built tile by tile")
    ap.add_argument("--photos", required=True, help="folder with your photos of the year (30+ looks best)")
    ap.add_argument("--face", required=True, help="the photo that the tiles turn into")
    ap.add_argument("--music", help="song for the beat (mp3/wav)")
    ap.add_argument("--seconds", type=float, default=18.0)
    ap.add_argument("--out", default="wrap_of_2026.mp4")
    ap.add_argument("--still", type=float, help="save one frame at this second instead of the video")
    a = ap.parse_args()
    photos = load_photos(a.photos)
    face = np.asarray(ImageOps.exif_transpose(Image.open(a.face)).convert("RGB"))
    film = Wrap(photos, face, a.music, a.seconds)
    if a.still is not None:
        Image.fromarray(film.frame(a.still)).save(f"still_{a.still}.png"); return
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"]
    if a.music:
        cmd += ["-i", a.music, "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-shortest"]
    cmd += ["-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart", a.out]
    pipe = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n = int(a.seconds * FPS)
    for i in range(n):
        pipe.stdin.write(film.frame(i / FPS).tobytes())
        if i % 60 == 0:
            print(f"frame {i}/{n}", flush=True)
    pipe.stdin.close(); pipe.wait(); print("saved", a.out)


if __name__ == "__main__":
    main()
