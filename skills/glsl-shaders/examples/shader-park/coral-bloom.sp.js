// Shader Park sculpture (sculpt code, not plain JS): an orb of seven blended petals that breathe with
// 3D noise. Shader Park turns this into a raymarched GLSL fragment shader; scripts/sp-to-frag.mjs
// compiles it with shader-park-core and ports the result to GLSL ES 1.00 for the headless renderer.
// input(value, min, max) makes a uniform named after the variable (a slider in the Shader Park editor);
// the port freezes it at its default.
let swell = input(0.6, 0.0, 1.0);
setMaxIterations(160);
setStepSize(0.6);

let t = time * 0.35;
rotateX(0.85);
rotateY(t);

// one noise field drives both the surface displacement and the colour
let s = getSpace();
let n = noise(s * 3.2 + vec3(0.0, t, 0.0));

color(hsv2rgb(vec3(0.58 + n * 0.45 + length(s) * 0.3, 0.7, 0.95)));
metal(0.25);
shine(0.7);
occlusion(0.7);

// core
sphere(0.22 + n * 0.03);
blend(0.12);

// petals: radial repetition, then a squashed torus tilted out of the plane
shape(() => {
  repeatRadial(7);
  displace(0.3, 0.0, 0.0);
  rotateZ(0.6 + swell * 0.4 * nsin(t * 2.0));
  torus(0.15, 0.035 + n * 0.012);
})();
blend(0.08);

// rim of small beads
shape(() => {
  repeatRadial(21);
  displace(0.52, 0.0, 0.0);
  sphere(0.035 + n * 0.01);
})();
