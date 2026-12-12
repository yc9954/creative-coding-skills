// Plain Web Audio synthesis voices (no library). Works with any BaseAudioContext:
// AudioContext in a browser, OfflineAudioContext for rendering, node-web-audio-api in Node.
// Every voice schedules itself at an absolute context time `t` and cleans up (stop()) afterwards.
//   import { kick, hat, pluck, fmBell } from './webaudio-voices.js';
//   kick(ctx, ctx.destination, ctx.currentTime + 0.05);

// ADSR on an AudioParam. Peak at t+a, sustain level s*peak, release starts at t+dur.
export function adsr(param, t, dur, { a = 0.005, d = 0.1, s = 0.6, r = 0.2 } = {}, peak = 1) {
  param.cancelScheduledValues(t);
  param.setValueAtTime(0, t);
  param.linearRampToValueAtTime(peak, t + a);
  param.setTargetAtTime(s * peak, t + a, d / 3);              // exp decay, ~95 % done after d
  param.setValueAtTime(s * peak, t + Math.max(dur, a + d));   // anchor before the release
  param.setTargetAtTime(0, t + Math.max(dur, a + d), r / 3);
  return t + Math.max(dur, a + d) + r;                         // time the voice is silent
}

// Kick: sine with a fast pitch drop (150 -> 50 Hz) and an exponential amp decay.
export function kick(ctx, dest, t, { f0 = 150, f1 = 50, decay = 0.35, gain = 0.9 } = {}) {
  const o = ctx.createOscillator(), g = ctx.createGain();
  o.frequency.setValueAtTime(f0, t);
  o.frequency.exponentialRampToValueAtTime(f1, t + 0.08);
  g.gain.setValueAtTime(0, t);
  g.gain.linearRampToValueAtTime(gain, t + 0.002);
  g.gain.exponentialRampToValueAtTime(0.001, t + decay);
  o.connect(g).connect(dest);
  o.start(t); o.stop(t + decay + 0.05);
}

// Hi-hat: high-passed noise burst. Noise buffer is made once per context from a seeded LCG.
const noiseCache = new WeakMap();
function noiseBuffer(ctx, seconds = 0.5, seed = 1) {
  if (noiseCache.has(ctx)) return noiseCache.get(ctx);
  const n = Math.floor(ctx.sampleRate * seconds), buf = ctx.createBuffer(1, n, ctx.sampleRate);
  const d = buf.getChannelData(0); let x = seed >>> 0;
  for (let i = 0; i < n; i++) { x = (1664525 * x + 1013904223) >>> 0; d[i] = x / 2147483648 - 1; }
  noiseCache.set(ctx, buf); return buf;
}
export function hat(ctx, dest, t, { decay = 0.05, gain = 0.25, cutoff = 7000 } = {}) {
  const src = ctx.createBufferSource(), hp = ctx.createBiquadFilter(), g = ctx.createGain();
  src.buffer = noiseBuffer(ctx);
  hp.type = 'highpass'; hp.frequency.value = cutoff;
  g.gain.setValueAtTime(gain, t);
  g.gain.exponentialRampToValueAtTime(0.001, t + decay);
  src.connect(hp).connect(g).connect(dest);
  src.start(t); src.stop(t + decay + 0.02);
}

// Subtractive "pluck"/bass: detuned saws -> low-pass with its own envelope -> ADSR amp.
export function pluck(ctx, dest, t, freq, dur = 0.2,
  { cutoff = 300, envAmount = 3000, q = 4, detune = 7, gain = 0.3, amp = {} } = {}) {
  const f = ctx.createBiquadFilter(), g = ctx.createGain();
  f.type = 'lowpass'; f.Q.value = q;
  f.frequency.setValueAtTime(cutoff + envAmount, t);
  f.frequency.setTargetAtTime(cutoff, t, 0.06);
  const end = adsr(g.gain, t, dur, { a: 0.003, d: 0.15, s: 0.5, r: 0.15, ...amp }, gain);
  for (const cents of [-detune, detune]) {
    const o = ctx.createOscillator();
    o.type = 'sawtooth'; o.frequency.value = freq; o.detune.value = cents;
    o.connect(f); o.start(t); o.stop(end + 0.05);
  }
  f.connect(g).connect(dest);
}

// 2-operator FM bell: modulator (ratio 3.5) drives carrier frequency; index decays -> timbre darkens.
export function fmBell(ctx, dest, t, freq, { ratio = 3.5, index = 4, decay = 1.5, gain = 0.25 } = {}) {
  const car = ctx.createOscillator(), mod = ctx.createOscillator();
  const modGain = ctx.createGain(), g = ctx.createGain();
  car.frequency.value = freq; mod.frequency.value = freq * ratio;
  modGain.gain.setValueAtTime(index * freq * ratio, t);          // peak deviation in Hz
  modGain.gain.exponentialRampToValueAtTime(0.01 * freq, t + decay);
  g.gain.setValueAtTime(0, t);
  g.gain.linearRampToValueAtTime(gain, t + 0.003);
  g.gain.exponentialRampToValueAtTime(0.001, t + decay);
  mod.connect(modGain).connect(car.frequency);
  car.connect(g).connect(dest);
  for (const o of [car, mod]) { o.start(t); o.stop(t + decay + 0.05); }
}

export const midiToFreq = (m) => 440 * 2 ** ((m - 69) / 12);
export function noteToMidi(name) {            // 'c3', 'eb4', 'f#2' -> MIDI number (c4 = 60)
  const m = /^([a-gA-G])([#b]?)(-?\d+)$/.exec(String(name).trim());
  if (!m) return Number(name);
  const pc = { c: 0, d: 2, e: 4, f: 5, g: 7, a: 9, b: 11 }[m[1].toLowerCase()];
  return 12 * (Number(m[3]) + 1) + pc + (m[2] === '#' ? 1 : m[2] === 'b' ? -1 : 0);
}
