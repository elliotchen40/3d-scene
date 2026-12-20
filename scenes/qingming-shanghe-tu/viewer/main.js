// 清明上河图 · 实时三维（Three.js）
// Loads the baked GLB (web/qingming-shanghe-tu.glb) and re-creates sky, sun, water,
// smoke, flag wind and boat rocking in the browser.

import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { Sky } from 'three/addons/objects/Sky.js';

// ------------------------------------------------------------------ shot list
// Raw data in Blender coordinates (x, y, z-up) — converted below with V().
const SHOTS = [
  { key: '1', name: '晨柳', lens: 30, f: [1, 216],
    cam: [[-152, 30, 24], [-136, 26, 20], [-118, 20, 14]],
    look: [[-72, 0, 2.5], [-58, 0, 3.0], [-44, 0, 3.2]] },
  { key: '2', name: '随舟', lens: 38, f: [216, 432],
    cam: [[-60, -2.4, 3.0], [-44, -2.8, 2.8], [-24, -2.0, 2.55]],
    look: [[-36, -2.6, 2.4], [-20, -2.0, 3.0], [0, -0.8, 4.0]] },
  { key: '3', name: '过桥', lens: 30, f: [432, 648],
    cam: [[-17, -9.5, 8.0], [-13, -3.0, 9.8], [-8.5, 3.0, 11.8]],
    look: [[0, -1, 6.4], [0, 1, 6.2], [2.5, 4, 6.0]] },
  { key: '4', name: '桥下', lens: 32, f: [648, 864],
    cam: [[-24, 9.2, 3.0], [-17.5, 9.0, 2.3], [-13.0, 4.0, 1.95]],
    look: [[0, -1.0, 3.6], [0, 0.0, 3.3], [0, 1.2, 3.1]] },
  { key: '5', name: '街市', lens: 42, f: [864, 1080],
    cam: [[34, 17.6, 3.25], [47, 17.5, 3.3], [60, 17.2, 3.25]],
    look: [[48, 17.4, 3.1], [61, 17.4, 3.2], [74, 17.3, 3.5]] },
  { key: '6', name: '城门', lens: 24, f: [1080, 1260],
    cam: [[56, 17.5, 2.8], [66, 17.4, 3.2], [75, 17.4, 4.2]],
    look: [[96, 17.4, 8.0], [96, 17.4, 9.0], [96, 17.4, 10.0]] },
  { key: '7', name: '升镜', lens: 28, f: [1260, 1440],
    cam: [[94, 10, 12.5], [86, 7, 18.5], [70, 4, 27]],
    look: [[24, 0, 4.5], [12, 0, 4.0], [0, 0, 4.0]] },
];
const FPS = 24;
const TOUR_TOTAL = 60; // seconds
const V = (a) => new THREE.Vector3(a[0], a[2], -a[1]); // Blender -> three (Y-up)
const SHOT_TRIPLES = SHOTS.map((s) => ({
  dur: (s.f[1] - s.f[0]) / FPS,
  lens: s.lens,
  cam: s.cam.map(V),
  look: s.look.map(V),
}));

// ------------------------------------------------------------------ helpers
function mulberry32(a) {
  return function () {
    a |= 0; a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const ease = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
const smooth = (t) => t * t * (3 - 2 * t);

// ------------------------------------------------------------------ renderer / scene
const canvas = document.getElementById('c');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 0.62;
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;

const scene = new THREE.Scene();
window.__qm = { scene, renderer, THREE, state: null, SHOT_TRIPLES };
const camera = new THREE.PerspectiveCamera(45, 1, 0.12, 6000);
window.__qm.camera = camera;
scene.fog = new THREE.FogExp2(0xd8cab6, 0.00105);

const controls = new OrbitControls(camera, canvas);
controls.enableDamping = true;
controls.dampingFactor = 0.08;
controls.maxPolarAngle = Math.PI * 0.985;
controls.minDistance = 2.0;
controls.maxDistance = 700;
controls.zoomSpeed = 0.9;
controls.panSpeed = 0.8;
controls.enabled = true;

// ------------------------------------------------------------------ sky + sun (dawn, elev 24°, az 38°)
const SUN_AZ = THREE.MathUtils.degToRad(38);
const SUN_EL = THREE.MathUtils.degToRad(24);
const sunDir = new THREE.Vector3(
  Math.cos(SUN_EL) * Math.cos(SUN_AZ),
  Math.sin(SUN_EL),
  -Math.cos(SUN_EL) * Math.sin(SUN_AZ),
).normalize();

const sky = new Sky();
sky.scale.setScalar(5000);
{
  const u = sky.material.uniforms;
  u['turbidity'].value = 6.0;
  u['rayleigh'].value = 3.0;
  u['mieCoefficient'].value = 0.006;
  u['mieDirectionalG'].value = 0.85;
  u['sunPosition'].value.copy(sunDir);
}
scene.add(sky);

// image-based lighting: PMREM of the same sky + a warm ground bounce
{
  const pmrem = new THREE.PMREMGenerator(renderer);
  const envScene = new THREE.Scene();
  const ground = new THREE.Mesh(
    new THREE.SphereGeometry(60, 24, 12, 0, Math.PI * 2, Math.PI / 2, Math.PI / 2),
    new THREE.MeshBasicMaterial({ color: new THREE.Color().setRGB(0.20, 0.155, 0.10), side: THREE.BackSide }),
  );
  envScene.add(ground);
  envScene.add(sky);
  const rt = pmrem.fromScene(envScene, 0.02, 0.1, 20000);
  scene.environment = rt.texture;
  scene.add(sky);
  pmrem.dispose();
}

const sun = new THREE.DirectionalLight();
sun.color.setRGB(1.0, 0.84, 0.66);
sun.intensity = 3.4;
sun.castShadow = true;
sun.shadow.mapSize.set(4096, 4096);
sun.shadow.bias = -0.0003;
sun.shadow.normalBias = 0.32;
scene.add(sun);
scene.add(sun.target);
window.__qm.sun = sun;
window.__qm.sunDir = sunDir;
window.__qm.controls = controls;

const hemi = new THREE.HemisphereLight(0xc3d2e8, 0x6b5a44, 0.20);
scene.add(hemi);

// soft bounce fill from the anti-solar side (stands in for Cycles' sky/ground GI)
const fill = new THREE.DirectionalLight();
fill.color.setRGB(0.72, 0.80, 0.95);
fill.intensity = 0.30;
fill.position.set(-sunDir.x * 200, 140, -sunDir.z * 200);
scene.add(fill);
window.__qm.fill = fill;

function updateSunShadow() {
  const c = controls.target;
  const cx = c.x, cz = c.z;
  const dist = camera.position.distanceTo(c);
  const half = clamp(dist * 1.05, 42, 200);
  sun.target.position.set(cx, 0, cz);
  sun.position.set(cx, 0, cz).addScaledVector(sunDir, 260);
  const sc = sun.shadow.camera;
  sc.left = -half; sc.right = half; sc.top = half; sc.bottom = -half;
  sc.near = 1; sc.far = 560;
  sc.updateProjectionMatrix();
}

// ------------------------------------------------------------------ flags / boats / smoke state
const flags = [];
const boats = [];
const plumes = [];

// ------------------------------------------------------------------ water normal map (tileable, procedural)
function makeWaterNormalTexture() {
  const S = 256;
  const h = new Float32Array(S * S);
  const rnd = mulberry32(20261219);
  const waves = [];
  for (let k = 0; k < 20; k++) {
    // river wavelets: elongated across the flow (fx small, fy larger), no pixel-fine ripples
    let fx = Math.round((rnd() * 2 - 1) * (k < 10 ? 4 : 7));
    let fy = Math.round((rnd() * 2 - 1) * (k < 10 ? 7 : 11));
    if (fx === 0 && fy === 0) fy = 3;
    const amp = 1 / Math.pow(Math.hypot(fx * 0.8, fy), 1.3);
    waves.push([fx, fy, amp, rnd() * Math.PI * 2]);
  }
  for (let y = 0; y < S; y++) {
    for (let x = 0; x < S; x++) {
      let v = 0;
      for (let k = 0; k < waves.length; k++) {
        const w = waves[k];
        v += w[2] * Math.sin((2 * Math.PI * (w[0] * x + w[1] * y)) / S + w[3]);
      }
      h[y * S + x] = v;
    }
  }
  const data = new Uint8Array(S * S * 4);
  for (let y = 0; y < S; y++) {
    for (let x = 0; x < S; x++) {
      const xl = h[y * S + ((x + S - 1) % S)];
      const xr = h[y * S + ((x + 1) % S)];
      const yu = h[((y + S - 1) % S) * S + x];
      const yd = h[((y + 1) % S) * S + x];
      const nx = (xl - xr) * 1.7;
      const ny = (yu - yd) * 1.7;
      const nz = 1;
      const l = Math.hypot(nx, ny, nz);
      const o = (y * S + x) * 4;
      data[o] = Math.round((nx / l * 0.5 + 0.5) * 255);
      data[o + 1] = Math.round((ny / l * 0.5 + 0.5) * 255);
      data[o + 2] = Math.round((nz / l * 0.5 + 0.5) * 255);
      data[o + 3] = 255;
    }
  }
  const tex = new THREE.DataTexture(data, S, S, THREE.RGBAFormat);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.magFilter = THREE.LinearFilter;
  tex.minFilter = THREE.LinearMipmapLinearFilter;
  tex.generateMipmaps = true;
  tex.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy());
  tex.needsUpdate = true;
  return tex;
}

// ------------------------------------------------------------------ world-space albedo variation shader
// every non-water material gets a cheap triplanar-ish 3D noise multiplied into albedo so flat
// PBR colours stop looking like plastic.
const NOISE_GLSL = `
varying vec3 vQmWPos;
float qmHash(vec3 p) {
  p = fract(p * 0.1031);
  p += dot(p, p.yzx + 33.33);
  return fract((p.x + p.y) * p.z);
}
float qmNoise(vec3 p) {
  vec3 i = floor(p);
  vec3 f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  float a = mix(mix(qmHash(i), qmHash(i + vec3(1,0,0)), f.x), mix(qmHash(i + vec3(0,1,0)), qmHash(i + vec3(1,1,0)), f.x), f.y);
  float b = mix(mix(qmHash(i + vec3(0,0,1)), qmHash(i + vec3(1,0,1)), f.x), mix(qmHash(i + vec3(0,1,1)), qmHash(i + vec3(1,1,1)), f.x), f.y);
  return mix(a, b, f.z);
}
`;

const GROUNDISH = /^(earth|grass|street_dirt|paving|stone_quay|riverbed|field_green|grain|far_leaf|water)$/;
const DOUBLE_RE = /cloth|banner|awning|burlap|mat_|leaf|reeds|smoke/i;
const NOISE_SKIP = /^(water|window_glow|lantern_glow|hearth_glow)$/;
const MAT_OVERRIDES = {
  wood_cinnabar: { colorScale: 0.80, roughness: 0.55 },
  wood_cinnabar_x: { colorScale: 0.80, roughness: 0.55 },
  wood_red: { colorScale: 0.82, roughness: 0.5 },
  wood_beam: { colorScale: 0.88 },
  roof_tile: { colorScale: 0.80, roughness: 0.72 },
  roof_tile_warm: { colorScale: 0.84, roughness: 0.74 },
  bark: { colorScale: 1.30, roughness: 0.95 },
  far_leaf: { colorScale: 1.18 },
  black_lacquer: { roughness: 0.35 },
  earth: { colorScale: 0.92 },
  street_dirt: { colorScale: 0.95 },
};

function patchMaterial(m) {
  if (!m || !m.isMeshStandardMaterial) return;
  if (m.userData.qmPatched) return;
  m.userData.qmPatched = true;
  m.side = DOUBLE_RE.test(m.name) ? THREE.DoubleSide : THREE.FrontSide;
  m.envMapIntensity = 0.50;
  const ov = MAT_OVERRIDES[m.name];
  if (ov) {
    if (ov.colorScale !== undefined) m.color.multiplyScalar(ov.colorScale);
    if (ov.roughness !== undefined) m.roughness = ov.roughness;
  }
  if (/glow$/i.test(m.name)) {
    m.emissiveIntensity = clamp(m.emissiveIntensity || 2, 1.5, 4);
    m.envMapIntensity = 0.2;
    return;
  }
  if (NOISE_SKIP.test(m.name)) return;
  const dirt = GROUNDISH.test(m.name) ? 0.0 : 1.0;
  m.onBeforeCompile = (shader) => {
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vQmWPos;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvQmWPos = (modelMatrix * vec4(transformed, 1.0)).xyz;');
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', '#include <common>\n' + NOISE_GLSL)
      .replace('#include <color_fragment>', `#include <color_fragment>
{
  vec3 qp = vQmWPos;
  float qn1 = qmNoise(qp * 0.31);
  float qn2 = qmNoise(qp * vec3(1.7, 1.7, 1.7) + 7.0);
  float qn3 = qmNoise(vec3(qp.x * 0.09, qp.z * 0.09, qp.y * 1.1));
  diffuseColor.rgb *= 0.80 + 0.26 * qn1 + 0.14 * (qn2 - 0.5) + 0.10 * (qn3 - 0.5);
  diffuseColor.rgb *= mix(${dirt.toFixed(1)} * 0.26 + 0.74, 1.0, smoothstep(1.6, 3.4, qp.y));
}`);
  };
  m.customProgramCacheKey = () => 'qm-noise-v2';
}

// ------------------------------------------------------------------ smoke puffs (sun-lit kitchen smoke)
function makeSmokeTexture() {
  const c = document.createElement('canvas');
  c.width = c.height = 128;
  const ctx = c.getContext('2d');
  const rnd = mulberry32(77);
  for (let i = 0; i < 16; i++) {
    const x = 64 + (rnd() * 2 - 1) * 26;
    const y = 64 + (rnd() * 2 - 1) * 26;
    const r = 16 + rnd() * 28;
    const g = ctx.createRadialGradient(x, y, 0, x, y, r);
    g.addColorStop(0, 'rgba(255,255,255,0.26)');
    g.addColorStop(0.55, 'rgba(255,255,255,0.10)');
    g.addColorStop(1, 'rgba(255,255,255,0)');
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.arc(x, y, r, 0, Math.PI * 2);
    ctx.fill();
  }
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function buildSmoke() {
  const tex = makeSmokeTexture();
  const bases = [
    [-18, 3.2, -20.9], [40, 3.2, -20.9], [112, 3.2, -20.9], [30, 3.2, 20.9], [120, 3.2, 20.9],
  ];
  const rnd = mulberry32(4242);
  bases.forEach((b, pi) => {
    const plume = { base: new THREE.Vector3(b[0], b[1], b[2]), off: pi * 0.37, parts: [] };
    for (let i = 0; i < 9; i++) {
      const mat = new THREE.SpriteMaterial({
        map: tex, color: 0xc8c0b0, transparent: true, opacity: 0.0, depthWrite: false, fog: true,
      });
      const sp = new THREE.Sprite(mat);
      sp.center.set(0.5, 0.5);
      scene.add(sp);
      plume.parts.push({ sp, mat, u: i / 9 + rnd() * 0.05, ph: rnd() * 6.28, sz: 0.75 + rnd() * 0.5 });
    }
    plumes.push(plume);
  });
}

function updateSmoke(t) {
  for (const pl of plumes) {
    for (const p of pl.parts) {
      const u = (t * 0.075 + p.u + pl.off * 0.05) % 1;
      p.sp.position.set(
        pl.base.x + 0.75 * u + 0.42 * Math.sin(u * 5.2 + p.ph),
        pl.base.y + u * 7.6,
        pl.base.z + 0.30 * u * Math.cos(u * 4.1 + p.ph),
      );
      const s = p.sz * (1.0 + 3.4 * u);
      p.sp.scale.set(s, s, 1);
      p.mat.opacity = 0.30 * Math.pow(Math.sin(Math.PI * clamp(u * 1.04, 0, 1)), 0.8);
    }
  }
}

// ------------------------------------------------------------------ load GLB
let model = null;
let waterMat = null;
let waterTex = null;
let loadedBytes = 0;

function endpointColor(hex) { return new THREE.Color(hex); }

function onLoaded(gltf) {
  model = gltf.scene;
  scene.add(model);
  model.updateMatrixWorld(true);

  let waterMesh = null;
  const flagMeshes = [];
  const boatNodes = [];

  model.traverse((o) => {
    if (o.isMesh) {
      const nm = o.name || '';
      if (nm === 'BianRiver_Water') {
        waterMesh = o;
        o.castShadow = false;
        o.receiveShadow = true;
        return;
      }
      const mats = Array.isArray(o.material) ? o.material : [o.material];
      mats.forEach(patchMaterial);
      if (nm.startsWith('FLAG_')) {
        o.castShadow = true;
        o.receiveShadow = false;
        flagMeshes.push(o);
        return;
      }
      o.castShadow = true;
      o.receiveShadow = true;
      if (nm === 'FarTerrain') {
        o.castShadow = false;
        o.receiveShadow = true;
        o.material.envMapIntensity = 0.42;
      }
    }
    if (o.name && /^Boat_/.test(o.name) && !/_Mesh$/.test(o.name)) {
      boatNodes.push(o);
    }
  });

  // --- water material -----------------------------------------------------------
  if (waterMesh) {
    waterTex = makeWaterNormalTexture();
    waterMat = new THREE.MeshPhysicalMaterial({
      color: new THREE.Color().setRGB(0.011, 0.015, 0.011),
      roughness: 0.10,
      metalness: 0.0,
      ior: 1.333,
      normalMap: waterTex,
      normalScale: new THREE.Vector2(0.58, 0.58),
      envMapIntensity: 0.28,
    });
    waterMat.name = 'water-realtime';
    waterMesh.material = waterMat;
    // regenerate UVs in metres/scale for tiling
    const geo = waterMesh.geometry;
    const pos = geo.attributes.position;
    const uv = new Float32Array(pos.count * 2);
    for (let i = 0; i < pos.count; i++) {
      uv[i * 2] = pos.getX(i) / 9.0;
      uv[i * 2 + 1] = pos.getZ(i) / 7.0;
    }
    geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  }

  // --- flags ---------------------------------------------------------------------
  flagMeshes.forEach((mesh, idx) => {
    const geo = mesh.geometry;
    const pos = geo.attributes.position;
    const base = pos.array.slice();
    let xmin = Infinity, xmax = -Infinity, ymin = Infinity, ymax = -Infinity;
    for (let i = 0; i < base.length; i += 3) {
      const x = base[i], y = base[i + 1];
      if (x < xmin) xmin = x;
      if (x > xmax) xmax = x;
      if (y < ymin) ymin = y;
      if (y > ymax) ymax = y;
    }
    flags.push({
      mesh, pos, base, xmin, xmax, ymin, ymax,
      cx: (xmin + xmax) / 2, half: Math.max(0.05, (xmax - xmin) / 2),
      h: Math.max(0.1, ymax - ymin),
      phase: idx * 1.73 + 0.4,
    });
  });

  // --- boats ---------------------------------------------------------------------
  const boatParams = {
    Boat_PassingUnderBridge: [1.3, 0.9],
    Boat_Midstream: [1.0, 0.6],
    Boat_Moored_0: [0.5, 0.2], Boat_Moored_1: [0.7, 0.45], Boat_Moored_2: [0.9, 0.2],
    Boat_Moored_3: [0.5, 0.45], Boat_Moored_4: [0.7, 0.2], Boat_Moored_5: [0.9, 0.45],
    Boat_Moored_6: [0.5, 0.2], Boat_Moored_7: [0.7, 0.45], Boat_Moored_8: [0.9, 0.2],
    Boat_Sampan_0: [0.8, 0.15], Boat_Sampan_1: [0.8, 0.15], Boat_Sampan_2: [0.8, 0.15],
    Boat_Sampan_3: [0.8, 0.15], Boat_Sampan_4: [0.8, 0.15],
  };
  const rnd = mulberry32(2026);
  boatNodes.forEach((node) => {
    const prm = boatParams[node.name] || [0.6, 0.2];
    const [pitchAmp, rollAmp] = prm;
    boats.push({
      node,
      baseQ: node.quaternion.clone(),
      baseP: node.position.clone(),
      Ap: THREE.MathUtils.degToRad(0.9 * pitchAmp),
      Ar: THREE.MathUtils.degToRad(2.2 * rollAmp),
      Ah: 0.035 * pitchAmp + 0.010,
      w1: (2 * Math.PI * FPS) / (110 + rnd() * 60),
      w2: (2 * Math.PI * FPS) / (90 + rnd() * 50),
      w3: (2 * Math.PI * FPS) / (120 + rnd() * 70),
      p1: rnd() * 6.283, p2: rnd() * 6.283, p3: rnd() * 6.283,
    });
  });

  buildSmoke();

  // UI enable
  document.getElementById('loading').classList.add('done');
  const info = document.getElementById('info');
  info.textContent = `网格 1 个静态合并 + ${boats.length} 艘船 + ${flags.length} 面旗 · 拖拽旋转 / 滚轮缩放 / 右键平移`;
  window.__qmReady = true;
}

function onProgress(e) {
  if (e.total) {
    loadedBytes = e.loaded;
    const pct = clamp(e.loaded / e.total, 0, 1);
    document.getElementById('loadbar').style.width = (pct * 100).toFixed(1) + '%';
    document.getElementById('loadmsg').textContent =
      `${(e.loaded / 1048576).toFixed(1)} / ${(e.total / 1048576).toFixed(1)} MB`;
  }
}
function onError(err) {
  console.error(err);
  document.getElementById('loadmsg').textContent =
    '加载失败：' + (err && err.message ? err.message : '请通过本地 HTTP 服务打开（node server.mjs）');
  window.__qmError = String(err && err.message ? err.message : err);
}

new GLTFLoader().load('./web/qingming-shanghe-tu.glb', onLoaded, onProgress, onError);

// ------------------------------------------------------------------ camera modes
const state = {
  mode: 'preset',       // preset | free | tour
  shot: 2,
  tourT: 0,
  tween: null,
};
const _tmpQ = new THREE.Quaternion();
const _tmpE = new THREE.Euler();
const _tmpQ2 = new THREE.Quaternion();

window.__qm.state = state;
function vfovFor(lens, aspect) {
  const hfov = 2 * Math.atan(18 / lens);
  return THREE.MathUtils.radToDeg(2 * Math.atan(Math.tan(hfov / 2) / aspect));
}

function tweenToShot(i, instant) {
  const s = SHOT_TRIPLES[i];
  const p = s.cam[1].clone();
  const t = s.look[1].clone();
  const fov = vfovFor(s.lens, camera.aspect);
  state.mode = 'preset';
  state.shot = i;
  document.getElementById('shotname').textContent = `${SHOTS[i].key} · ${SHOTS[i].name}`;
  document.querySelectorAll('#shots button').forEach((b, k) => b.classList.toggle('active', k === i));
  if (instant) {
    camera.position.copy(p);
    controls.target.copy(t);
    camera.fov = fov;
    camera.updateProjectionMatrix();
    controls.update();
    state.tween = null;
  } else {
    state.tween = {
      t0: performance.now(), dur: 1300,
      p0: camera.position.clone(), p1: p,
      t0v: controls.target.clone(), t1v: t,
      f0: camera.fov, f1: fov,
    };
  }
}

function startTour() {
  state.mode = 'tour';
  state.tourT = 0;
  state.tween = null;
  controls.enabled = false;
  document.querySelectorAll('#shots button').forEach((b) => b.classList.remove('active'));
  document.getElementById('btnTour').classList.add('active');
  document.getElementById('btnTour').textContent = '■ 停止漫游';
}

function stopTour() {
  if (state.mode === 'tour') {
    state.mode = 'free';
    controls.enabled = true;
  }
  document.getElementById('btnTour').classList.remove('active');
  document.getElementById('btnTour').textContent = '▶ 60 秒影片走位';
}

function goFree() {
  stopTour();
  state.tween = null;
  state.mode = 'free';
  camera.fov = 50;
  camera.updateProjectionMatrix();
  document.querySelectorAll('#shots button').forEach((b) => b.classList.remove('active'));
}

function updateTour(t) {
  const tt = t % TOUR_TOTAL;
  let acc = 0;
  let idx = 0;
  for (let i = 0; i < SHOT_TRIPLES.length; i++) {
    if (tt < acc + SHOT_TRIPLES[i].dur) { idx = i; break; }
    acc += SHOT_TRIPLES[i].dur;
  }
  const s = SHOT_TRIPLES[idx];
  const u = clamp((tt - acc) / s.dur, 0, 1);
  let pos, look;
  if (u < 0.5) {
    const k = smooth(u / 0.5);
    pos = s.cam[0].clone().lerp(s.cam[1], k);
    look = s.look[0].clone().lerp(s.look[1], k);
  } else {
    const k = smooth((u - 0.5) / 0.5);
    pos = s.cam[1].clone().lerp(s.cam[2], k);
    look = s.look[1].clone().lerp(s.look[2], k);
  }
  camera.position.copy(pos);
  camera.fov = vfovFor(s.lens, camera.aspect);
  camera.updateProjectionMatrix();
  camera.lookAt(look);
  controls.target.copy(look);
  document.getElementById('shotname').textContent = `${s.key} · ${SHOTS[idx].name}`;
  if (state.shot !== idx) state.shot = idx;
}

// user interaction hands control back
canvas.addEventListener('pointerdown', () => {
  if (state.mode === 'tour') {
    stopTour();
  } else if (state.mode === 'preset') {
    state.mode = 'free';
    state.tween = null;
    document.querySelectorAll('#shots button').forEach((b) => b.classList.remove('active'));
  }
});
controls.addEventListener('start', () => {
  if (state.mode === 'tour') stopTour();
});

// debugging / QA helper: freeze the camera at an arbitrary tour time (seconds)
window.__qm.setTourAt = (t) => {
  state.tween = null;
  state.mode = 'debug';
  state.tourT = t;
  updateTour(t);
  controls.update();
  return { shot: state.shot, pos: camera.position.toArray(), fov: camera.fov };
};

// ------------------------------------------------------------------ UI
function buildUI() {
  const shotsEl = document.getElementById('shots');
  SHOTS.forEach((s, i) => {
    const b = document.createElement('button');
    b.innerHTML = `<i>${s.key}</i>${s.name}`;
    b.title = `镜头 ${s.key} · ${s.name}`;
    b.addEventListener('click', () => { stopTour(); tweenToShot(i, false); });
    shotsEl.appendChild(b);
  });
  document.getElementById('btnTour').addEventListener('click', () => {
    if (state.mode === 'tour') stopTour(); else startTour();
  });
  document.getElementById('btnFree').addEventListener('click', goFree);
  document.getElementById('chkShadow').addEventListener('change', (e) => {
    sun.castShadow = e.target.checked;
  });
  document.getElementById('selQuality').addEventListener('change', (e) => setQuality(e.target.value));
  window.addEventListener('keydown', (e) => {
    if (e.key >= '1' && e.key <= '7') {
      const i = Number(e.key) - 1;
      stopTour();
      tweenToShot(i, !e.shiftKey);
    } else if (e.code === 'Space') {
      e.preventDefault();
      if (state.mode === 'tour') stopTour(); else startTour();
    } else if (e.key === 'Escape') {
      goFree();
    }
  });
}

function setQuality(q) {
  if (q === 'high') {
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    sun.shadow.mapSize.set(4096, 4096);
    renderer.shadowMap.enabled = true;
    document.getElementById('chkShadow').checked = true;
    sun.castShadow = true;
  } else if (q === 'mid') {
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.25));
    sun.shadow.mapSize.set(2048, 2048);
    renderer.shadowMap.enabled = true;
    document.getElementById('chkShadow').checked = true;
    sun.castShadow = true;
  } else {
    renderer.setPixelRatio(0.8);
    sun.shadow.mapSize.set(1024, 1024);
    sun.castShadow = false;
    document.getElementById('chkShadow').checked = false;
  }
  if (sun.shadow.map) {
    sun.shadow.map.dispose();
    sun.shadow.map = null;
  }
  scene.traverse((o) => {
    if (o.isMesh && o.material) {
      const mats = Array.isArray(o.material) ? o.material : [o.material];
      mats.forEach((m) => { m.needsUpdate = true; });
    }
  });
  onResize();
}

// ------------------------------------------------------------------ resize
function onResize() {
  const w = window.innerWidth;
  const h = window.innerHeight;
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  // keep the horizontal framing of the current film lens when the window changes shape
  if ((state.mode === 'preset' || state.mode === 'debug') && !state.tween) {
    camera.fov = vfovFor(SHOT_TRIPLES[state.shot].lens, camera.aspect);
  }
  camera.updateProjectionMatrix();
}
window.addEventListener('resize', onResize);

// ------------------------------------------------------------------ main loop
let last = performance.now();
let fpsAcc = 0, fpsN = 0, fpsShow = 0, statTimer = 0;
let simT = 0;

function animate(now) {
  requestAnimationFrame(animate);
  let dt = (now - last) / 1000;
  last = now;
  if (dt > 0.1) dt = 0.1;
  simT += dt;

  // camera
  if (state.mode === 'tour') {
    state.tourT += dt;
    updateTour(state.tourT);
  } else if (state.tween) {
    const tw = state.tween;
    const k = clamp((now - tw.t0) / tw.dur, 0, 1);
    const e = ease(k);
    camera.position.lerpVectors(tw.p0, tw.p1, e);
    controls.target.lerpVectors(tw.t0v, tw.t1v, e);
    camera.fov = tw.f0 + (tw.f1 - tw.f0) * e;
    camera.updateProjectionMatrix();
    if (k >= 1) state.tween = null;
    controls.update();
  } else {
    controls.update();
    // keep pan target above ground
    if (controls.target.y < 0.5) controls.target.y = 0.5;
    // in free orbit keep the eye above the ground plane
    if (state.mode === 'free' && camera.position.y < 0.9) {
      camera.position.y = 0.9;
      camera.lookAt(controls.target);
    }
  }
  updateSunShadow();

  // water flow (downstream +X)
  if (waterTex) {
    waterTex.offset.x -= dt * 0.060;
    waterTex.offset.y += dt * 0.006;
  }

  // flags
  for (const f of flags) {
    const arr = f.pos.array;
    const base = f.base;
    const k = (2 * Math.PI) / 1.45;
    for (let i = 0; i < arr.length; i += 3) {
      const x = base[i];
      const y = base[i + 1];
      const wx = clamp(Math.abs(x - f.cx) / f.half, 0, 1);
      const wy = clamp((f.ymax - y) / f.h, 0, 1);
      const wgt = (0.22 + 0.78 * wx) * (0.10 + 0.90 * wy);
      const dx = x - f.cx;
      const d = 0.105 * wgt * (
        Math.sin(k * dx - simT * 2.3 + f.phase) +
        0.38 * Math.sin(2.17 * k * dx + simT * 3.4 + f.phase * 1.31)
      );
      arr[i + 2] = base[i + 2] - d;
    }
    f.pos.needsUpdate = true;
    f.mesh.geometry.computeVertexNormals();
  }

  // boats
  for (const b of boats) {
    const rx = b.Ap * Math.sin(b.w1 * simT + b.p1);
    const ry = b.Ar * Math.sin(b.w2 * simT + b.p2);
    const hz = b.Ah * Math.sin(b.w3 * simT + b.p3);
    _tmpE.set(rx, ry, 0, 'XYZ');
    _tmpQ.setFromEuler(_tmpE);
    _tmpQ2.set(_tmpQ.x, _tmpQ.z, -_tmpQ.y, _tmpQ.w);
    b.node.quaternion.copy(b.baseQ).multiply(_tmpQ2);
    b.node.position.copy(b.baseP);
    b.node.position.y += hz;
  }

  // smoke
  if (plumes.length) updateSmoke(simT);

  renderer.render(scene, camera);

  // stats (wall-clock so slow first frames still update promptly)
  fpsN++;
  if (statTimer === 0) statTimer = now;
  const statSpan = now - statTimer;
  if (statSpan > 500) {
    if (fpsN > 0) {
      const fps = fpsN / (statSpan / 1000);
      fpsShow = fps < 10 ? fps.toFixed(1) : String(Math.round(fps));
      if (model) {
        document.getElementById('stats').textContent =
          `${fpsShow} fps · ${(renderer.info.render.triangles / 1000).toFixed(0)}k tris · ${renderer.info.render.calls} calls`;
      }
    }
    fpsN = 0; statTimer = now;
  }
}

// ------------------------------------------------------------------ boot
buildUI();
onResize();
{
  const params = new URLSearchParams(location.search);
  const q = params.get('q');
  if (q === 'low' || q === 'mid' || q === 'high') {
    document.getElementById('selQuality').value = q;
    setQuality(q);
  }
  const s = parseInt(params.get('shot') || '', 10);
  tweenToShot(s >= 1 && s <= 7 ? s - 1 : 2, true);
}
requestAnimationFrame(animate);
