// Hydra (hydra-synth 1.4.0) sketches written as functions of (h, a) so they run in non-global mode
// in a page (h = hydra.synth, a = h.a) and in the Node GLSL check (hydra_check.mjs).
// Arrow functions as arguments are evaluated every frame -> live audio modulation.
// a.fft[i] are the Meyda mic bins after a.setBins(n); 0..1 after a.setScale / a.setCutoff.

// 1. Audio kaleidoscope: bass drives oscillator offset, mids the number of mirror sides, highs warping.
export function audioKaleid(h, a) {
  const { osc, noise } = h;
  osc(20, 0.05, () => a.fft[0] * 2)
    .kaleid(() => 3 + Math.floor(a.fft[1] * 5))
    .color(0.9, 0.4, 1.0)
    .modulate(noise(3, 0.2), () => a.fft[2] * 0.5)
    .out(h.o0);
}

// 2. Feedback tunnel: o0 reads itself, zooms and rotates; a square pulses with the kick band.
export function feedbackTunnel(h, a) {
  const { src, shape } = h;
  src(h.o0).scale(1.01).rotate(0.002)
    .blend(shape(4, () => 0.2 + a.fft[0] * 0.3, 0.01).color(1, 0.5, 0.2), 0.15)
    .out(h.o0);
}

// 3. Two layers: voronoi on o1, oscillators on o2, mixed into o0 with a luma mask.
export function layered(h, a) {
  const { osc, voronoi, src } = h;
  voronoi(5, 0.3, () => a.fft[3] * 2).color(0.2, 0.6, 1).out(h.o1);
  osc(40, 0.1, 1.2).rotate(0.4).posterize(4, 0.6).out(h.o2);
  src(h.o1).layer(src(h.o2).mask(src(h.o1).luma(0.4, 0.1))).out(h.o0);
}

export const sketches = { audioKaleid, feedbackTunnel, layered };
