// Babylon.js headless (NullEngine): no GPU, no canvas. Tests scene logic you can trust in CI:
//  1) scene graph: child world position under a rotated + scaled parent (vs hand-computed matrix)
//  2) keyframe Animation: a linear float track and an eased Vector3 track sampled at fixed frames
//  3) NodeMaterial built in code: block graph -> generated GLSL contains our uniform + transform chain,
//     and serialize() -> Parse() round-trips the block count.
// Prints numbers and exits non-zero on any mismatch (no PNG: NullEngine renders nothing).
// Usage: node babylon-nullengine.mjs
import { loadCJS } from '../../scripts/headless.mjs';
const BABYLON = loadCJS('babylonjs');
const { Vector3, Quaternion, Animation, Color3 } = BABYLON;

let fails = 0;
const near = (a, b, eps = 1e-5) => Math.abs(a - b) <= eps;
function check(name, ok, detail) { console.log(`${ok ? 'OK  ' : 'FAIL'} ${name}${detail ? ': ' + detail : ''}`); if (!ok) fails++; }

const engine = new BABYLON.NullEngine();          // logs "Babylon.js vX - Null engine"
const scene = new BABYLON.Scene(engine);
new BABYLON.FreeCamera('cam', new Vector3(0, 2, -10), scene);

// ---- 1) scene graph -------------------------------------------------------------------------------
const parent = new BABYLON.TransformNode('parent', scene);
parent.position.set(2, 0, 0);
parent.rotation.y = Math.PI / 2;                  // +90 deg about Y (left-handed: +X -> -Z)
parent.scaling.set(2, 2, 2);
const child = BABYLON.MeshBuilder.CreateBox('child', { size: 1 }, scene);
child.parent = parent;
child.position.set(1, 0.5, 0);
child.computeWorldMatrix(true);
const p = child.getAbsolutePosition();
// expected: parent.pos + R_y(90) * (scale * local) ; R_y(90) maps (x,y,z) -> (z, y, -x) in Babylon
const exp = new Vector3(2 + 2 * 0, 2 * 0.5, -2 * 1);
check('child world position', near(p.x, exp.x) && near(p.y, exp.y) && near(p.z, exp.z),
  `(${p.x.toFixed(4)}, ${p.y.toFixed(4)}, ${p.z.toFixed(4)}) expected (${exp.x}, ${exp.y}, ${exp.z})`);
const bb = child.getBoundingInfo().boundingBox;    // world-space AABB: box size 1 * scale 2 = 2 wide
check('world AABB size', near(bb.maximumWorld.x - bb.minimumWorld.x, 2) && near(bb.maximumWorld.y - bb.minimumWorld.y, 2),
  `${(bb.maximumWorld.x - bb.minimumWorld.x).toFixed(3)} x ${(bb.maximumWorld.y - bb.minimumWorld.y).toFixed(3)}`);

// ---- 2) keyframe animation (frame-driven, deterministic) -------------------------------------------
const fps = 30;
const spin = new Animation('spin', 'rotation.y', fps, Animation.ANIMATIONTYPE_FLOAT, Animation.ANIMATIONLOOPMODE_CYCLE);
spin.setKeys([{ frame: 0, value: 0 }, { frame: 60, value: 2 * Math.PI }]);
const hop = new Animation('hop', 'position', fps, Animation.ANIMATIONTYPE_VECTOR3, Animation.ANIMATIONLOOPMODE_CONSTANT);
hop.setKeys([{ frame: 0, value: new Vector3(0, 0, 0) }, { frame: 30, value: new Vector3(0, 3, 0) }, { frame: 60, value: new Vector3(4, 0, 0) }]);
const ease = new BABYLON.QuadraticEase(); ease.setEasingMode(BABYLON.EasingFunction.EASINGMODE_EASEINOUT);
hop.setEasingFunction(ease);

check('linear float @15', near(spin.evaluate(15), Math.PI / 2), spin.evaluate(15).toFixed(6));
check('linear float @45', near(spin.evaluate(45), 1.5 * Math.PI), spin.evaluate(45).toFixed(6));
// ease-in-out quadratic at gradient 0.5 is exactly 0.5 -> midpoint of keys 0..30 at frame 15
const h15 = hop.evaluate(15);
check('eased vec3 @15 (midpoint)', near(h15.y, 1.5), `y=${h15.y.toFixed(6)}`);
const h7 = hop.evaluate(7.5);                     // gradient 0.25 -> easeInOut = 2*0.25^2 = 0.125
check('eased vec3 @7.5', near(h7.y, 3 * 0.125), `y=${h7.y.toFixed(6)} expected ${(3 * 0.125).toFixed(6)}`);

// drive the scene's animatable by explicit frames (no wall clock)
const mover = new BABYLON.TransformNode('mover', scene);
mover.animations = [spin];
const anim = scene.beginAnimation(mover, 0, 60, true);
anim.goToFrame(20);
check('goToFrame(20) applies value', near(mover.rotation.y, (20 / 60) * 2 * Math.PI), mover.rotation.y.toFixed(6));
anim.stop();

// ---- 3) NodeMaterial graph in code -----------------------------------------------------------------
const nm = new BABYLON.NodeMaterial('tinted', scene);
const pos = new BABYLON.InputBlock('position'); pos.setAsAttribute('position');
const world = new BABYLON.InputBlock('world'); world.setAsSystemValue(BABYLON.NodeMaterialSystemValues.World);
const vp = new BABYLON.InputBlock('viewProjection'); vp.setAsSystemValue(BABYLON.NodeMaterialSystemValues.ViewProjection);
const wPos = new BABYLON.TransformBlock('worldPos'); pos.connectTo(wPos); world.connectTo(wPos);
const clip = new BABYLON.TransformBlock('clipPos'); wPos.connectTo(clip); vp.connectTo(clip);
const vout = new BABYLON.VertexOutputBlock('vout'); clip.connectTo(vout);
const tint = new BABYLON.InputBlock('tint'); tint.value = new Color3(1, 0.4, 0.2); tint.isConstant = false;
const fout = new BABYLON.FragmentOutputBlock('fout'); tint.connectTo(fout);
nm.addOutputNode(vout); nm.addOutputNode(fout);

// build() is async under NullEngine: wait for onBuildObservable before reading compiledShaders
await new Promise((resolve, reject) => {
  const timer = setTimeout(() => reject(new Error('NodeMaterial build timed out')), 5000);
  nm.onBuildObservable.addOnce(() => { clearTimeout(timer); resolve(); });
  nm.build(false);                                // true = also print the shader to the console
});
const glsl = nm.compiledShaders;
check('generated GLSL has u_tint', /uniform vec3 u_tint/.test(glsl), `${glsl.length} chars`);
check('vertex chain world*pos then viewProjection',
  /u_world \* vec4\(position, 1\.0\)/.test(glsl) && /u_viewProjection \*/.test(glsl));
const blocks = nm.attachedBlocks.length;
const json = nm.serialize();
const copy = BABYLON.NodeMaterial.Parse(json, scene);
check('serialize/Parse round-trip', copy.attachedBlocks.length === blocks && json.blocks.length === blocks,
  `${blocks} blocks, ${JSON.stringify(json).length} bytes JSON`);
child.material = nm;

scene.dispose(); engine.dispose();
console.log(fails ? `babylon: ${fails} FAILED` : 'babylon: all checks OK');
process.exit(fails ? 1 : 0);
