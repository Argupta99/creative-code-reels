"""
Every Light Was Waiting For You  —  a glowing sunset valley, made entirely in code
crafted by @arpita_techai

Python + ModernGL (OpenGL 3.3).  Everything you see is built here:
the land, the winding river with its reflection, the lavender mountains,
72,000 flowers, 220,000 blades of grass, cherry trees, pines, lotus with a golden shine,
lily pads, butterflies, rising lanterns, fireflies, falling petals and the cloud sea.

main.py opens it in a window.  render.py saves it as a video.
"""
import math, os
import numpy as np
import moderngl
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets")
rng = np.random.default_rng(2027)

# how heavy the world is: lower these on a slow laptop
QUALITY = dict(grass=220_000, flowers=72_000, blossoms_per_tree=1700, pines=4200, fireflies=5000,
               petals=2600, lanterns=420, butterflies=150)

DURATION = 14.0
SUN_ELEV = math.radians(4.4)
SUN_DIR = np.array([0.0, math.sin(SUN_ELEV), -math.cos(SUN_ELEV)], "f4")


# ───────────────────────────── the land ─────────────────────────────
def river_x(z):
    """where the river flows: it winds left and right on its way to the sunset"""
    return 7.0 * np.sin(z * 0.035) + 3.0 * np.sin(z * 0.083 + 1.0)


def value_noise(shape, cells, seed):
    import cv2
    r = np.random.default_rng(seed).random((cells[0] + 3, cells[1] + 3)).astype("f4")
    big = cv2.resize(r, (shape[1] + (shape[1] * 3) // cells[1], shape[0] + (shape[0] * 3) // cells[0]), interpolation=cv2.INTER_CUBIC)
    return big[:shape[0], :shape[1]]


def fbm(shape, base, seed, octaves=5):
    out = np.zeros(shape, "f4"); amp, tot = 1.0, 0.0
    for o in range(octaves):
        c = (max(2, int(base[0] * 2 ** o)), max(2, int(base[1] * 2 ** o)))
        out += amp * value_noise(shape, c, seed + o); tot += amp; amp *= 0.5
    return out / tot


X0, X1, Z0, Z1 = -190.0, 190.0, 70.0, -700.0
NX, NZ = 460, 900


def build_heightfield():
    xs = np.linspace(X0, X1, NX, dtype="f4"); zs = np.linspace(Z0, Z1, NZ, dtype="f4")
    X, Z = np.meshgrid(xs, zs)
    ad = np.abs(X - river_x(Z))
    rw = 8.0
    n1 = fbm(X.shape, (12, 8), 11, 4); n2 = fbm(X.shape, (6, 4), 23, 6); n3 = fbm(X.shape, (4, 6), 37, 4)
    k = np.clip(ad / rw, 0, 1)
    bed = -5.5 * (1 - k ** 2) + 0.35 * k ** 4
    bank = 0.35 + 0.03 * np.maximum(ad - rw, 0) ** 1.3 + 0.9 * (n1 - 0.5) * np.clip((ad - rw) / 6, 0, 1)
    h = np.where(ad < rw, bed, bank)
    s = lambda a, b, x: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1))
    h += 26 * s(22, 90, ad) * (0.45 + 0.75 * n2)                      # hills on both sides
    ridge = 1 - np.abs(n3 * 2 - 1)
    far = s(-380, -620, Z)
    h += far * (30 + 110 * ridge ** 1.3 * (0.4 + n2)) * (0.25 + 0.75 * s(10, 90, ad))   # the far mountains
    return xs, zs, X, Z, h.astype("f4"), ad.astype("f4")


def height_at(xs, zs, H, x, z):
    fx = (x - X0) / (X1 - X0) * (NX - 1); fz = (z - Z0) / (Z1 - Z0) * (NZ - 1)
    fx = np.clip(fx, 0, NX - 1.001); fz = np.clip(fz, 0, NZ - 1.001)
    i, j = fx.astype(int), fz.astype(int); u, v = fx - i, fz - j
    return (H[j, i] * (1 - u) * (1 - v) + H[j, i + 1] * u * (1 - v) + H[j + 1, i] * (1 - u) * v + H[j + 1, i + 1] * u * v).astype("f4")


# ───────────────────────────── camera ─────────────────────────────
def perspective(fovy, aspect, near, far):
    f = 1 / math.tan(math.radians(fovy) / 2)
    return np.array([[f / aspect, 0, 0, 0], [0, f, 0, 0], [0, 0, (far + near) / (near - far), 2 * far * near / (near - far)], [0, 0, -1, 0]], "f4")


def look_at(eye, target, roll=0.0):
    eye, target = np.array(eye, "f4"), np.array(target, "f4")
    f = target - eye; f /= np.linalg.norm(f)
    up = np.array([math.sin(roll), math.cos(roll), 0], "f4")
    s = np.cross(f, up); s /= np.linalg.norm(s); u = np.cross(s, f)
    m = np.eye(4, dtype="f4"); m[0, :3], m[1, :3], m[2, :3] = s, u, -f
    m[:3, 3] = -m[:3, :3] @ eye
    return m


def rx(z): return float(river_x(np.float32(z)))


# the journey, written along the river: (time, distance down the valley z, sideways offset, height, look ahead, look up/down)
KEYS = [
    (0.0, 34.0, 0.0, 104.0, 150.0, -66.0),       # falling through the clouds
    (1.6, 8.0, 0.0, 60.0, 140.0, -52.0),
    (4.0, -40.0, 3.5, 13.0, 90.0, -10.0),
    (6.4, -76.0, 0.0, 1.6, 30.0, -0.5),          # skimming the golden lotus
    (9.0, -110.0, -1.0, 1.5, 30.0, -0.8),
    (11.5, -150.0, 1.0, 3.5, 40.0, 0.5),
    (14.0, -190.0, 0.0, 7.0, 60.0, 2.0),         # rising to meet the sunset
]


def _cr(p0, p1, p2, p3, u):
    return 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)


def camera_at(t):
    t = min(max(t, 0.0), KEYS[-1][0])
    ts = [k[0] for k in KEYS]
    i = max(0, min(len(KEYS) - 2, int(np.searchsorted(ts, t, "right")) - 1))
    u = (t - ts[i]) / (ts[i + 1] - ts[i])
    g = lambda j: np.array(KEYS[max(0, min(len(KEYS) - 1, j))][1:], "f4")
    z, off, y, ahead, dy = _cr(g(i - 1), g(i), g(i + 1), g(i + 2), u)
    pos = np.array([rx(z) + off, y, z], "f4")
    zt = z - ahead
    tgt = np.array([rx(zt) + off, y + dy, zt], "f4")
    return pos, tgt, 0.035 * math.sin(t * 0.6)


def smooth(a, b, x):
    k = min(1.0, max(0.0, (x - a) / (b - a))); return k * k * (3 - 2 * k)


def dusk_at(t):          # the sun slowly sinks into a pinker light
    return 0.12 * smooth(0, 14, t)


# ───────────────────────────── shaders ─────────────────────────────
COMMON = """
#version 330
uniform sampler2D sky_tex;
uniform vec3 sun_dir; uniform float dusk; uniform float time; uniform vec3 cam_pos;
float hash(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float noise(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.0-2.0*f);
  return mix(mix(hash(i), hash(i+vec2(1,0)), f.x), mix(hash(i+vec2(0,1)), hash(i+vec2(1,1)), f.x), f.y); }
float fbm(vec2 p){ float s = 0.0, a = 0.5; for(int i=0;i<5;i++){ s += a*noise(p); p = p*2.03 + 7.1; a *= 0.5; } return s; }
// the painted sunset sky wrapped around the world
vec3 sky(vec3 d){
  float yaw = atan(d.x, -d.z);
  float el = asin(clamp(d.y, -1.0, 1.0));
  float u = 0.5 + yaw / radians(150.0);
  u = 1.0 - abs(mod(u, 2.0) - 1.0);
  float v = 1.0 - clamp((el + radians(7.5) * dusk) / radians(38.0), 0.0, 1.0);
  vec3 c = textureLod(sky_tex, vec2(u, v), 6.0 * smoothstep(radians(18.0), radians(40.0), el)).rgb;
  c = mix(c, vec3(0.42, 0.30, 0.62), smoothstep(radians(26.0), radians(60.0), el));
  float s = max(dot(d, sun_dir), 0.0);
  c += vec3(1.0, 0.62, 0.32) * (pow(s, 80.0) * 0.45 + pow(s, 8.0) * 0.1) * (1.0 - dusk);
  return c;
}
vec3 horizon(vec3 d){ return sky(normalize(vec3(d.x, 0.03, d.z))); }
vec3 apply_fog(vec3 c, vec3 wp){
  vec3 v = wp - cam_pos; float dist = length(v); vec3 d = v / dist;
  float f = 1.0 - exp(-dist * 0.0036);
  float mist = exp(-max(wp.y - 1.0, 0.0) * 0.12) * (1.0 - exp(-dist * 0.012)) * 0.55;
  vec3 hz = horizon(d);
  vec3 fc = mix(hz, vec3(dot(hz, vec3(0.33))) * vec3(1.0, 0.72, 1.05), 0.35) * 0.9 + vec3(1.0, 0.55, 0.35) * pow(max(dot(d, sun_dir), 0.0), 12.0) * 0.25;
  return mix(c, fc, clamp(f + mist, 0.0, 1.0));
}
"""

SKY_VS = "#version 330\nin vec2 in_pos; out vec2 ndc; void main(){ ndc = in_pos; gl_Position = vec4(in_pos, 0.9999, 1.0); }"
SKY_FS = COMMON + """
in vec2 ndc; uniform mat4 inv_vp; out vec4 frag;
void main(){
  vec4 a = inv_vp * vec4(ndc, -1.0, 1.0), b = inv_vp * vec4(ndc, 1.0, 1.0);
  frag = vec4(sky(normalize(b.xyz / b.w - a.xyz / a.w)), 1.0);
}
"""

TERRAIN_VS = """
#version 330
in vec3 in_pos; in vec3 in_nrm; in float in_ad;
uniform mat4 vp;
out vec3 wp; out vec3 nrm; out float ad;
void main(){ wp = in_pos; nrm = in_nrm; ad = in_ad; gl_Position = vp * vec4(in_pos, 1.0); }
"""
TERRAIN_FS = COMMON + """
in vec3 wp; in vec3 nrm; in float ad; uniform float clip_below; out vec4 frag;
void main(){
  if (clip_below > 0.5 && wp.y < -0.05) discard;
  vec3 n = normalize(nrm);
  float slope = 1.0 - n.y;
  float nz = fbm(wp.xz * 0.15), fine = noise(wp.xz * 2.3);
  vec3 grass = mix(vec3(0.16, 0.25, 0.07), vec3(0.45, 0.46, 0.13), nz);
  float flw = smoothstep(0.62, 0.7, noise(wp.xz * 1.7) * 0.6 + nz * 0.5) * (1.0 - smoothstep(10.0, 55.0, ad));
  grass = mix(grass, mix(vec3(1.0, 0.45, 0.62), vec3(1.0, 0.78, 0.86), fine), flw * 0.8);   // the far meadow is painted with flowers
  vec3 rock = mix(vec3(0.28, 0.22, 0.34), vec3(0.45, 0.36, 0.46), fine);
  vec3 alb = mix(grass, rock, smoothstep(0.25, 0.5, slope + 0.15 * nz));
  alb = mix(alb, vec3(1.0, 0.9, 0.93), smoothstep(52.0, 64.0, wp.y + 8.0 * nz) * (1.0 - smoothstep(0.55, 0.8, slope)));   // snow
  float bed = 1.0 - smoothstep(-0.4, 0.2, wp.y);
  alb = mix(alb, mix(vec3(0.30, 0.27, 0.20), vec3(0.55, 0.48, 0.36), smoothstep(0.5, 0.8, noise(wp.xz * 3.0))), bed);
  // backlit by the sunset: soft wrap light, lavender sky fill, golden rim on every crest
  float wrap = pow(clamp(dot(n, sun_dir) * 0.5 + 0.5, 0.0, 1.0), 2.0);
  vec3 v = normalize(cam_pos - wp);
  vec3 c = alb * (vec3(0.40, 0.33, 0.52) * (0.6 + 0.4 * n.y) + vec3(1.0, 0.64, 0.45) * wrap * 0.62) * (1.0 - 0.55 * dusk);
  float rim = pow(1.0 - max(dot(n, v), 0.0), 3.0) * max(dot(-v, sun_dir), 0.0);
  c += vec3(1.0, 0.6, 0.3) * rim * 0.55;
  frag = vec4(apply_fog(c, wp), 1.0);
}
"""

SOLID_VS = """
#version 330
in vec3 in_pos; in vec3 in_nrm; in vec3 in_col;
uniform mat4 vp; out vec3 wp; out vec3 nrm; out vec3 col;
void main(){ wp = in_pos; nrm = in_nrm; col = in_col; gl_Position = vp * vec4(in_pos, 1.0); }
"""
SOLID_FS = COMMON + """
in vec3 wp; in vec3 nrm; in vec3 col; uniform float clip_below; out vec4 frag;
void main(){
  if (clip_below > 0.5 && wp.y < -0.05) discard;
  vec3 n = normalize(nrm); vec3 v = normalize(cam_pos - wp);
  float wrap = pow(clamp(dot(n, sun_dir) * 0.5 + 0.5, 0.0, 1.0), 2.0);
  vec3 c = col * (vec3(0.42, 0.34, 0.52) * (0.6 + 0.4 * n.y) + vec3(1.0, 0.66, 0.42) * wrap * 0.6) * (1.0 - 0.5 * dusk);
  c += vec3(1.0, 0.58, 0.3) * pow(1.0 - abs(dot(n, v)), 3.0) * max(dot(-v, sun_dir), 0.0) * 0.9;
  frag = vec4(apply_fog(c, wp), 1.0);
}
"""

GRASS_VS = """
#version 330
in vec3 in_base; in vec4 in_blade;   // height, width, angle, phase
uniform mat4 vp; uniform float time;
out vec3 wp; out float h01; out float shade;
void main(){
  int k = gl_VertexID;
  float side = (k == 0) ? -1.0 : (k == 1 ? 1.0 : 0.0);
  float tip = (k == 2) ? 1.0 : 0.0;
  vec3 dir = vec3(cos(in_blade.z), 0.0, sin(in_blade.z));
  float wind = sin(time * 1.9 + in_base.x * 0.35 + in_base.z * 0.22 + in_blade.w) * 0.22 + 0.12;
  vec3 p = in_base + dir * side * in_blade.y + vec3(wind * 0.6, 1.0, wind * 0.3) * tip * in_blade.x;
  wp = p; h01 = tip; shade = fract(in_blade.w * 3.7);
  gl_Position = vp * vec4(p, 1.0);
}
"""
GRASS_FS = COMMON + """
in vec3 wp; in float h01; in float shade; out vec4 frag;
void main(){
  vec3 base = mix(vec3(0.07, 0.13, 0.04), vec3(0.14, 0.2, 0.05), shade);
  vec3 tipc = mix(vec3(0.75, 0.62, 0.2), vec3(1.0, 0.72, 0.35), shade);   // sun shining through the tips
  vec3 c = mix(base, tipc, pow(clamp(h01, 0.0, 1.0), 1.6)) * 0.85 * (1.0 - 0.5 * dusk);
  frag = vec4(apply_fog(c, wp), 1.0);
}
"""

# flower heads: each one a painted flower facing the sunset sky, swaying on its stem
FLOWER_VS = """
#version 330
in vec2 in_corner;
in vec3 i_pos; in vec4 i_p;   // size, spin, phase, hue
uniform mat4 vp; uniform float time; uniform float stem;
out vec2 uv; out vec3 wp; out float hue; out float isstem;
void main(){
  float sway = sin(time * 1.7 + i_pos.x * 0.4 + i_pos.z * 0.3 + i_p.z) * 0.08 + 0.04;
  vec3 head = i_pos + vec3(sway, 0.0, sway * 0.4);
  vec3 p;
  if (stem > 0.5) {
    vec3 bottom = vec3(i_pos.x, i_pos.y - 0.9 * (0.6 + i_p.x), i_pos.z);
    p = mix(bottom, head, in_corner.y * 0.5 + 0.5) + vec3(in_corner.x * 0.012, 0.0, 0.0);
    isstem = 1.0;
  } else {
    vec3 n = normalize(vec3(0.25 * sin(i_p.y * 3.0), 1.0, 0.75 + 0.25 * cos(i_p.y * 5.0)));
    vec3 a = normalize(cross(n, vec3(0.0, 0.0, 1.0) + vec3(0.3 * sin(i_p.y), 0.0, 0.0)));
    vec3 b = cross(n, a);
    float c = cos(i_p.y), s = sin(i_p.y);
    vec2 q = vec2(c * in_corner.x - s * in_corner.y, s * in_corner.x + c * in_corner.y);
    p = head + (a * q.x + b * q.y) * i_p.x;
    isstem = 0.0;
  }
  uv = in_corner * 0.5 + 0.5; wp = p; hue = i_p.w;
  gl_Position = vp * vec4(p, 1.0);
}
"""
FLOWER_FS = COMMON + """
in vec2 uv; in vec3 wp; in float hue; in float isstem; uniform sampler2D tex; out vec4 frag;
vec3 tint(vec3 c, float h){
  // one painted cosmos becomes pink, white, lavender and magenta flowers
  if (h < 0.25) return c;
  if (h < 0.45) return mix(c, vec3(dot(c, vec3(0.35))) * vec3(1.15, 1.05, 1.1) + 0.25, 0.8);
  if (h < 0.65) return c * vec3(0.78, 0.75, 1.25);
  if (h < 0.85) return c * vec3(1.05, 0.55, 0.85);
  return c * vec3(1.15, 0.85, 0.7);
}
void main(){
  vec3 c; float a;
  if (isstem > 0.5) { c = vec3(0.12, 0.2, 0.06); a = 1.0; }
  else {
    vec4 t = texture(tex, uv); a = t.a; if (a < 0.4) discard;
    c = tint(t.rgb, hue) * 1.05 * 0.82 * (1.0 - 0.45 * dusk) + vec3(1.0, 0.6, 0.35) * 0.06;   // warm evening light
  }
  frag = vec4(apply_fog(c, wp), a);
}
"""

# billboards: lotus, cherry blossom clusters, lanterns, falling petals
SPRITE_VS = """
#version 330
in vec2 in_corner;
in vec3 i_pos; in vec4 i_p;    // size, spin, phase, extra
uniform mat4 vp; uniform vec3 cam_right; uniform vec3 cam_up; uniform float time; uniform int kind;
out vec2 uv; out vec3 wp; out float glow; out float ph;
void main(){
  vec3 p = i_pos; float sz = i_p.x; float ang = i_p.y; glow = 0.0; ph = i_p.z;
  vec3 R = cam_right, U = cam_up;
  if (kind == 0) {                // lotus: stands upright on the water
    U = vec3(0.0, 1.0, 0.0); R = normalize(vec3(cam_right.x, 0.0, cam_right.z)); ang = 0.0;
    p.y += 0.04 * sin(time * 1.2 + ph * 6.0);
  } else if (kind == 1) {         // cherry blossom
    p += 0.06 * vec3(sin(time * 1.1 + ph * 9.0), cos(time * 0.9 + ph * 7.0), 0.0);
    ang += sin(time + ph * 5.0) * 0.3;
  } else if (kind == 2) {         // lantern: rises slowly, glows
    float rise = mod(time * (0.55 + 0.5 * fract(ph * 7.3)) + ph * 40.0, 42.0);
    p.y += rise; p.x += 0.6 * sin(time * 0.4 + ph * 11.0); ang = 0.05 * sin(time + ph * 5.0);
    U = vec3(0.0, 1.0, 0.0); R = normalize(vec3(cam_right.x, 0.0, cam_right.z));
    glow = 1.0 - smoothstep(30.0, 42.0, rise);
  } else if (kind == 3) {         // petal: drifting down through the air
    float fall = mod(time * 0.9 + ph * 20.0, 20.0);
    p += vec3(sin(time * 0.7 + ph * 13.0) * 1.5 + fall * 0.4, -fall, cos(time * 0.5 + ph * 9.0) * 0.8);
    ang = time * (1.0 + ph) + ph * 6.0;
    R *= abs(sin(time * 2.0 + ph * 8.0)) * 0.7 + 0.3;
  }
  float c = cos(ang), s = sin(ang);
  vec2 q = vec2(c * in_corner.x - s * in_corner.y, s * in_corner.x + c * in_corner.y);
  vec3 w = p + (R * q.x + U * q.y) * sz;
  if (kind == 0) w = p + (R * in_corner.x + U * (in_corner.y * 0.66 + 0.5)) * sz;
  uv = in_corner * 0.5 + 0.5; uv.y = 1.0 - uv.y; wp = w;
  gl_Position = vp * vec4(w, 1.0);
}
"""
SPRITE_FS = COMMON + """
in vec2 uv; in vec3 wp; in float glow; in float ph; uniform sampler2D tex; uniform int kind; uniform float clip_below; out vec4 frag;
void main(){
  if (clip_below > 0.5 && wp.y < -0.02) discard;
  vec4 t = texture(tex, uv);
  if (kind == 2) {
    vec3 c = t.rgb * (1.4 + 0.15 * sin(time * 6.0 + ph * 30.0));
    vec2 d = uv - vec2(0.5, 0.62); float halo = exp(-dot(d, d) * 9.0) * 0.55 * glow;
    float a = t.a * glow;
    frag = vec4(c * a + vec3(1.0, 0.55, 0.25) * halo, a);
    return;
  }
  if (t.a < 0.35) discard;
  float gold = 0.0;
  if (kind == 0) {
    // golden shine: glowing petal edges + a sparkle that travels over each flower
    float a2 = texture(tex, uv + vec2(0.012, 0.0)).a + texture(tex, uv - vec2(0.012, 0.0)).a + texture(tex, uv + vec2(0.0, 0.012)).a + texture(tex, uv - vec2(0.0, 0.012)).a;
    float edge = clamp((t.a * 4.0 - a2) * 1.6, 0.0, 1.0);
    float sweep = pow(max(0.0, sin((uv.x + uv.y) * 6.0 - time * 1.6 + ph * 12.0)), 18.0);
    vec2 cell = floor(uv * 14.0); float sp = hash(cell + floor(time * 1.5 + ph * 9.0));
    float spark = step(0.94, sp) * smoothstep(0.35, 0.0, length(fract(uv * 14.0) - 0.5));
    gold = edge * 1.1 + sweep * 0.55 * t.a + spark * 1.6;
  }
  vec3 c = (t.rgb * (kind == 1 ? 1.0 : 0.9) + vec3(1.0, 0.55, 0.4) * 0.05) * (1.0 - 0.45 * dusk);
  if (kind == 3) c *= 1.2;
  c += vec3(1.0, 0.78, 0.38) * gold * 1.4;
  frag = vec4(apply_fog(c, wp), 1.0);
}
"""

# lily pads floating on the river
PAD_VS = """
#version 330
in vec2 in_corner; in vec3 i_pos; in vec4 i_p;
uniform mat4 vp; uniform float time; out vec2 q; out vec3 wp; out float rot;
void main(){
  float a = i_p.y; vec2 c = vec2(cos(a) * in_corner.x - sin(a) * in_corner.y, sin(a) * in_corner.x + cos(a) * in_corner.y);
  vec3 p = i_pos + vec3(c.x, 0.0, c.y) * i_p.x; p.y += 0.02 * sin(time * 1.3 + i_p.z * 9.0);
  q = in_corner; wp = p; rot = i_p.z; gl_Position = vp * vec4(p, 1.0);
}
"""
PAD_FS = COMMON + """
in vec2 q; in vec3 wp; in float rot; out vec4 frag;
void main(){
  float r = length(q); float ang = atan(q.y, q.x);
  if (r > 1.0 || (abs(ang) < 0.18 && r > 0.05)) discard;
  float veins = 0.5 + 0.5 * cos(ang * 18.0);
  vec3 c = mix(vec3(0.12, 0.25, 0.1), vec3(0.3, 0.42, 0.15), 0.5 * veins * r + 0.3 * rot);
  c += vec3(1.0, 0.65, 0.35) * smoothstep(0.85, 1.0, r) * 0.5;      // golden edge in the sunset
  frag = vec4(apply_fog(c, wp), 1.0);
}
"""

# butterflies: two painted wings that really flap
BFLY_VS = """
#version 330
in vec2 in_corner; in vec3 i_pos; in vec4 i_p;  // size, heading, phase, wing(-1 left, +1 right)
uniform mat4 vp; uniform float time; out vec2 uv; out vec3 wp;
void main(){
  float ph = i_p.z;
  float tt = time * (0.5 + 0.3 * fract(ph * 3.1)) + ph * 30.0;
  vec3 c = i_pos + vec3(3.0 * sin(tt * 0.7), 0.6 * sin(tt * 1.3), 3.0 * cos(tt * 0.5) - time * 1.2);
  float head = atan(cos(tt * 0.7) * 0.7, -sin(tt * 0.5) * 0.5 - 1.2);
  float flap = sin(time * 13.0 + ph * 50.0) * 0.95 + 0.15;
  float side = i_p.w, wx = in_corner.x * 0.5 + 0.5;
  vec3 local = vec3(side * wx * cos(flap), wx * sin(flap), in_corner.y * 0.5) * i_p.x;
  float ch = cos(head), sh = sin(head);
  vec3 p = c + vec3(local.x * ch - local.z * sh, local.y, local.x * sh + local.z * ch);
  uv = vec2(0.5 + side * wx * 0.5, 0.5 - in_corner.y * 0.5); wp = p;
  gl_Position = vp * vec4(p, 1.0);
}
"""
BFLY_FS = COMMON + """
in vec2 uv; in vec3 wp; uniform sampler2D tex; out vec4 frag;
void main(){ vec4 t = texture(tex, uv); if (t.a < 0.35) discard; frag = vec4(t.rgb * 1.5, 1.0); }
"""

# the river: reflects the whole world, ripples, and a golden path of sunlight
WATER_VS = """
#version 330
in vec3 in_pos; uniform mat4 vp; out vec3 wp; void main(){ wp = in_pos; gl_Position = vp * vec4(in_pos, 1.0); }
"""
WATER_FS = COMMON + """
in vec3 wp; uniform sampler2D refl; uniform vec2 res; out vec4 frag;
void main(){
  vec2 st = gl_FragCoord.xy / res;
  vec3 v = normalize(wp - cam_pos);
  float n1 = noise(wp.xz * vec2(0.5, 1.2) + vec2(0.0, time * 0.45)), n2 = noise(wp.xz * vec2(1.9, 3.2) - vec2(time * 0.18, time * 0.8));
  vec3 n = normalize(vec3((n1 - 0.5) * 0.07 + (n2 - 0.5) * 0.04, 1.0, (n2 - 0.5) * 0.07));
  vec3 r = texture(refl, st + n.xz * 0.6 * vec2(0.6, 1.0)).rgb * 0.85;
  float fres = 0.12 + 0.8 * pow(1.0 - max(-v.y, 0.0), 4.0);
  vec3 c = mix(vec3(0.16, 0.12, 0.2), r, fres);
  float spec = pow(max(dot(n, normalize(sun_dir - v)), 0.0), 900.0) * 5.0 + pow(max(dot(reflect(v, n), sun_dir), 0.0), 160.0) * 0.5;
  c += vec3(1.0, 0.78, 0.5) * spec * (1.0 - 0.6 * dusk);
  frag = vec4(apply_fog(c, wp), 0.93);
}
"""

# fireflies: soft glowing points
GLOW_VS = """
#version 330
in vec3 i_pos; in vec3 i_col; in vec4 i_p;   // size(world), phase
uniform mat4 vp; uniform float time; uniform float px_scale;
out vec3 col; out float alpha;
void main(){
  float ph = i_p.y;
  vec3 p = i_pos + vec3(sin(time * 0.8 + ph * 17.0), 0.5 * sin(time * 1.1 + ph * 9.0), cos(time * 0.7 + ph * 13.0)) * 0.6;
  alpha = pow(0.5 + 0.5 * sin(time * 2.6 + ph * 40.0), 3.0);
  col = i_col;
  vec4 vpos = vp * vec4(p, 1.0);
  gl_Position = vpos;
  gl_PointSize = clamp(i_p.x * px_scale / max(vpos.w, 0.1), 1.0, 64.0);
}
"""
GLOW_FS = """
#version 330
in vec3 col; in float alpha; out vec4 frag;
void main(){ vec2 d = gl_PointCoord * 2.0 - 1.0; float r2 = dot(d, d); if (r2 > 1.0) discard;
  float g = exp(-r2 * 4.0) + 0.35 * exp(-r2 * 1.2); frag = vec4(col * g * alpha, 0.0); }
"""

# the cloud sea we fall through at the start
CLOUD_VS = """
#version 330
in vec3 in_pos; uniform mat4 vp; uniform float layer_y; uniform vec3 cam_pos; out vec3 wp;
void main(){ vec3 p = in_pos + vec3(cam_pos.x, layer_y, cam_pos.z); wp = p; gl_Position = vp * vec4(p, 1.0); }
"""
CLOUD_FS = COMMON + """
in vec3 wp; uniform float seed; uniform float fade; out vec4 frag;
void main(){
  vec2 q = wp.xz * 0.012 + vec2(seed * 3.1, seed * 1.7) + vec2(time * 0.01, 0.0);
  float d = fbm(q) * 1.2 + 0.3 * fbm(q * 3.0);
  float a = smoothstep(0.55, 0.9, d) * fade;
  vec3 v = normalize(wp - cam_pos);
  vec3 lit = mix(vec3(0.68, 0.48, 0.70), vec3(1.0, 0.72, 0.62), smoothstep(0.6, 1.1, d));
  lit += vec3(1.0, 0.6, 0.35) * pow(max(dot(v, sun_dir), 0.0), 5.0) * 0.6;
  lit = mix(lit, horizon(v), 1.0 - exp(-length(wp - cam_pos) * 0.0025));
  frag = vec4(lit * a, a);
}
"""

QUAD_VS = "#version 330\nin vec2 in_pos; out vec2 uv; void main(){ uv = in_pos * 0.5 + 0.5; gl_Position = vec4(in_pos, 0.0, 1.0); }"
BRIGHT_FS = """
#version 330
in vec2 uv; uniform sampler2D src; uniform float thr; out vec4 frag;
void main(){ vec3 c = texture(src, uv).rgb; if (any(isnan(c))) c = vec3(0.0); frag = vec4(min(max(c - thr, 0.0), vec3(20.0)), 1.0); }
"""
BLUR_FS = """
#version 330
in vec2 uv; uniform sampler2D src; uniform vec2 dir; out vec4 frag;
void main(){ float w[6] = float[](0.2, 0.18, 0.14, 0.1, 0.06, 0.03); vec3 s = texture(src, uv).rgb * w[0];
  for (int i = 1; i < 6; i++) { s += (texture(src, uv + dir * float(i)).rgb + texture(src, uv - dir * float(i)).rgb) * w[i]; }
  frag = vec4(s / 1.22, 1.0); }
"""
RAYS_FS = """
#version 330
in vec2 uv; uniform sampler2D src; uniform vec2 light; out vec4 frag;
void main(){ vec2 d = (light - uv) / 40.0; vec2 p = uv; vec3 s = vec3(0.0); float w = 1.0;
  for (int i = 0; i < 40; i++) { s += texture(src, p).rgb * w; w *= 0.965; p += d; }
  frag = vec4(s / 40.0, 1.0); }
"""
FINAL_FS = """
#version 330
in vec2 uv; uniform sampler2D scene, bloom1, bloom2, rays; uniform float time, cloud_in, fade_in, ray_amt; out vec4 frag;
void main(){
  vec3 c = texture(scene, uv).rgb; if (any(isnan(c))) c = vec3(0.5, 0.3, 0.35);
  c += texture(bloom1, uv).rgb * 0.35 + texture(bloom2, uv).rgb * 0.45 + texture(rays, uv).rgb * ray_amt;
  c = mix(c, vec3(1.0, 0.8, 0.78), cloud_in);
  c = c / (1.0 + c * 0.38) * 1.12;                                // soft film curve, highlights roll off gently
  c = pow(c, vec3(1.05, 1.0, 0.98));
  vec2 d = uv - 0.5; c *= 1.0 - 0.42 * dot(d * vec2(1.1, 0.85), d * vec2(1.1, 0.85));
  c += (fract(sin(dot(uv * 1000.0 + time, vec2(12.9898, 78.233))) * 43758.5453) - 0.5) * 0.014;
  frag = vec4(c * fade_in, 1.0);
}
"""


# ───────────────────────────── the world ─────────────────────────────
class Valley:
    def __init__(self, ctx, width=1080, height=1350, quality=None):
        self.ctx, self.W, self.H = ctx, width, height
        q = dict(QUALITY); q.update(quality or {})
        P = lambda vs, fs: ctx.program(vertex_shader=vs, fragment_shader=fs)
        self.p_sky, self.p_ter, self.p_solid, self.p_grass = P(SKY_VS, SKY_FS), P(TERRAIN_VS, TERRAIN_FS), P(SOLID_VS, SOLID_FS), P(GRASS_VS, GRASS_FS)
        self.p_flower, self.p_sprite, self.p_pad, self.p_bfly = P(FLOWER_VS, FLOWER_FS), P(SPRITE_VS, SPRITE_FS), P(PAD_VS, PAD_FS), P(BFLY_VS, BFLY_FS)
        self.p_water, self.p_glow, self.p_cloud = P(WATER_VS, WATER_FS), P(GLOW_VS, GLOW_FS), P(CLOUD_VS, CLOUD_FS)
        self.p_bright, self.p_blur, self.p_rays, self.p_final = P(QUAD_VS, BRIGHT_FS), P(QUAD_VS, BLUR_FS), P(QUAD_VS, RAYS_FS), P(QUAD_VS, FINAL_FS)
        self.world_progs = [self.p_sky, self.p_ter, self.p_solid, self.p_grass, self.p_flower, self.p_sprite, self.p_pad,
                            self.p_bfly, self.p_water, self.p_cloud, self.p_glow]
        self.tex = {k: self._load(k) for k in ["sky", "cosmos", "cherry", "lotus", "lantern", "butterfly"]}

        xs, zs, X, Z, Hh, AD = build_heightfield()
        self.xs, self.zs = xs, zs
        hat = lambda x, z: height_at(xs, zs, Hh, x, z)
        self._build_terrain(X, Z, Hh, AD)
        v = np.array([[X0, 0, Z0], [X1, 0, Z0], [X0, 0, Z1], [X1, 0, Z1]], "f4")
        self.water = ctx.vertex_array(self.p_water, [(self._ibuf(v), "3f", "in_pos")])
        self._build_pines(q["pines"], hat)
        self._build_cherry_trees(q["blossoms_per_tree"], hat)
        self._build_grass(q["grass"], hat)
        self._build_flowers(q["flowers"], hat)
        self._build_river_life()
        self._build_air_life(q, hat)
        v = np.array([[-900, 0, -900], [900, 0, -900], [-900, 0, 900], [900, 0, 900]], "f4")
        self.cloud = ctx.vertex_array(self.p_cloud, [(self._ibuf(v), "3f", "in_pos")])
        self._build_targets()
        self.proj = perspective(56.0, width / height, 0.1, 1400.0)

    # ── building ──
    def _load(self, name):
        im = Image.open(os.path.join(ASSETS, name + ".png"))
        im = im.convert("RGBA") if name != "sky" else im.convert("RGB")
        t = self.ctx.texture(im.size, len(im.getbands()), im.tobytes())
        t.build_mipmaps(); t.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR); t.anisotropy = 4.0
        t.repeat_x = t.repeat_y = False
        return t

    def _ibuf(self, arr): return self.ctx.buffer(np.ascontiguousarray(arr, "f4").tobytes())

    def _quad(self): return self._ibuf(np.array([[-1, -1], [1, -1], [-1, 1], [1, 1]], "f4"))

    def _build_terrain(self, X, Z, Hh, AD):
        gz, gx = np.gradient(Hh, self.zs, self.xs)
        N = np.stack([-gx, np.ones_like(Hh), -gz], -1); N /= np.linalg.norm(N, axis=-1, keepdims=True)
        V = np.concatenate([np.stack([X, Hh, Z], -1), N, AD[..., None]], -1).reshape(-1, 7).astype("f4")
        i = np.arange(NZ - 1)[:, None] * NX + np.arange(NX - 1)[None, :]
        I = np.stack([i, i + 1, i + NX, i + 1, i + NX + 1, i + NX], -1).reshape(-1).astype("i4")
        self.terrain = self.ctx.vertex_array(self.p_ter, [(self._ibuf(V), "3f 3f 1f", "in_pos", "in_nrm", "in_ad")], self.ctx.buffer(I.tobytes()))

    def _build_pines(self, n, hat):
        z = rng.uniform(Z1 + 40, Z0, n * 3); off = rng.uniform(16, 110, n * 3) * rng.choice([-1, 1], n * 3)
        x = river_x(z) + off; y = hat(x, z)
        keep = (y > 1.5) & (y < 70); x, z, y = x[keep][:n], z[keep][:n], y[keep][:n]
        ang = np.linspace(0, 2 * np.pi, 10)[:-1]; verts = []
        for xi, yi, zi in zip(x, y, z):
            hgt = rng.uniform(6, 14); rad = hgt * rng.uniform(0.2, 0.26)
            col = np.array([0.08, 0.17, 0.12]) * rng.uniform(0.8, 1.25)
            for lvl in range(3):                                   # three stacked cones
                b = yi + hgt * (0.15 + 0.25 * lvl); top = b + hgt * 0.45; r = rad * (1 - 0.28 * lvl)
                for a0, a1 in zip(ang, np.roll(ang, -1)):
                    am = (a0 + a1) / 2; n_ = np.array([math.cos(am), 0.55, math.sin(am)]); n_ /= np.linalg.norm(n_)
                    for p in ((xi + r * math.cos(a0), b, zi + r * math.sin(a0)), (xi + r * math.cos(a1), b, zi + r * math.sin(a1)), (xi, top, zi)):
                        verts.append((*p, *n_, *col))
        self.pines = self.ctx.vertex_array(self.p_solid, [(self._ibuf(np.array(verts)), "3f 3f 3f", "in_pos", "in_nrm", "in_col")])

    def _build_cherry_trees(self, per_tree, hat):
        trunks, blossoms = [], []
        zz = np.arange(-20, -330, -17.0) + rng.uniform(-5, 5, 19)
        for k, z in enumerate(zz):
            side = 1 if k % 2 else -1
            x = rx(z) + side * rng.uniform(11, 19); y = float(hat(np.float32(x), np.float32(z)))
            hgt = rng.uniform(5.5, 7.5); ends = []

            def limb(a, b, r0, r1):
                a, b = np.array(a), np.array(b); d = b - a; d /= np.linalg.norm(d)
                s = np.cross(d, [0, 0, 1.0]); s /= np.linalg.norm(s) + 1e-6; u = np.cross(d, s)
                for i in range(6):
                    t0, t1 = i / 6 * 2 * np.pi, (i + 1) / 6 * 2 * np.pi
                    q = lambda c, r, t: c + (s * math.cos(t) + u * math.sin(t)) * r
                    n0 = s * math.cos(t0) + u * math.sin(t0); n1 = s * math.cos(t1) + u * math.sin(t1)
                    for p, n_ in ((q(a, r0, t0), n0), (q(a, r0, t1), n1), (q(b, r1, t0), n0), (q(a, r0, t1), n1), (q(b, r1, t1), n1), (q(b, r1, t0), n0)):
                        trunks.append((*p, *n_, 0.22, 0.12, 0.1))
            fork = (x + rng.uniform(-0.5, 0.5), y + hgt * 0.45, z)
            limb((x, y - 0.3, z), fork, 0.38, 0.26)
            for j in range(5):
                a = j / 5 * 2 * np.pi + rng.uniform(-0.3, 0.3)
                e = (fork[0] + math.cos(a) * rng.uniform(2.2, 3.6), fork[1] + rng.uniform(1.6, 3.2), fork[2] + math.sin(a) * rng.uniform(2.2, 3.6))
                limb(fork, e, 0.2, 0.08); ends.append(e)
            for e in ends:                                          # a cloud of blossom around every branch tip
                m = per_tree // len(ends)
                d = rng.normal(0, 1, (m, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True)
                r = rng.uniform(0, 1, m) ** 0.5
                p = np.array(e)[None] + d * r[:, None] * np.array([2.6, 1.6, 2.6])[None] + np.array([0, 0.4, 0])
                blossoms.append(np.concatenate([p, np.stack([rng.uniform(0.16, 0.3, m), rng.uniform(0, 6.28, m), rng.random(m), np.zeros(m)], 1)], 1))
        self.trunks = self.ctx.vertex_array(self.p_solid, [(self._ibuf(np.array(trunks)), "3f 3f 3f", "in_pos", "in_nrm", "in_col")])
        B = np.concatenate(blossoms).astype("f4")
        self.blossoms, self.blossom_n = self._sprites(B), len(B)

    def _sprites(self, inst):
        return self.ctx.vertex_array(self.p_sprite, [(self._quad(), "2f", "in_corner"), (self._ibuf(inst), "3f 4f/i", "i_pos", "i_p")])

    def _bank_points(self, n, hat, lo=8.3, hi=36.0, z0=40.0, z1=-330.0, power=1.8):
        z = rng.uniform(z1, z0, n)
        d = lo + (hi - lo) * rng.random(n) ** power
        x = river_x(z) + d * rng.choice([-1, 1], n)
        return x.astype("f4"), hat(x, z), z.astype("f4")

    def _build_grass(self, n, hat):
        x, y, z = self._bank_points(n, hat, 8.0, 42.0, power=1.5)
        blade = np.stack([rng.uniform(0.35, 0.95, n), rng.uniform(0.025, 0.05, n), rng.uniform(0, 6.28, n), rng.uniform(0, 100, n)], 1)
        inst = np.concatenate([np.stack([x, y - 0.05, z], 1), blade], 1)
        self.grass = self.ctx.vertex_array(self.p_grass, [(self._ibuf(inst), "3f 4f/i", "in_base", "in_blade")])
        self.grass_n = n

    def _build_flowers(self, n, hat):
        x, y, z = self._bank_points(n, hat, 8.2, 32.0, power=2.0)
        size = rng.uniform(0.16, 0.3, n) * (1 + 0.5 * (rng.random(n) < 0.15))
        y = y + 0.35 + rng.uniform(0, 0.5, n)
        inst = np.concatenate([np.stack([x, y, z], 1), np.stack([size, rng.uniform(0, 6.28, n), rng.uniform(0, 6.28, n), rng.random(n)], 1)], 1)
        self.flowers = self.ctx.vertex_array(self.p_flower, [(self._quad(), "2f", "in_corner"), (self._ibuf(inst), "3f 4f/i", "i_pos", "i_p")])
        self.flower_n = n

    def _build_river_life(self):
        z = rng.uniform(-330, 40, 3200); off = rng.uniform(-7.2, 7.2, 3200)
        pads = np.concatenate([np.stack([river_x(z) + off, np.full_like(z, 0.02), z], 1),
                               np.stack([rng.uniform(0.35, 0.8, len(z)), rng.uniform(0, 6.28, len(z)), rng.random(len(z)), np.zeros(len(z))], 1)], 1)
        self.pads = self.ctx.vertex_array(self.p_pad, [(self._quad(), "2f", "in_corner"), (self._ibuf(pads), "3f 4f/i", "i_pos", "i_p")])
        self.pad_n = len(pads)
        m = 800; z = rng.uniform(-330, 40, m); off = rng.uniform(-6.8, 6.8, m)
        lot = np.concatenate([np.stack([river_x(z) + off, np.zeros(m), z], 1), np.stack([rng.uniform(0.4, 0.75, m), np.zeros(m), rng.random(m), np.zeros(m)], 1)], 1)
        self.lotus, self.lotus_n = self._sprites(lot), m

    def _build_air_life(self, q, hat):
        n = q["lanterns"]; x, y, z = self._bank_points(n, hat, 3.0, 60.0, z0=20, z1=-420, power=1.2)
        lan = np.concatenate([np.stack([x, y - 4, z], 1), np.stack([rng.uniform(0.45, 0.8, n), np.zeros(n), rng.random(n), np.zeros(n)], 1)], 1)
        self.lanterns, self.lantern_n = self._sprites(lan), n
        n = q["petals"]; x, y, z = self._bank_points(n, hat, 0.0, 25.0, z0=30, z1=-330, power=1.0)
        pet = np.concatenate([np.stack([x, y + 12, z], 1), np.stack([rng.uniform(0.05, 0.09, n), np.zeros(n), rng.random(n), np.zeros(n)], 1)], 1)
        self.petals, self.petal_n = self._sprites(pet), n
        n = q["butterflies"]; x, y, z = self._bank_points(n, hat, 0.0, 7.0, z0=-50, z1=-200, power=1.0)
        b = np.stack([x, np.maximum(y, 0) + rng.uniform(0.9, 2.4, n), z], 1)
        sz = rng.uniform(0.2, 0.34, n); ph = rng.random(n)
        inst = np.concatenate([np.concatenate([b, b]), np.stack([np.concatenate([sz, sz]), np.zeros(2 * n), np.concatenate([ph, ph]), np.concatenate([-np.ones(n), np.ones(n)])], 1)], 1)
        self.bflies = self.ctx.vertex_array(self.p_bfly, [(self._quad(), "2f", "in_corner"), (self._ibuf(inst), "3f 4f/i", "i_pos", "i_p")])
        self.bfly_n = 2 * n
        n = q["fireflies"]; x, y, z = self._bank_points(n, hat, 0.0, 45.0, z0=30, z1=-360, power=1.3)
        ff = np.concatenate([np.stack([x, y + rng.uniform(0.4, 4.0, n), z], 1),
                             np.tile([[1.0, 0.78, 0.4]], (n, 1)) * rng.uniform(0.8, 1.6, (n, 1)),
                             np.stack([rng.uniform(0.05, 0.1, n), rng.random(n), np.zeros(n), np.zeros(n)], 1)], 1)
        self.fireflies = self.ctx.vertex_array(self.p_glow, [(self._ibuf(ff), "3f 3f 4f", "i_pos", "i_col", "i_p")])
        self.firefly_n = n

    def _build_targets(self):
        ctx, W, H = self.ctx, self.W, self.H

        def tex(w, h):
            t = ctx.texture((w, h), 4, dtype="f2"); t.filter = (moderngl.LINEAR, moderngl.LINEAR); t.repeat_x = t.repeat_y = False; return t
        self.ms = ctx.framebuffer(color_attachments=[ctx.renderbuffer((W, H), 4, samples=4, dtype="f2")], depth_attachment=ctx.depth_renderbuffer((W, H), samples=4))
        self.scene_t = tex(W, H); self.scene = ctx.framebuffer(color_attachments=[self.scene_t])
        self.refl_t = tex(W // 2, H // 2); self.refl = ctx.framebuffer(color_attachments=[self.refl_t], depth_attachment=ctx.depth_renderbuffer((W // 2, H // 2)))
        self.q1 = [tex(W // 4, H // 4) for _ in range(2)]; self.q1f = [ctx.framebuffer(color_attachments=[t]) for t in self.q1]
        self.q2 = [tex(W // 8, H // 8) for _ in range(2)]; self.q2f = [ctx.framebuffer(color_attachments=[t]) for t in self.q2]
        self.rt = tex(W // 4, H // 4); self.rf = ctx.framebuffer(color_attachments=[self.rt])
        quad = self._ibuf(np.array([-1, -1, 1, -1, -1, 1, 1, 1], "f4"))
        self.quads = {p: ctx.vertex_array(p, [(quad, "2f", "in_pos")]) for p in [self.p_sky, self.p_bright, self.p_blur, self.p_rays, self.p_final]}

    # ── drawing ──
    def _uniforms(self, vp, cam, t, clip):
        for p in self.world_progs:
            for k, v in (("vp", vp.T.tobytes()), ("time", t), ("cam_pos", tuple(cam)), ("sun_dir", tuple(SUN_DIR)),
                         ("dusk", dusk_at(t)), ("clip_below", clip), ("sky_tex", 7)):
                if k in p:
                    if k == "vp": p[k].write(v)
                    else: p[k].value = v

    def _draw_world(self, vp, view, cam, t, reflection=False):
        ctx = self.ctx
        self._uniforms(vp, cam, t, 1.0 if reflection else 0.0)
        self.tex["sky"].use(7)
        ctx.disable(moderngl.DEPTH_TEST); self.p_sky["inv_vp"].write(np.linalg.inv(vp).T.tobytes()); self.quads[self.p_sky].render(moderngl.TRIANGLE_STRIP)
        ctx.enable(moderngl.DEPTH_TEST); ctx.disable(moderngl.BLEND); ctx.depth_func = "<"
        R = view[0, :3].copy(); U = view[1, :3].copy()
        if reflection: U = -U
        self.terrain.render(); self.pines.render(); self.trunks.render()
        self.p_sprite["cam_right"].value = tuple(R); self.p_sprite["cam_up"].value = tuple(U)
        self.p_sprite["kind"].value = 1; self.tex["cherry"].use(0); self.p_sprite["tex"].value = 0
        self.blossoms.render(moderngl.TRIANGLE_STRIP, instances=self.blossom_n)
        if not reflection:
            self.grass.render(moderngl.TRIANGLES, vertices=3, instances=self.grass_n)
            self.tex["cosmos"].use(0); self.p_flower["tex"].value = 0
            self.p_flower["stem"].value = 1.0; self.flowers.render(moderngl.TRIANGLE_STRIP, instances=self.flower_n)
            self.p_flower["stem"].value = 0.0; self.flowers.render(moderngl.TRIANGLE_STRIP, instances=self.flower_n)
            # the river, mirroring everything above it
            ctx.enable(moderngl.BLEND); ctx.blend_func = moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA
            self.refl_t.use(1); self.p_water["refl"].value = 1; self.p_water["res"].value = (self.W, self.H)
            self.water.render(moderngl.TRIANGLE_STRIP)
            ctx.disable(moderngl.BLEND)
            self.pads.render(moderngl.TRIANGLE_STRIP, instances=self.pad_n)
            self.p_sprite["kind"].value = 0; self.tex["lotus"].use(0); self.lotus.render(moderngl.TRIANGLE_STRIP, instances=self.lotus_n)
            self.p_sprite["kind"].value = 3; self.tex["cherry"].use(0); self.petals.render(moderngl.TRIANGLE_STRIP, instances=self.petal_n)
            self.tex["butterfly"].use(0); self.p_bfly["tex"].value = 0; self.bflies.render(moderngl.TRIANGLE_STRIP, instances=self.bfly_n)
        # glowing things
        ctx.enable(moderngl.BLEND); ctx.blend_func = moderngl.ONE, moderngl.ONE_MINUS_SRC_ALPHA
        self.p_sprite["kind"].value = 2; self.tex["lantern"].use(0); self.lanterns.render(moderngl.TRIANGLE_STRIP, instances=self.lantern_n)
        ctx.blend_func = moderngl.ONE, moderngl.ONE
        ctx.enable(moderngl.PROGRAM_POINT_SIZE)
        self.p_glow["px_scale"].value = (self.H * (0.5 if reflection else 1.0)) / (2 * math.tan(math.radians(56.0 / 2)))
        self.fireflies.render(moderngl.POINTS, vertices=self.firefly_n)
        # clouds while we fall through them
        if cam[1] > 40 and not reflection:
            ctx.blend_func = moderngl.ONE, moderngl.ONE_MINUS_SRC_ALPHA
            for ly, sd in ((84.0, 0.0), (90.0, 1.0), (96.0, 2.0)):
                self.p_cloud["layer_y"].value = ly; self.p_cloud["seed"].value = sd; self.p_cloud["fade"].value = smooth(40, 70, cam[1])
                self.cloud.render(moderngl.TRIANGLE_STRIP)
        ctx.disable(moderngl.BLEND)

    def render(self, t, out_fbo):
        ctx = self.ctx
        cam, tgt, roll = camera_at(t)
        view = look_at(cam, tgt, roll); vp = self.proj @ view
        # 1. the world upside down, for the river's reflection
        rview = view @ np.diag([1, -1, 1, 1]).astype("f4"); rvp = self.proj @ rview
        self.refl.use(); self.refl.clear(0, 0, 0, 1)
        ctx.front_face = "cw"
        self._draw_world(rvp, rview, cam * np.array([1, -1, 1], "f4"), t, reflection=True)
        ctx.front_face = "ccw"
        # 2. the world
        self.ms.use(); self.ms.clear(0, 0, 0, 1)
        self._draw_world(vp, view, cam, t)
        ctx.copy_framebuffer(self.scene, self.ms)
        # 3. glow, sun rays, finish
        ctx.disable(moderngl.DEPTH_TEST)
        self.q1f[0].use(); self.scene_t.use(0); self.p_bright["src"].value = 0; self.p_bright["thr"].value = 1.05; self.quads[self.p_bright].render(moderngl.TRIANGLE_STRIP)
        for fb, src, d in ((self.q1f[1], self.q1[0], (1.4 / (self.W / 4), 0)), (self.q1f[0], self.q1[1], (0, 1.4 / (self.H / 4)))):
            fb.use(); src.use(0); self.p_blur["src"].value = 0; self.p_blur["dir"].value = d; self.quads[self.p_blur].render(moderngl.TRIANGLE_STRIP)
        self.q2f[0].use(); self.q1[0].use(0); self.p_blur["dir"].value = (1.0 / (self.W / 4), 0); self.quads[self.p_blur].render(moderngl.TRIANGLE_STRIP)
        for fb, src, d in ((self.q2f[1], self.q2[0], (2.5 / (self.W / 8), 0)), (self.q2f[0], self.q2[1], (0, 2.5 / (self.H / 8)))):
            fb.use(); src.use(0); self.p_blur["dir"].value = d; self.quads[self.p_blur].render(moderngl.TRIANGLE_STRIP)
        sp = vp @ np.array([*(cam + SUN_DIR * 500), 1.0], "f4"); ray_amt = 0.0; light = (0.5, 1.2)
        if sp[3] > 0:
            light = (sp[0] / sp[3] * 0.5 + 0.5, sp[1] / sp[3] * 0.5 + 0.5)
            ray_amt = 0.35 * max(0.0, 1 - max(abs(light[0] - 0.5), abs(light[1] - 0.5) * 0.8) * 1.1)
        self.rf.use(); self.q1[0].use(0); self.p_rays["src"].value = 0; self.p_rays["light"].value = light; self.quads[self.p_rays].render(moderngl.TRIANGLE_STRIP)
        out_fbo.use()
        self.scene_t.use(0); self.q1[0].use(1); self.q2[0].use(2); self.rt.use(3)
        f = self.p_final
        f["scene"].value, f["bloom1"].value, f["bloom2"].value, f["rays"].value = 0, 1, 2, 3
        f["time"].value = t; f["ray_amt"].value = ray_amt
        f["cloud_in"].value = 0.85 * max(0.0, 1 - abs(cam[1] - 90) / 9) ** 1.5 if cam[1] > 78 else 0.0
        f["fade_in"].value = min(1.0, 0.55 + t / 0.5)
        self.quads[self.p_final].render(moderngl.TRIANGLE_STRIP)
