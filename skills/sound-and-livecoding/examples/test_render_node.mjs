// Offline render + measurement of the browser audio code, in Node, via node-web-audio-api.
// Usage: node test_render_node.mjs <depsDir with node_modules> <outDir>
// Exit 0 pass, 1 fail, 3 = node-web-audio-api could not load (caller decides whether to skip).
import fs from 'fs'; import path from 'path'; import { createRequire } from 'module'; import { pathToFileURL } from 'url';
import { adsr, kick, hat, pluck, fmBell } from './webaudio-voices.js';
import { PatternScheduler } from './pattern-scheduler.js';
import { groove, voiceFor } from './strudel-groove.js';
import { buildSong } from './tone-song.js';

const [DEPS, OUT] = process.argv.slice(2);
const req = createRequire(path.resolve(DEPS, 'package.json'));
const imp = (name) => import(pathToFileURL(req.resolve(name)).href);
let wa; try { wa = await imp('node-web-audio-api'); } catch (e) { console.log('node-web-audio-api unavailable:', e.message); process.exit(3); }
const SR = 44100, report = {}; let ok = true;
const check = (name, pass, info) => { report[name] = { pass, ...info }; ok &&= pass; console.log(`${pass ? 'PASS' : 'FAIL'} ${name} ${JSON.stringify(info)}`); };

async function render(seconds, build) {
  const ctx = new wa.OfflineAudioContext(1, Math.round(seconds * SR), SR);
  build(ctx, ctx.destination);
  return (await ctx.startRendering()).getChannelData(0).slice();
}
function writeWav(file, x) {
  const b = Buffer.alloc(44 + x.length * 2), w = (s, o) => b.write(s, o);
  w('RIFF', 0); b.writeUInt32LE(36 + x.length * 2, 4); w('WAVEfmt ', 8); b.writeUInt32LE(16, 16);
  b.writeUInt16LE(1, 20); b.writeUInt16LE(1, 22); b.writeUInt32LE(SR, 24); b.writeUInt32LE(SR * 2, 28);
  b.writeUInt16LE(2, 32); b.writeUInt16LE(16, 34); w('data', 36); b.writeUInt32LE(x.length * 2, 40);
  x.forEach((v, i) => b.writeInt16LE(Math.round(Math.max(-1, Math.min(1, v)) * 32767), 44 + 2 * i));
  fs.writeFileSync(file, b);
}
// Fundamental frequency with YIN (cumulative mean normalised difference, threshold 0.15, parabolic refine).
function pitch(x, i0, i1, fmin = 40, fmax = 2000) {
  const s = x.subarray(Math.round(i0), Math.round(i1)), W = Math.floor(s.length / 2);
  const lo = Math.floor(SR / fmax), hi = Math.min(Math.ceil(SR / fmin), W - 2);
  const c = new Float64Array(hi + 2); let run = 0; c[0] = 1;
  for (let L = 1; L <= hi + 1; L++) {
    let d = 0; for (let i = 0; i < W; i++) { const e = s[i] - s[i + L]; d += e * e; }
    run += d; c[L] = d * L / (run || 1);
  }
  let L = lo; while (L < hi && !(c[L] < 0.15 && c[L] <= c[L + 1])) L++;
  if (L >= hi) { L = lo; for (let k = lo; k < hi; k++) if (c[k] < c[L]) L = k; }
  const den = c[L - 1] - 2 * c[L] + c[L + 1];
  return SR / (L + (den ? (c[L - 1] - c[L + 1]) / (2 * den) : 0));
}
const rms = (x, i0, i1) => { let e = 0; for (let i = i0; i < i1; i++) e += x[i] * x[i]; return Math.sqrt(e / (i1 - i0)); };
function onsets(x, thr = 0.05, gap = 0.1) {         // threshold crossings of |x| after >= gap of quiet
  const out = []; let last = -1e9;
  for (let i = 0; i < x.length; i++) if (Math.abs(x[i]) > thr) { if (i - last > gap * SR) out.push(i / SR); last = i; }
  return out;
}
const near = (a, b, tol) => Math.abs(a - b) <= tol;

// 1. Voices
const env = await render(1.2, (ctx, d) => { const c = ctx.createConstantSource(), g = ctx.createGain();
  adsr(g.gain, 0.1, 0.5, { a: 0.05, d: 0.2, s: 0.5, r: 0.3 }); c.connect(g).connect(d); c.start(0.1); });
const at = (t) => env[Math.round(t * SR)];
check('adsr', near(at(0.15), 1, 0.02) && near(at(0.55), 0.5, 0.03) && at(0.9) < 0.06 && at(0.05) === 0,
  { peak: +at(0.15).toFixed(3), sustain: +at(0.55).toFixed(3), afterRelease: +at(0.9).toFixed(3) });
const pl = await render(1, (ctx, d) => pluck(ctx, d, 0, 220, 0.6));
const fpl = pitch(pl, 0.1 * SR, 0.3 * SR);
check('pluck_220Hz', near(fpl, 220, 2.2), { hz: +fpl.toFixed(2) });
const be = await render(2, (ctx, d) => fmBell(ctx, d, 0, 440));
const fbe = pitch(be, 1.0 * SR, 1.3 * SR, 100, 2000);
check('fmBell_440Hz_tail', near(fbe, 440, 4.4), { hz: +fbe.toFixed(2) });
const kk = await render(0.6, (ctx, d) => kick(ctx, d, 0));
const kEarly = pitch(kk, 0, 0.03 * SR, 40, 400), kLate = pitch(kk, 0.12 * SR, 0.3 * SR, 30, 200);
check('kick_sweep', kEarly > 90 && near(kLate, 50, 5), { earlyHz: +kEarly.toFixed(1), lateHz: +kLate.toFixed(1) });
const hh = await render(0.2, (ctx, d) => hat(ctx, d, 0));
let zc = 0; for (let i = 1; i < 0.04 * SR; i++) if ((hh[i - 1] < 0) !== (hh[i] < 0)) zc++;
check('hat_bright', zc / 2 / 0.04 > 4000, { zeroCrossRateHz: Math.round(zc / 2 / 0.04) });

// Latency added by a DynamicsCompressorNode (what Tone.Limiter/Compressor use): its look-ahead.
const comp = await render(0.3, (ctx, d) => { const o = ctx.createOscillator(), g = ctx.createGain(), c = ctx.createDynamicsCompressor();
  g.gain.setValueAtTime(0, 0); g.gain.setValueAtTime(0.8, 0.1); o.connect(g).connect(c).connect(d); o.start(0); });
const firstSound = comp.findIndex((v) => Math.abs(v) > 1e-4) / SR;
check('compressor_latency_info', firstSound > 0.1, { ms: +((firstSound - 0.1) * 1000).toFixed(2) });

// 2. Strudel pattern -> our voices (4 cycles at cps 0.5 = 8 s)
const S = await imp('@strudel/core'); const M = await imp('@strudel/mini'); M.miniAllStrings();
const pat = groove(S), CPS = 0.5;
let events = [];
const mix = await render(8.5, (ctx, d) => { const master = ctx.createGain(); master.gain.value = 0.5; master.connect(d);  // headroom for the sum
  events = new PatternScheduler(ctx, pat, { cps: CPS, origin: 0, play: voiceFor(ctx, master) }).renderRange(0, 4); });
writeWav(path.join(OUT, 'strudel_groove.wav'), mix);
const kicksOnly = await render(8.5, (ctx, d) => { const v = voiceFor(ctx, d);
  new PatternScheduler(ctx, pat, { cps: CPS, origin: 0, play: (val, t, dur) => val.s === 'bd' && v(val, t, dur) }).renderRange(0, 4); });
const bdHeard = onsets(kicksOnly), bdWant = Array.from({ length: 16 }, (_, k) => k * 0.5);
const count = (name) => events.filter((e) => e.value.s === name).length;
check('strudel_schedule', count('bd') === 16 && count('sd') === 8 && count('hh') === 16 && count('pluck') === 32 && count('bell') > 0,
  { bd: count('bd'), sd: count('sd'), hh: count('hh'), pluck: count('pluck'), bell: count('bell') });
check('strudel_kick_timing', bdHeard.length === 16 && bdHeard.every((t, k) => near(t, bdWant[k], 0.005)),
  { detected: bdHeard.length, maxErrMs: +(1000 * Math.max(...bdHeard.map((t, k) => Math.abs(t - bdWant[k])))).toFixed(2) });

// 3. Tone.js song rendered offline (4 bars at 120 BPM = 8 s)
for (const k of Object.keys(wa)) if (!(k in globalThis) && k !== 'default') globalThis[k] = wa[k];
globalThis.window ??= globalThis; globalThis.requestAnimationFrame ??= (cb) => setTimeout(cb, 16);
const Tone = await imp('tone');
async function renderTone(seconds, setup) {
  const native = new wa.OfflineAudioContext(1, Math.round(seconds * SR), SR);
  const ctx = new Tone.OfflineContext(native); Tone.setContext(ctx);
  const song = setup(); song.transport.start(0);
  const buf = await ctx.render(false); song.dispose();
  return buf.getChannelData(0).slice();
}
const steps = [];
const full = await renderTone(8.2, () => buildSong(Tone, { bpm: 120, onStep: (n) => steps.push(n) }));
writeWav(path.join(OUT, 'tone_song.wav'), full);
const peak = (x) => x.reduce((m, v) => Math.max(m, Math.abs(v)), 0);
check('no_clipping', peak(full) < 1 && peak(mix) < 1, { tonePeak: +peak(full).toFixed(3), strudelPeak: +peak(mix).toFixed(3) });
await new Promise((r) => setTimeout(r, 300));   // let Tone.Draw's animation-frame loop flush
check('tone_draw_hooks', steps.length > 0, { visualCallbacks: steps.length, kinds: [...new Set(steps)].join(',') });
check('tone_render_nonsilent', rms(full, 0, full.length) > 0.02, { rms: +rms(full, 0, full.length).toFixed(4), version: Tone.version });
const solo = (keep) => () => { const s = buildSong(Tone, { bpm: 120 }); for (const [k, p] of Object.entries(s.parts)) p.mute = k !== keep; return s; };
const tk = onsets(await renderTone(8.2, solo('kicks')), 0.05, 0.2), want = Array.from({ length: 17 }, (_, k) => k * 0.5); // 0..8 s
check('tone_kick_timing', tk.length === 17 && tk.every((t, k) => near(t, want[k], 0.005)),
  { detected: tk.length, maxErrMs: +(1000 * Math.max(...tk.map((t, k) => Math.abs(t - (want[k] ?? 1e9))))).toFixed(2) });
// Bass at 60 BPM so each 16th-note has a steady part to measure (the filter sweep in the first ~100 ms
// biases any pitch estimator by ~2 %).
const soloSlow = () => { const s = buildSong(Tone, { bpm: 60 }); for (const [k, p] of Object.entries(s.parts)) p.mute = k !== 'bassline'; return s; };
const bassWav = await renderTone(4.2, soloSlow);
const notes = { C2: 65.41, C3: 130.81, Eb2: 77.78, G1: 49.0, Bb1: 58.27 }, seq = ['C2', 'C2', 'C3', 'C2', 'Eb2', 'C2', 'G1', 'Bb1'];
const errs = seq.map((n, k) => { const f = pitch(bassWav, (k * 0.5 + 0.1) * SR, (k * 0.5 + 0.3) * SR, 35, 400); return Math.abs(f / notes[n] - 1); });
check('tone_bass_pitches', Math.max(...errs) < 0.005, { maxRelErr: +Math.max(...errs).toFixed(4), perNote: errs.map((e) => +e.toFixed(4)) });

fs.writeFileSync(path.join(OUT, 'render_report.json'), JSON.stringify(report, null, 1));
console.log(ok ? 'ALL RENDER CHECKS PASSED' : 'RENDER CHECKS FAILED');
process.exit(ok ? 0 : 1);
