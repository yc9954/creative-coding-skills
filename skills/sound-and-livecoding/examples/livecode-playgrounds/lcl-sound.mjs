// LiveCodeLab-style sound, rendered offline: `play 'name', 'x---x---'` and `bpm`.
// Our own code on LiveCodeLab's model, read from its source (sound-system, pattern-player, time-keeper,
// samplebank, animation-loop); no code or samples copied. Drums are synthesized here.
//
// The model:
//   * A beat clock ticks every quarter beat (a 16th note): beat values 1, 1.25, 1.5, ... ; default bpm 100,
//     `bpm` clamps to 20..250 and a missing value means 100. A new bpm sets the spacing from the next tick.
//   * Each animation frame clears the sound queue and re-runs the program; every `play` call pushes
//     {name, pattern} (no de-duplication: the same line twice plays twice as loud).
//   * On each tick every queued pattern is tested, matching samples fire, and the queue is cleared, so a
//     pattern sounds only while the program keeps calling `play`, and at a frame rate below the tick rate
//     some steps are missed (nothing re-queued between two ticks).
//   * A pattern step is one character, a 16th note: index = |((beat - 1) * 4) mod length| after
//     whitespace is removed; only a lowercase `x` is a hit, so 'x--- x---' and 'x---x---' are the same.
//
//   node lcl-sound.mjs --selftest
//   node lcl-sound.mjs groove.lcl out.wav out.png [--seconds 8] [--edit 4.3:groove-b.lcl]
import { readFileSync, writeFileSync } from 'node:fs';
import { LiveSession } from './lcl-lang.mjs';
import { Image } from './raster.mjs';

export const SR = 44100;

// ---------- the three pieces of LiveCodeLab's sound path ----------
export function runPattern(pattern, beat) {
  const p = String(pattern).replace(/\s/g, '');
  if (p.length === 0) return undefined;
  return p[Math.abs(((beat - 1) * 4) % p.length)] === 'x';
}
export const clampBpm = (b) => (typeof b === 'number' && Number.isFinite(b) ? Math.max(20, Math.min(b, 250)) : 100);

// Names in LiveCodeLab's sample bank (names only; the audio files are not used). Numbered variants
// share a family; we synthesize the families in VOICES and report the rest as "no voice here".
const FAMILIES = { beep: 4, DJCastro: 26, ciack: 2, crash: 3, dish: 3, growl: 6, hiss: 3, hoover: 2, lowFlash: 2,
  mouth: 5, pianoLDChord: 4, pianoLHChord: 4, pianoRHChord: 4, rust: 3, scratch: 14, 'scratch-high': 2,
  'scratch-long': 4, 'scratch-med': 9, 'scratch-rough': 4, siren: 4, snap: 2, snare: 3, thump: 3, tap: 6,
  tense: 6, tic: 5, toc: 2, tranceKick: 4 };
const BANK = new Set(['alienBeep', 'bing', 'cosmos', 'detune', 'downstairs', 'glass', 'highHatClosed', 'highHatOpen', 'ride', 'voltage', 'warm']);
for (const [f, n] of Object.entries(FAMILIES)) { BANK.add(f); for (let i = 0; i < n; i++) BANK.add(f + i); }
for (let i = 0; i < 16; i++) BANK.add('penta' + i);
for (let i = 1; i <= 13; i++) BANK.add('tweet' + i);
BANK.add('tweet');
export const inBank = (name) => BANK.has(name);

// ---------- offline simulation: frames + ticks on one timeline ----------
// edits: [{ t, source }] sorted by t. Returns hits [{ t, beat, name }], ticks and warnings.
export function simulate(edits, seconds, { fps = 60, bpm = 100 } = {}) {
  const session = new LiveSession({ bpm });
  let src = '', ei = 0, queue = [], clockBpm = clampBpm(bpm);
  let beatCount = 1, beatFraction = 0, nextTick = 0, frame = 0;
  const hits = [], ticks = [], unknown = new Set();
  for (;;) {
    const tf = frame / fps;
    if (Math.min(tf, nextTick) > seconds) break;
    if (tf <= nextTick) {                         // animation frame: clear the queue, re-run the program
      while (ei < edits.length && edits[ei].t <= tf) { src = edits[ei++].source; session.edit(src); }
      if (src.trim() !== '') {                    // an empty program puts the loop to sleep: no clear, no run
        session.opts.bpm = clockBpm;
        const r = session.frame(tf);
        queue = r ? r.world.plays.slice() : [];
        if (r && r.world.bpmCalls.length) clockBpm = clampBpm(r.world.bpmCalls.at(-1));
      }
      frame++;
    } else {                                      // quarter-beat tick: emit, test, clear
      const beat = beatCount + beatFraction;
      for (const p of queue) if (runPattern(p.pattern, beat)) { hits.push({ t: nextTick, beat, name: p.name }); if (!inBank(p.name)) unknown.add(p.name); }
      queue = [];
      ticks.push({ t: nextTick, beat, bpm: clockBpm });
      if (beatFraction >= 1) { beatFraction = 0; beatCount += 1; }
      beatFraction += 0.25;
      nextTick += 60 / clockBpm * 0.25;
    }
  }
  return { hits, ticks, unknown: [...unknown], errors: session.errors };
}

// ---------- our own drum voices ----------
function rng(seed) { let s = seed >>> 0; return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 2147483648 - 1; }; }
const env = (t, d) => Math.exp(-t / d);
function noiseVoice(dur, decay, hp, seed) {
  const n = Math.round(dur * SR), out = new Float32Array(n), r = rng(seed); let prev = 0, y = 0;
  for (let i = 0; i < n; i++) { const x = r(); y = hp * (y + x - prev); prev = x; out[i] = y * env(i / SR, decay); }
  return out;
}
function tone(dur, f0, f1, decay, shape = Math.sin) {
  const n = Math.round(dur * SR), out = new Float32Array(n); let ph = 0;
  for (let i = 0; i < n; i++) { const t = i / SR, f = f1 + (f0 - f1) * Math.exp(-t / 0.04); ph += 2 * Math.PI * f / SR; out[i] = shape(ph) * env(t, decay); }
  return out;
}
const mixInto = (a, b, g = 1) => { for (let i = 0; i < Math.min(a.length, b.length); i++) a[i] += g * b[i]; return a; };
const VOICES = {
  thump: (k) => tone(0.5, 150 + 20 * k, 45 + 5 * k, 0.16),
  tranceKick: (k) => mixInto(tone(0.45, 220 + 15 * k, 52, 0.12), noiseVoice(0.02, 0.004, 0.5, 9 + k), 0.6),
  snare: (k) => mixInto(noiseVoice(0.3, 0.07, 0.8, 3 + k), tone(0.3, 240, 185 + 10 * k, 0.05), 0.6),
  highHatClosed: () => noiseVoice(0.08, 0.012, 0.98, 5),
  highHatOpen: () => noiseVoice(0.5, 0.14, 0.98, 6),
  crash: (k) => noiseVoice(1.4, 0.45, 0.95, 7 + k),
  ride: () => mixInto(noiseVoice(0.8, 0.25, 0.97, 8), tone(0.8, 3200, 3200, 0.3), 0.2),
  tic: (k) => tone(0.05, 3000 + 300 * k, 3000 + 300 * k, 0.008),
  toc: (k) => tone(0.09, 1100 + 200 * k, 900 + 200 * k, 0.02),
  tap: (k) => tone(0.07, 2000 + 150 * k, 1800 + 150 * k, 0.012, (p) => (2 / Math.PI) * Math.asin(Math.sin(p))),
  snap: (k) => noiseVoice(0.08, 0.01, 0.9, 11 + k),
  beep: (k) => tone(0.15, 880 * 2 ** (k / 12), 880 * 2 ** (k / 12), 0.06, (p) => Math.sign(Math.sin(p)) * 0.5),
  bing: () => { const a = tone(1.2, 1320, 1320, 0.4); mixInto(a, tone(1.2, 1320 * 2.76, 1320 * 2.76, 0.2), 0.4); return mixInto(a, tone(1.2, 1320 * 5.4, 1320 * 5.4, 0.08), 0.25); },
};
export function voiceFor(name) {
  const m = /^(.*?)(\d*)$/.exec(name), fam = VOICES[name] ? name : m[1], k = m[2] === '' ? 0 : +m[2];
  return VOICES[fam] ? VOICES[fam](k) : null;
}
export function renderAudio(hits, seconds) {
  const out = new Float32Array(Math.ceil(seconds * SR)), cache = new Map(), silent = new Set();
  for (const h of hits) {
    if (!cache.has(h.name)) cache.set(h.name, voiceFor(h.name));
    const v = cache.get(h.name); if (!v) { silent.add(h.name); continue; }
    const s = Math.round(h.t * SR); for (let i = 0; i < v.length && s + i < out.length; i++) out[s + i] += 0.5 * v[i];
  }
  let peak = 0; for (const x of out) peak = Math.max(peak, Math.abs(x));
  if (peak > 0.95) for (let i = 0; i < out.length; i++) out[i] *= 0.95 / peak;
  return { audio: out, silent: [...silent] };
}
export function wav(samples) {
  const b = Buffer.alloc(44 + samples.length * 2);
  b.write('RIFF', 0); b.writeUInt32LE(36 + samples.length * 2, 4); b.write('WAVEfmt ', 8); b.writeUInt32LE(16, 16);
  b.writeUInt16LE(1, 20); b.writeUInt16LE(1, 22); b.writeUInt32LE(SR, 24); b.writeUInt32LE(SR * 2, 28); b.writeUInt16LE(2, 32);
  b.writeUInt16LE(16, 34); b.write('data', 36); b.writeUInt32LE(samples.length * 2, 40);
  samples.forEach((x, i) => b.writeInt16LE(Math.round(Math.max(-1, Math.min(1, x)) * 32767), 44 + i * 2));
  return b;
}
// energy-flux onset detector on 5 ms hops: an independent check that the audio holds the scheduled hits
export function onsets(audio, { hop = 220, ratio = 4, floor = 1e-4, gap = 0.08 } = {}) {
  const out = []; let prev = 0, last = -1;
  for (let i = 0; i + hop <= audio.length; i += hop) {
    let e = 0; for (let j = i; j < i + hop; j++) e += audio[j] * audio[j]; e /= hop;
    const t = i / SR;
    if (e > floor && e > ratio * prev && t - last > gap) { out.push(t); last = t; }   // a 6 dB jump in 5 ms
    prev = Math.max(e, prev * 0.7);
  }
  return out;
}

// ---------- picture: step grid per sample, waveform, spectrogram ----------
function fft(re, im) {
  const n = re.length;
  for (let i = 1, j = 0; i < n; i++) { let bit = n >> 1; for (; j & bit; bit >>= 1) j ^= bit; j ^= bit; if (i < j) { [re[i], re[j]] = [re[j], re[i]]; [im[i], im[j]] = [im[j], im[i]]; } }
  for (let len = 2; len <= n; len <<= 1) {
    const a = -2 * Math.PI / len;
    for (let i = 0; i < n; i += len) for (let k = 0; k < len / 2; k++) {
      const c = Math.cos(a * k), s = Math.sin(a * k), xr = re[i + k + len / 2], xi = im[i + k + len / 2];
      const tr = xr * c - xi * s, ti = xr * s + xi * c;
      re[i + k + len / 2] = re[i + k] - tr; im[i + k + len / 2] = im[i + k] - ti; re[i + k] += tr; im[i + k] += ti;
    }
  }
}
const PAL = [[255, 196, 60], [90, 200, 255], [255, 110, 150], [140, 255, 140], [200, 150, 255], [255, 255, 255], [255, 140, 70]];
export function picture(sim, audio, seconds, edits, W = 960) {
  const names = [...new Set(sim.hits.map(h => h.name))];
  const rowH = 18, gridH = names.length * rowH + 8, waveH = 90, specH = 160, H = gridH + waveH + specH + 16;
  const img = new Image(W, H, [14, 16, 24]), X = (t) => t / seconds * (W - 1);
  for (const tk of sim.ticks) { const x = Math.round(X(tk.t)); const strong = Number.isInteger(tk.beat); for (let y = 0; y < gridH; y++) img.blend(x, y, strong ? [70, 74, 92] : [34, 37, 50]); }
  names.forEach((n, r) => {
    const col = PAL[r % PAL.length], y0 = 4 + r * rowH;
    for (const h of sim.hits) if (h.name === n) { const x = Math.round(X(h.t)); img.polygon([[x, y0], [x + 6, y0], [x + 6, y0 + rowH - 4], [x, y0 + rowH - 4]], col); }
  });
  for (const e of edits.slice(1)) img.line(X(e.t), 0, X(e.t), H - 1, 2, [255, 60, 60]);
  const yw = gridH + 8, mid = yw + waveH / 2, per = Math.floor(audio.length / W);
  for (let x = 0; x < W; x++) {
    let lo = 0, hi = 0; for (let i = x * per; i < (x + 1) * per; i++) { lo = Math.min(lo, audio[i]); hi = Math.max(hi, audio[i]); }
    img.line(x, mid - hi * waveH / 2, x, mid - lo * waveH / 2 + 1, 1, [150, 200, 255]);
  }
  const N = 1024, ys = yw + waveH + 8, win = Float64Array.from({ length: N }, (_, i) => 0.5 - 0.5 * Math.cos(2 * Math.PI * i / N));
  for (let x = 0; x < W; x++) {
    const s = Math.min(audio.length - N, Math.round(x * (audio.length - N) / (W - 1)));
    const re = new Float64Array(N), im = new Float64Array(N);
    for (let i = 0; i < N; i++) re[i] = audio[s + i] * win[i];
    fft(re, im);
    for (let y = 0; y < specH; y++) {
      const bin = Math.max(1, Math.round(Math.exp(Math.log(N / 2 - 1) * (1 - y / specH)))),          // log-frequency axis
        db = 10 * Math.log10(re[bin] ** 2 + im[bin] ** 2 + 1e-12), v = Math.max(0, Math.min(1, (db + 40) / 70));
      img.blend(x, ys + y, [255 * Math.min(1, v * 1.6), 255 * Math.max(0, v * 1.6 - 0.6), 80 + 120 * v]);
    }
  }
  return img;
}

// ---------- self-test ----------
function selftest() {
  const res = [];
  const ok = (name, cond, info = '') => { res.push(cond); console.log(`${cond ? 'PASS' : 'FAIL'} ${name}${info ? ' ' + info : ''}`); };
  const near = (a, b, e = 1e-9) => Math.abs(a - b) < e;
  const times = (s, n) => s.hits.filter(h => !n || h.name === n).map(h => +h.t.toFixed(6));
  const seq = [1, 1.25, 1.5, 1.75, 2].map(b => runPattern('x---', b));
  ok("pattern 'x---': one character per 16th, hit on each whole beat", seq.join() === 'true,false,false,false,true');
  ok('whitespace is ignored', [1, 1.25, 1.5, 1.75].every(b => runPattern('x- -x', b) === runPattern('x--x', b)));
  ok("only lowercase x is a hit ('X' and '.' are rests)", runPattern('X', 1) === false && runPattern('.', 1) === false && runPattern('x', 1) === true);
  ok('pattern loops by its own length (3 steps against a 4-step beat)', runPattern('x--', 1.75) === true && runPattern('x--', 2) === false);
  ok('empty pattern returns undefined', runPattern('', 1) === undefined && runPattern('   ', 2) === undefined);
  ok('bpm clamps to 20..250, missing value means 100', clampBpm(300) === 250 && clampBpm(5) === 20 && clampBpm() === 100 && clampBpm(140) === 140);

  let s = simulate([{ t: 0, source: "play 'thump', 'x---'" }], 3.0);
  ok('default 100 bpm: ticks every 0.15 s, beats 1, 1.25, 1.5 ...', near(s.ticks[1].t, 0.15) && s.ticks.slice(0, 6).map(t => t.beat).join() === '1,1.25,1.5,1.75,2,2.25');
  ok("'x---' at 100 bpm hits every 0.6 s", times(s).join() === '0,0.6,1.2,1.8,2.4,3', times(s).join());
  s = simulate([{ t: 0, source: "play 'tic', 'xxxx'" }, { t: 0.5, source: "bpm 150\nplay 'tic', 'xxxx'" }], 1.0);
  const g = s.hits.map((h, i) => i ? +(h.t - s.hits[i - 1].t).toFixed(6) : 0).slice(1);
  ok('a bpm change at 0.5 s keeps the tick already set (0.45 -> 0.6), then 0.1 s steps', g.slice(0, 4).join() === '0.15,0.15,0.15,0.15' && g.slice(4).every(x => near(x, 0.1, 1e-9)), g.join());
  s = simulate([{ t: 0, source: "bpm 999\nplay 'tic', 'x'" }], 0.5);
  ok('bpm 999 plays at the 250 bpm limit (0.06 s steps)', near(s.hits[3].t - s.hits[2].t, 0.06, 1e-9));
  s = simulate([{ t: 0, source: "play 'snare', 'x-'\nplay 'snare', 'x-'" }], 0.3);
  ok('the same play line twice queues twice (no de-duplication)', s.hits.filter(h => h.t === 0).length === 2);
  s = simulate([{ t: 0, source: "play 'thump', 'x---'" }, { t: 1.0, source: "play 'thump', 'x-x-'" }], 2.0);
  const after = times(s).filter(t => t > 1.0);
  ok("live edit to 'x-x-' at 1.0 s takes over from the next tick (every 0.3 s)", after.join() === '1.2,1.5,1.8', after.join());
  s = simulate([{ t: 0, source: "play 'tic', 'xxxx'" }, { t: 0.5, source: 'box' }], 1.2);
  ok('removing the play line silences it after the next tick', times(s).every(t => t <= 0.6) && times(s).length === 4, times(s).join());
  s = simulate([{ t: 0, source: "play 'tic', 'xxxx'" }, { t: 0.5, source: '' }], 1.2);
  ok('an empty program (loop asleep) still plays the last queue once, then stops', times(s).join() === '0,0.15,0.3,0.45,0.6', times(s).join());
  s = simulate([{ t: 0, source: "play 'tic', 'xxxx'" }, { t: 0.5, source: "play 'tic' 'xx" }], 1.0);
  ok('a broken edit keeps the last good program sounding', s.errors > 0 && times(s).length === 7);
  const f60 = simulate([{ t: 0, source: "play 'tic', 'xxxx'" }], 4.0, { fps: 60 }).hits.length;
  const f4 = simulate([{ t: 0, source: "play 'tic', 'xxxx'" }], 4.0, { fps: 4 }).hits.length;
  ok('below the tick rate (4 fps vs 6.7 ticks/s) steps are missed: the queue is cleared every tick', f60 === 27 && f4 < f60, `${f60} hits at 60 fps, ${f4} at 4 fps`);
  s = simulate([{ t: 0, source: "play 'thumpp', 'x'\nplay 'growl2', 'x'\nplay 'thump2', 'x'" }], 0.1);
  ok('names checked against the sample bank list (typo flagged, real variants accepted)', s.unknown.join() === 'thumpp');
  const { silent } = renderAudio(s.hits, 0.2);
  ok("bank names without a voice here are reported, not faked ('growl2')", silent.includes('growl2') && voiceFor('thump2') !== null);

  // audio: onsets of a rendered groove land on the scheduled hits; a one-character-per-beat reading does not
  const groove = "play 'thump', 'x--- x--- x--- x-x-'\nplay 'snare', '---- x--- ---- x---'";
  s = simulate([{ t: 0, source: groove }], 4.8);
  const { audio } = renderAudio(s.hits, 4.8), on = onsets(audio), sched = [...new Set(times(s))];
  const matched = sched.filter(t => on.some(o => Math.abs(o - t) <= 0.006)).length;
  ok('every scheduled hit is found in the rendered audio within 6 ms', matched === sched.length && on.length === sched.length, `${matched}/${sched.length} matched, ${on.length} onsets`);
  const naive = [];                                             // wrong reading: one character per whole beat
  for (let b = 1; (b - 1) * 0.6 <= 4.8; b++) for (const [n, p] of [['thump', 'x---x---x---x-x-'], ['snare', '----x-------x---']]) if (p[(b - 1) % p.length] === 'x') naive.push(+((b - 1) * 0.6).toFixed(6));
  const naiveMatch = [...new Set(naive)].filter(t => on.some(o => Math.abs(o - t) <= 0.006)).length;
  ok('negative control: one character per beat explains few onsets', naiveMatch < on.length / 2, `${naiveMatch}/${on.length}`);
  const bad = res.filter(x => !x).length;
  console.log(bad ? `LiveCodeLab sound self-test: ${bad} FAILED` : `LiveCodeLab sound self-test: ${res.length} checks passed`);
  process.exit(bad ? 1 : 0);
}

const args = process.argv.slice(2);
if (args[0] === '--selftest') selftest();
else if (args.length >= 3) {
  const [prog, wavOut, pngOut] = args, opt = (k, d) => { const i = args.indexOf(k); return i < 0 ? d : args[i + 1]; };
  const seconds = +opt('--seconds', 8), edits = [{ t: 0, source: readFileSync(prog, 'utf8') }];
  for (let i = 0; i < args.length; i++) if (args[i] === '--edit') { const [t, f] = args[i + 1].split(':'); edits.push({ t: +t, source: readFileSync(f, 'utf8') }); }
  const sim = simulate(edits, seconds), { audio, silent } = renderAudio(sim.hits, seconds);
  writeFileSync(wavOut, wav(audio));
  const img = picture(sim, audio, seconds, edits); img.save(pngOut);
  const per = {}; for (const h of sim.hits) per[h.name] = (per[h.name] || 0) + 1;
  console.log(`${sim.ticks.length} ticks, ${sim.hits.length} hits ${JSON.stringify(per)}, bpm ${[...new Set(sim.ticks.map(t => t.bpm))].join(' -> ')}`);
  if (sim.unknown.length) console.log(`not in LiveCodeLab's sample bank: ${sim.unknown.join(', ')}`);
  if (silent.length) console.log(`in the bank but no voice here (silent): ${silent.join(', ')}`);
  const st = img.stats(); console.log(`wrote ${wavOut} and ${pngOut} (${JSON.stringify(st)})`);
} else { console.log('usage: node lcl-sound.mjs --selftest | program.lcl out.wav out.png [--seconds 8] [--edit T:file.lcl]'); process.exit(2); }
