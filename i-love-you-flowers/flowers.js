// One flower is a list of strands (petals and threads). cluster() draws thousands of copies of it in one go.
// by @arpita_techai
import * as THREE from 'three';

const TAU = Math.PI * 2;

// random numbers that come out the same every time
export function rand(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const R = rand(7), vary = k => 1 + (R() - .5) * 2 * k;
const ring = (n, shift = 0) => [...Array(n)].map((_, i) => (i + shift) / n * TAU);

// a strand: [angle, start radius, start height, length, half width, tilt, curl, 1 = thread]
export const LILY = [
  ...ring(6).map(a => [a, .04, 0, 1.05 * vary(.08), .17, .75, -1.5, 0]),
  ...ring(6, .5).map(a => [a, .03, .03, .72 * vary(.08), .12, 1.05, -1.1, 0]),
];
export const LILY_THREADS = ring(7, .2).map(a => [a, .03, .05, 1.05 * vary(.12), .014, 1.2, -.45, 1]);

// the glowing flower: three rows of petals, and tall threads standing in the middle
export const PETALS = [
  ...ring(22).map(a => [a, .22, 0, .78 * vary(.06), .095, .05, .55, 0]),
  ...ring(20, .5).map(a => [a, .22, .04, .66 * vary(.06), .085, .42, .5, 0]),
  ...ring(18, .2).map(a => [a, .21, .07, .46 * vary(.06), .065, .85, .4, 0]),
];
export const CROWN = [
  ...ring(46).map(a => [a, .27, .06, 1.05 * vary(.13), .0052, 1.02, .30, 1]),
  ...ring(40, .5).map(a => [a, .23, .06, 1.22 * vary(.13), .0052, 1.24, .18, 1]),
];

// turns the list of strands into one mesh
function build(list, steps) {
  const pos = [], info = [], index = [];
  list.forEach(([angle, r0, z0, length, width, tilt, curl, thread], id) => {
    const ca = Math.cos(angle), sa = Math.sin(angle), first = pos.length / 3;
    let r = r0, z = z0;
    for (let i = 0; i <= steps; i++) {
      const t = i / steps, a = tilt + curl * t;
      if (i) { r += Math.cos(a) * length / steps; z += Math.sin(a) * length / steps; }
      const w = thread ? width * (1 - .5 * t) : width * Math.pow(Math.sin(Math.PI * (.1 + t * .885)), .75);
      for (const u of [-1, 0, 1]) {
        const side = u * w;
        pos.push(r * ca - side * sa, r * sa + side * ca, z + Math.abs(u) * w * .38);
        info.push(t, u, (id * .61803) % 1);
      }
    }
    for (let i = 0; i < steps; i++) for (let j = 0; j < 2; j++) {
      const q = first + i * 3 + j;
      index.push(q, q + 1, q + 3, q + 1, q + 4, q + 3);
    }
  });
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('info', new THREE.Float32BufferAttribute(info, 3));
  g.setIndex(index);
  return g;
}

const vertexShader = `
attribute vec3 info, tint; attribute float order;
uniform float time, sway, light;
varying vec3 v, c, q; varying float lit;
void main() {
  v = info; c = tint;
  vec3 p = position;
  float a = time * .9 + order * 30. + fract(tint.x * 13.) * 6.28;
  p.xy += vec2(sin(a), cos(a)) * sway * info.x * info.x;      // a little wind at the tips
  lit = smoothstep(0., .2, light * 1.2 - order);              // the light runs down from the glowing flower
  vec4 e = viewMatrix * modelMatrix * instanceMatrix * vec4(p, 1.);
  q = e.xyz; gl_Position = projectionMatrix * e;
}`;
const fragmentShader = `
uniform vec3 s0, s1, s2; uniform float edge, gain;
varying vec3 v, c, q; varying float lit;
void main() {
  vec3 n = cross(dFdx(q), dFdy(q)); n /= max(length(n), 1e-12);
  float facing = abs(dot(n, normalize(-q)));
  vec3 s = mix(mix(s0, s1, smoothstep(0., .5, v.x)), s2, smoothstep(.5, 1., v.x));   // base, middle, tip
  vec3 o = s * c * (.42 + .58 * facing) * (.78 + .44 * v.z);
  o *= 1. - .16 * (.5 + .5 * sin(v.y * 26. + v.x * 3.));                             // veins
  o += edge * s * c * smoothstep(.78, 1., abs(v.y));                                 // bright petal edge
  o *= mix(.02, 1., lit) + 1.1 * lit * (1. - lit);
  gl_FragColor = vec4(clamp(o * gain, 0., 12.), 1.);
}`;

// items: { p: place, n: the way it looks, s: size, k: brightness, d: when the light reaches it (0..1) }
export function cluster(list, steps, colours, items, { edge = .5, sway = .04 } = {}) {
  const colour = c => new THREE.Vector3(...c), u = value => ({ value });
  const material = new THREE.ShaderMaterial({
    side: THREE.DoubleSide, vertexShader, fragmentShader,
    uniforms: { time: u(0), light: u(9), gain: u(1), sway: u(sway), edge: u(edge), s0: u(colour(colours[0])), s1: u(colour(colours[1])), s2: u(colour(colours[2])) },
  });
  const geometry = build(list, steps), mesh = new THREE.InstancedMesh(geometry, material, items.length);
  const M = new THREE.Matrix4(), X = new THREE.Vector3(), Y = new THREE.Vector3(), Z = new THREE.Vector3();
  const tint = [], order = [];
  items.forEach((it, i) => {
    Z.set(...it.n).normalize();
    X.set(Math.cos(i * 2.39996), Math.sin(i * 2.39996), .3);
    X.addScaledVector(Z, -X.dot(Z)).normalize();
    Y.crossVectors(Z, X);
    M.makeBasis(X.multiplyScalar(it.s), Y.multiplyScalar(it.s), Z.multiplyScalar(it.s)).setPosition(...it.p);
    mesh.setMatrixAt(i, M);
    tint.push(it.k, it.k, it.k); order.push(it.d ?? 0);
  });
  geometry.setAttribute('tint', new THREE.InstancedBufferAttribute(new Float32Array(tint), 3));
  geometry.setAttribute('order', new THREE.InstancedBufferAttribute(new Float32Array(order), 1));
  mesh.frustumCulled = false;
  return mesh;
}
