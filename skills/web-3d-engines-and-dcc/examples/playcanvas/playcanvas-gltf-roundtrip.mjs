// PlayCanvas asset loading, glTF animation and glTF export, headless on WebGPU (Dawn on llvmpipe).
// A small GLB is written here byte by byte (no files, no network): a "totem" hierarchy of two hexagonal
// prisms and an unlit beacon box, two materials, and one animation that uses all three glTF samplers
// (LINEAR rotation, STEP translation, CUBICSPLINE scale) plus a rotation keyed the "long way" round.
// It goes into PlayCanvas as a `container` asset whose file carries `contents`, so the engine's own
// ContainerHandler + GlbParser load it exactly as they would a downloaded file.
//
// Checks (exit 1 on failure, exit 4 = SKIPPED when no WebGPU adapter exists):
//   1. load: renders/materials/animations counts, vertex and index counts equal what was written
//   2. materials: baseColorFactor (linear) becomes diffuse = sRGB-encoded factor; unlit -> emissive, no lighting
//   3. hierarchy: names and local TRS of the instantiated entity equal the glTF nodes
//   4. animation on the anim component: LINEAR rotation vs our slerp and nlerp references, the long-way
//      rotation, STEP translation, CUBICSPLINE scale vs the glTF Hermite formula, looping past the end
//   5. pixels: the unlit beacon still picks up scene ambient (diffuse stays white); with a black diffuse it
//      reads its sRGB colour at camera.worldToScreen(); clear colour not encoded; frame not blank
//   6. export: pc.GltfExporter writes a GLB that our own reader parses (nodes, counts, unlit extension,
//      colours back to linear, the shared mesh written twice, no animation); loaded again it renders the
//      same pixels as the original
// Usage: node playcanvas-gltf-roundtrip.mjs [--out-dir dir]
import { ensureEnv, writePNG, opt } from '../../scripts/webgpu-node.mjs';
import { createPlayCanvasApp } from '../../scripts/playcanvas-node.mjs';
ensureEnv();

const outDir = opt('out-dir', '.');
const W = 480, H = 360, CLEAR = [0.07, 0.07, 0.09];
const ctx = await createPlayCanvasApp({ width: W, height: H, clear: CLEAR,
  systems: ['AnimComponentSystem'], handlers: ['ContainerHandler'] });
if (!ctx) { console.log('SKIPPED playcanvas (no WebGPU adapter)'); process.exit(4); }
const { pc, app } = ctx;
console.log('adapter', ctx.label, '| playcanvas', pc.version);

let fail = 0;
const check = (ok, msg) => { console.log(`${ok ? 'OK  ' : 'FAIL'} ${msg}`); if (!ok) fail = 1; };

// ---------- GLB writer (glTF 2.0 binary: 12-byte header, JSON chunk, BIN chunk, 4-byte aligned)
function buildGlb() {
  const parts = []; let byteLength = 0;
  const json = { asset: { version: '2.0', generator: 'cc-skills hand-written' }, buffers: [], bufferViews: [], accessors: [] };
  const view = (typed, target) => {
    const pad = (4 - (byteLength % 4)) % 4; if (pad) { parts.push(new Uint8Array(pad)); byteLength += pad; }
    const bytes = new Uint8Array(typed.buffer, typed.byteOffset, typed.byteLength);
    json.bufferViews.push({ buffer: 0, byteOffset: byteLength, byteLength: bytes.length, ...(target ? { target } : {}) });
    parts.push(bytes); byteLength += bytes.length;
    return json.bufferViews.length - 1;
  };
  const acc = (arr, type, opts = {}) => {
    const n = { SCALAR: 1, VEC3: 3, VEC4: 4 }[type];
    const isIdx = opts.indices;
    const typed = isIdx ? Uint16Array.from(arr) : Float32Array.from(arr);
    const a = { bufferView: view(typed, isIdx ? 34963 : opts.vertex ? 34962 : undefined), componentType: isIdx ? 5123 : 5126,
      count: arr.length / n, type };
    if (opts.minmax) {
      a.min = [...Array(n)].map((_, k) => Math.min(...arr.filter((_, i) => i % n === k)));
      a.max = [...Array(n)].map((_, k) => Math.max(...arr.filter((_, i) => i % n === k)));
    }
    json.accessors.push(a); return json.accessors.length - 1;
  };
  // hexagonal prism, flat shaded: 6 side quads (4 verts) + two 7-vertex cap fans
  const hex = () => {
    const P = [], N = [], I = [], R = 0.35, ang = (k) => (k * Math.PI) / 3;
    for (let k = 0; k < 6; k++) {
      const a0 = ang(k), a1 = ang(k + 1), am = (a0 + a1) / 2, b = P.length / 3;
      for (const [a, y] of [[a0, 0], [a1, 0], [a1, 1], [a0, 1]]) { P.push(R * Math.cos(a), y, R * Math.sin(a)); N.push(Math.cos(am), 0, Math.sin(am)); }
      I.push(b, b + 2, b + 1, b, b + 3, b + 2);
    }
    for (const [y, ny] of [[1, 1], [0, -1]]) {
      const c = P.length / 3; P.push(0, y, 0); N.push(0, ny, 0);
      for (let k = 0; k < 6; k++) { P.push(R * Math.cos(ang(k)), y, R * Math.sin(ang(k))); N.push(0, ny, 0); }
      for (let k = 0; k < 6; k++) { const a = c + 1 + k, b2 = c + 1 + ((k + 1) % 6); ny > 0 ? I.push(c, b2, a) : I.push(c, a, b2); }
    }
    return { P, N, I };
  };
  const box = (s) => {
    const P = [], N = [], I = [];
    for (const [ax, sg] of [[0, 1], [0, -1], [1, 1], [1, -1], [2, 1], [2, -1]]) {
      const u = (ax + 1) % 3, v = (ax + 2) % 3, b = P.length / 3;
      for (const [cu, cv] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) {
        const p = [0, 0, 0]; p[ax] = sg * s; p[u] = cu * s; p[v] = cv * s * sg; P.push(...p);
        const nn = [0, 0, 0]; nn[ax] = sg; N.push(...nn);
      }
      I.push(b, b + 1, b + 2, b, b + 2, b + 3);
    }
    return { P, N, I };
  };
  const mesh = (g, material, name) => ({ name, primitives: [{ attributes: {
    POSITION: acc(g.P, 'VEC3', { vertex: true, minmax: true }), NORMAL: acc(g.N, 'VEC3', { vertex: true }) },
    indices: acc(g.I, 'SCALAR', { indices: true }), material }] });
  const H6 = hex(), BX = box(0.15);
  json.materials = [
    { name: 'coral', pbrMetallicRoughness: { baseColorFactor: [0.8, 0.25, 0.2, 1], metallicFactor: 0, roughnessFactor: 0.45 } },
    { name: 'beacon', pbrMetallicRoughness: { baseColorFactor: [0.05, 0.45, 0.9, 1] }, extensions: { KHR_materials_unlit: {} } },
  ];
  json.extensionsUsed = ['KHR_materials_unlit'];
  json.meshes = [mesh(H6, 0, 'hexprism'), mesh(BX, 1, 'beaconbox')];
  json.nodes = [
    { name: 'totem', children: [1, 3] },
    { name: 'arm', translation: [0, 1, 0], mesh: 0, children: [2] },
    { name: 'tip', translation: [0.9, 0.5, 0], scale: [0.5, 0.5, 0.5], mesh: 0 },
    { name: 'beacon', translation: [0, 2.4, 0], mesh: 1 },
  ];
  json.scenes = [{ nodes: [0] }]; json.scene = 0;
  // animation, 2 s
  const qy = (deg) => { const h = (deg * Math.PI) / 360; return [0, Math.sin(h), 0, Math.cos(h)]; };
  const qz = (deg) => { const h = (deg * Math.PI) / 360; return [0, 0, Math.sin(h), Math.cos(h)]; };
  const T = { rot: [0, 1, 2], step: [0, 0.5, 1.5], tip: [0, 2] };
  const K = {
    armRot: [qy(0), qy(120), qy(240)],
    tipRot: [qz(0), qz(350)],               // stored as +350 deg: dot(q0, q1) < 0, the short way is -10 deg
    beaconY: [2.4, 2.8, 2.2],
    // CUBICSPLINE: per key [in-tangent, value, out-tangent], tangents in units per second
    tipScale: [[0, 0, 0], [0.5, 0.5, 0.5], [0.6, 0.6, 0.6], [-0.3, -0.3, -0.3], [0.9, 0.9, 0.9], [0, 0, 0]],
  };
  const tIn = (t) => acc(t, 'SCALAR', { minmax: true });
  json.animations = [{ name: 'spin', samplers: [
    { input: tIn(T.rot), output: acc(K.armRot.flat(), 'VEC4'), interpolation: 'LINEAR' },
    { input: tIn(T.tip), output: acc(K.tipRot.flat(), 'VEC4'), interpolation: 'LINEAR' },
    { input: tIn(T.step), output: acc(K.beaconY.flatMap((y) => [0, y, 0]), 'VEC3'), interpolation: 'STEP' },
    { input: tIn(T.tip), output: acc(K.tipScale.flat(), 'VEC3'), interpolation: 'CUBICSPLINE' },
  ], channels: [
    { sampler: 0, target: { node: 1, path: 'rotation' } }, { sampler: 1, target: { node: 2, path: 'rotation' } },
    { sampler: 2, target: { node: 3, path: 'translation' } }, { sampler: 3, target: { node: 2, path: 'scale' } },
  ] }];
  json.buffers.push({ byteLength: Math.ceil(byteLength / 4) * 4 });
  return { glb: packGlb(json, parts, byteLength), json, geo: { H6, BX }, T, K };
}
function packGlb(json, parts, binLen) {
  const enc = new TextEncoder().encode(JSON.stringify(json));
  const jl = Math.ceil(enc.length / 4) * 4, bl = Math.ceil(binLen / 4) * 4, total = 12 + 8 + jl + 8 + bl;
  const out = new Uint8Array(total), dv = new DataView(out.buffer);
  dv.setUint32(0, 0x46546c67, true); dv.setUint32(4, 2, true); dv.setUint32(8, total, true);
  dv.setUint32(12, jl, true); dv.setUint32(16, 0x4e4f534a, true); out.fill(0x20, 20, 20 + jl); out.set(enc, 20);
  let o = 20 + jl; dv.setUint32(o, bl, true); dv.setUint32(o + 4, 0x004e4942, true); o += 8;
  for (const p of parts) { out.set(p, o); o += p.length; }
  return out.buffer;
}
// GLB reader (independent of PlayCanvas): returns { json, bin }
function readGlb(buf) {
  const dv = new DataView(buf);
  if (dv.getUint32(0, true) !== 0x46546c67 || dv.getUint32(4, true) !== 2) throw new Error('not a glTF 2 GLB');
  const jl = dv.getUint32(12, true), json = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 20, jl)));
  const o = 20 + jl, bin = o < buf.byteLength ? new Uint8Array(buf, o + 8, dv.getUint32(o, true)) : null;
  return { json, bin, length: dv.getUint32(8, true) };
}

const { glb, json, geo, T, K } = buildGlb();
const loadContainer = (name, buffer) => new Promise((resolve, reject) => {
  const asset = new pc.Asset(name, 'container', { url: name, filename: name, contents: buffer });
  asset.once('load', () => resolve(asset)); asset.once('error', (e) => reject(e));
  app.assets.add(asset); app.assets.load(asset);
});

// ---------- 1. load
const asset = await loadContainer('totem.glb', glb);
const res = asset.resource;
check(asset.loaded && res.renders.length === 2 && res.materials.length === 2 && res.animations.length === 1,
  `container loaded from in-memory GLB (${glb.byteLength} bytes): ${res.renders.length} renders, ${res.materials.length} materials, ${res.animations.length} animation`);
const meshOf = (i) => res.renders[i].resource.meshes[0];
for (const [i, g, nm] of [[0, geo.H6, 'hexprism'], [1, geo.BX, 'beaconbox']]) {
  const m = meshOf(i);
  check(m.vertexBuffer.numVertices === g.P.length / 3 && m.primitive[0].count === g.I.length,
    `${nm}: ${m.vertexBuffer.numVertices} vertices / ${m.primitive[0].count} indices = written ${g.P.length / 3} / ${g.I.length}`);
}

// ---------- 2. materials
const srgb = (c) => (c <= 0.0031308 ? c * 12.92 : 1.055 * c ** (1 / 2.4) - 0.055);
const near = (a, b, e = 1e-6) => a.every((v, i) => Math.abs(v - b[i]) <= e);
const [coral, beaconMat] = res.materials.map((a) => a.resource);
const fCoral = json.materials[0].pbrMetallicRoughness.baseColorFactor, fBeacon = json.materials[1].pbrMetallicRoughness.baseColorFactor;
check(near([coral.diffuse.r, coral.diffuse.g, coral.diffuse.b], fCoral.slice(0, 3).map(srgb)),
  `lit material: diffuse = sRGB(baseColorFactor) (${[coral.diffuse.r, coral.diffuse.g, coral.diffuse.b].map((v) => v.toFixed(4)).join(', ')})`);
check(coral.useMetalness && coral.metalness === 0 && coral.glossInvert && Math.abs(coral.gloss - 0.45) < 1e-9, 'lit material: metalness 0, roughness 0.45 kept as gloss with glossInvert');
check(beaconMat.useLighting === false && near([beaconMat.emissive.r, beaconMat.emissive.g, beaconMat.emissive.b], fBeacon.slice(0, 3).map(srgb)) &&
  beaconMat.diffuse.r === 1, 'KHR_materials_unlit: useLighting false, colour moved to emissive (sRGB), diffuse white');

// ---------- scene
app.scene.ambientLight = new pc.Color(0.25, 0.25, 0.3); // same values as `amb` below
const camera = new pc.Entity('camera');
camera.addComponent('camera', { clearColor: new pc.Color(...CLEAR), fov: 36, farClip: 50 });
camera.setPosition(0.5, 2.4, 5.6); camera.lookAt(0.3, 1.75, 0);
app.root.addChild(camera);
const sun = new pc.Entity('sun');
sun.addComponent('light', { type: 'directional', color: new pc.Color(1, 0.97, 0.92), intensity: 1.3 });
sun.setEulerAngles(45, 35, 0); app.root.addChild(sun);

// ---------- 3. hierarchy
const inst = res.instantiateRenderEntity();
app.root.addChild(inst);
const node = (n) => inst.findByName(n);
let trsOk = true;
for (const n of json.nodes) {
  const e = node(n.name);
  if (!e) { trsOk = false; continue; }
  const p = e.getLocalPosition(), s = e.getLocalScale();
  trsOk &&= near([p.x, p.y, p.z], n.translation ?? [0, 0, 0]) && near([s.x, s.y, s.z], n.scale ?? [1, 1, 1]);
}
check(trsOk && node('tip').parent === node('arm') && node('beacon').parent === node('totem'), 'instantiated hierarchy: names, parents, local translation and scale equal the glTF nodes');

// ---------- 4. animation
const q = (e) => { const r = e.getLocalRotation(); return [r.x, r.y, r.z, r.w]; };
const qAngle = (a, b) => 2 * Math.acos(Math.min(1, Math.abs(a.reduce((s, v, i) => s + v * b[i], 0)))) * 180 / Math.PI;
const norm = (v) => { const l = Math.hypot(...v); return v.map((x) => x / l); };
const keyed = (times, t) => { let i = 0; while (i < times.length - 2 && t >= times[i + 1]) i++; return [i, (t - times[i]) / (times[i + 1] - times[i])]; };
const nlerp = (a, b, u) => { const d = a.reduce((s, v, i) => s + v * b[i], 0) < 0 ? -1 : 1; return norm(a.map((v, i) => v * (1 - u) + d * b[i] * u)); };
const slerp = (a, b, u) => {
  let d = a.reduce((s, v, i) => s + v * b[i], 0); const bb = d < 0 ? b.map((v) => -v) : b; d = Math.abs(d);
  const th = Math.acos(Math.min(1, d)), s = Math.sin(th);
  return s < 1e-9 ? a : a.map((v, i) => (Math.sin((1 - u) * th) * v + Math.sin(u * th) * bb[i]) / s);
};
const hermite = (t) => { // glTF CUBICSPLINE between keys 0 and 1 (td = 2 s)
  const td = T.tip[1] - T.tip[0], s = (t - T.tip[0]) / td, s2 = s * s, s3 = s2 * s;
  const [, v0, b0, a1, v1] = K.tipScale;
  return v0.map((_, i) => (2 * s3 - 3 * s2 + 1) * v0[i] + td * (s3 - 2 * s2 + s) * b0[i] + (-2 * s3 + 3 * s2) * v1[i] + td * (s3 - s2) * a1[i]);
};
inst.addComponent('anim', { activate: true });
inst.anim.assignAnimation('spin', res.animations[0].resource);
const DT = 1 / 20;
const samples = [];
let t = 0;
app.update(0);
for (let k = 0; k <= 60; k++) { // 0 .. 3 s, past the 2 s end -> loops
  const tl = t % 2;
  const [i, u] = keyed(T.rot, Math.min(tl, 2));
  samples.push({ t, tl, arm: q(node('arm')), tip: q(node('tip')), by: node('beacon').getLocalPosition().y, sc: node('tip').getLocalScale().x,
    slerp: slerp(K.armRot[i], K.armRot[i + 1], u), nlerp: nlerp(K.armRot[i], K.armRot[i + 1], u) });
  app.update(DT); t += DT;
}
const inside = samples.filter((s) => s.t <= 2 - 1e-9);
const errN = Math.max(...inside.map((s) => qAngle(s.arm, s.nlerp))), errS = Math.max(...inside.map((s) => qAngle(s.arm, s.slerp)));
check(errN < 1e-3, `LINEAR rotation (120 deg per key) = normalised component lerp (nlerp): max ${errN.toExponential(1)} deg off`);
check(errS > 1, `...and not slerp, which the glTF sampler schema says should be used for rotations: up to ${errS.toFixed(2)} deg off between keys, 0 at the keys`);
const s1 = inside.find((s) => Math.abs(s.t - 1) < 1e-9), tipDeg = 2 * Math.atan2(s1.tip[2], s1.tip[3]) * 180 / Math.PI;
check(Math.abs(tipDeg - -5) < 1e-3, `rotation keyed 0 -> +350 deg turns the short way: tip at t=1 is ${tipDeg.toFixed(3)} deg (half of -10)`);
const offKey = (s) => T.step.every((k) => Math.abs(s.t - k) > 1e-6); // exactly on a key, float time can land either side
const stepOk = inside.filter(offKey).every((s) => Math.abs(s.by - K.beaconY[s.t < T.step[1] - 1e-9 ? 0 : s.t < T.step[2] - 1e-9 ? 1 : 2]) < 1e-6);
check(stepOk, 'STEP translation holds each key until the next (2.4 / 2.8 / 2.2)');
const errC = Math.max(...inside.map((s) => Math.abs(s.sc - hermite(s.t)[0])));
check(errC < 1e-5, `CUBICSPLINE scale = glTF Hermite with tangents x key spacing: max ${errC.toExponential(1)} off`);
const loopOk = samples.filter((s) => s.t > 2 + 1e-9).every((s) => { const o = samples.find((x) => Math.abs(x.t - (s.t - 2)) < 1e-9); return qAngle(o.arm, s.arm) < 1e-3 && Math.abs(o.sc - s.sc) < 1e-5; });
check(loopOk, 'past the 2 s end the clip loops: t and t-2 give the same pose');

// ---------- 5. pixels: one animated frame per 0.5 s for the gallery strip, beacon colour check on each
const frames = [];
inst.anim.enabled = false; // pose by hand from here: drive the evaluator at chosen times
const track = res.animations[0].resource;
const poseAt = (tt) => { inst.anim.enabled = true; inst.anim.baseLayer.activeStateCurrentTime = tt; app.update(0); inst.anim.enabled = false; };
const lin = (c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
const amb = [0.25, 0.25, 0.3];
const wantBeacon = fBeacon.slice(0, 3).map((c) => Math.round(255 * srgb(c)));
const wantWithAmbient = fBeacon.slice(0, 3).map((c, k) => Math.round(255 * srgb(Math.min(1, c + lin(amb[k])))));
const beaconPixel = (px) => {
  const p = camera.camera.worldToScreen(node('beacon').getPosition());
  const o = (Math.round(p.y) * W + Math.round(p.x)) * 4; return [px[o], px[o + 1], px[o + 2]];
};
const within1 = (a, b) => a.every((v, k) => Math.abs(v - b[k]) <= 1);
// The unlit extension leaves diffuse = white and only turns lighting off: scene ambient is still added.
poseAt(0.25); app.render();
const withAmbient = beaconPixel(await ctx.read());
check(within1(withAmbient, wantWithAmbient) && !within1(withAmbient, wantBeacon),
  `unlit beacon under ambient ${amb}: ${withAmbient} = sRGB(factor + linear ambient) ${wantWithAmbient}, not the unlit ${wantBeacon}`);
beaconMat.diffuse.set(0, 0, 0); beaconMat.update(); // fix: black diffuse removes the ambient term
let beaconOk = true, timeOk = true;
for (const tt of [0.25, 0.75, 1.25, 1.75]) {
  poseAt(tt);
  const [i, u] = keyed(T.rot, tt);
  timeOk &&= qAngle(q(node('arm')), nlerp(K.armRot[i], K.armRot[i + 1], u)) < 1e-3;
  app.render();
  const px = await ctx.read();
  beaconOk &&= within1(beaconPixel(px), wantBeacon);
  frames.push(px);
}
check(timeOk, 'setting baseLayer.activeStateCurrentTime poses the clip at that time (used for the frames)');
check(beaconOk, `with diffuse set to black the beacon reads round(255 * sRGB(factor)) = ${wantBeacon} (+-1) in all 4 frames`);
const f0 = frames[0];
// the clear colour is written as given (0.07 -> 18), not sRGB-encoded like material colours
check([f0[0], f0[1], f0[2]].every((v, k) => Math.abs(v - Math.round(255 * CLEAR[k])) <= 1), `corner pixel = clear colour x 255 (${f0[0]},${f0[1]},${f0[2]}), no sRGB encoding`);
let lit = 0; for (let i = 0; i < W * H; i++) lit += Math.abs(f0[i * 4] - f0[0]) > 3 || Math.abs(f0[i * 4 + 2] - f0[2]) > 3;
check(lit / (W * H) > 0.03 && lit / (W * H) < 0.6, `frame not blank: ${(100 * lit / (W * H)).toFixed(1)}% of pixels differ from the clear colour`);
check(frames.some((f, k) => k > 0 && f.some((v, i) => v !== f0[i])), 'the four poses render differently');

// ---------- 6. export with pc.GltfExporter and load again
poseAt(0);
const exported = await new pc.GltfExporter().build(inst);
const { json: ej, bin, length } = readGlb(exported);
const names = ej.nodes.map((n) => n.name);
check(length === exported.byteLength && ['totem', 'arm', 'tip', 'beacon'].every((n) => names.includes(n)),
  `exported GLB (${exported.byteLength} bytes) parses with our reader; nodes ${names.join(', ')}`);
const meshCounts = (m) => { const p = m.primitives[0]; return `${ej.accessors[p.attributes.POSITION].count}/${ej.accessors[p.indices].count}`; };
const byNode = Object.fromEntries(ej.nodes.filter((n) => n.mesh !== undefined).map((n) => [n.name, n.mesh]));
check(meshCounts(ej.meshes[byNode.arm]) === `${geo.H6.P.length / 3}/${geo.H6.I.length}` && meshCounts(ej.meshes[byNode.beacon]) === `${geo.BX.P.length / 3}/${geo.BX.I.length}` && bin.length > 0,
  `exported meshes keep their vertex/index counts (arm ${meshCounts(ej.meshes[byNode.arm])}, beacon ${meshCounts(ej.meshes[byNode.beacon])})`);
check(ej.meshes.length === 3 && byNode.arm !== byNode.tip && ej.meshes[byNode.arm].primitives[0].attributes.POSITION !== ej.meshes[byNode.tip].primitives[0].attributes.POSITION,
  `the hexprism shared by arm and tip is written twice: ${json.meshes.length} meshes in, ${ej.meshes.length} out, separate accessors`);
const eUnlit = ej.materials.find((m) => m.extensions?.KHR_materials_unlit), eLit = ej.materials.find((m) => !m.extensions?.KHR_materials_unlit);
check(eUnlit && eLit && near(eUnlit.pbrMetallicRoughness.baseColorFactor.slice(0, 3), fBeacon.slice(0, 3), 1e-6) && near(eLit.pbrMetallicRoughness.baseColorFactor.slice(0, 3), fCoral.slice(0, 3), 1e-6),
  'exported materials: KHR_materials_unlit kept, baseColorFactor back to the written linear values (1e-6)');
check(!ej.animations?.length, `the export has ${ej.animations?.length ?? 0} animations: it writes the current pose, not the clip`);
app.render(); const before = await ctx.read();
inst.enabled = false;
const again = await loadContainer('exported.glb', exported);
for (const a of again.resource.materials) if (!a.resource.useLighting) { a.resource.diffuse.set(0, 0, 0); a.resource.update(); } // same unlit fix
const inst2 = again.resource.instantiateRenderEntity(); app.root.addChild(inst2);
app.update(0); app.render(); const after = await ctx.read();
let diff = 0, maxd = 0; for (let i = 0; i < before.length; i++) { const d = Math.abs(before[i] - after[i]); diff += d > 0; maxd = Math.max(maxd, d); }
check(maxd <= 2, `re-imported export renders like the original: ${diff} channel values differ, max ${maxd}`);

// ---------- gallery strip: the four animated poses side by side
const strip = new Uint8Array(W * 4 * H * 4);
frames.forEach((f, k) => { for (let y = 0; y < H; y++) strip.set(f.subarray(y * W * 4, (y + 1) * W * 4), (y * W * 4 + k * W) * 4); });
const file = `${outDir}/playcanvas-gltf-roundtrip.png`;
writePNG(file, W * 4, H, strip);
console.log(`wrote ${file}`);
process.exit(fail);
