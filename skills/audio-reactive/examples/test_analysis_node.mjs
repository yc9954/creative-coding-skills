// Node test for analysis.js: runs the browser feature logic on a WAV and scores it.
// Usage: node test_analysis_node.mjs in.wav truth.json [python_features.csv]
// Checks (exit 1 on failure):
//  1. Hann/'sine' path (same framing as features.py): onset F1 >= 0.9 vs truth, BPM within 2%.
//  2. Parity with features.py CSV: identical onset frames, |flux_n|,|bass_n| diffs small.
//  3. Simulated browser path: Blackman window, 1/N scaling, dB -> Uint8 quantisation
//     (minDecibels -100, maxDecibels -30, smoothingTimeConstant 0) -> byteToMag: F1 >= 0.9.
import { readFileSync } from 'node:fs';
import { AudioFeatures, fftMag, windowFn, byteToMag, estimateBpm } from './analysis.js';

function readWav(path) { // minimal RIFF/WAVE parser: PCM16 or float32, any channel count
  const b = readFileSync(path); let p = 12; let fmt; let data;
  while (p < b.length) {
    const id = b.toString('ascii', p, p + 4); const size = b.readUInt32LE(p + 4);
    if (id === 'fmt ') fmt = { format: b.readUInt16LE(p + 8), ch: b.readUInt16LE(p + 10), sr: b.readUInt32LE(p + 12), bits: b.readUInt16LE(p + 22) };
    if (id === 'data') data = b.subarray(p + 8, p + 8 + size);
    p += 8 + size + (size & 1);
  }
  const bps = fmt.bits / 8; const n = data.length / bps / fmt.ch; const x = new Float64Array(n);
  for (let i = 0; i < n; i++) {
    let s = 0;
    for (let c = 0; c < fmt.ch; c++) {
      const o = (i * fmt.ch + c) * bps;
      s += fmt.format === 3 ? data.readFloatLE(o) : data.readInt16LE(o) / 32768;
    }
    x[i] = s / fmt.ch;
  }
  return { x, sr: fmt.sr };
}

function evaluate(times, truth, tol = 0.05) {
  const used = new Set(); let hits = 0;
  for (const t of times) {
    let best = -1; let bd = Infinity;
    truth.forEach((k, j) => { if (!used.has(j) && Math.abs(k - t) < bd) { bd = Math.abs(k - t); best = j; } });
    if (best >= 0 && bd <= tol) { used.add(best); hits++; }
  }
  const p = hits / Math.max(1, times.length); const r = hits / Math.max(1, truth.length);
  return { precision: +p.toFixed(4), recall: +r.toFixed(4), f1: +(2 * p * r / Math.max(1e-9, p + r)).toFixed(4), detected: times.length, truth: truth.length };
}

function run(x, sr, fps, N, specFn) {
  const fx = new AudioFeatures({ sampleRate: sr, fftSize: N, fps });
  const nFrames = Math.floor((x.length / sr) * fps); const rows = [];
  const pad = new Float64Array(N / 2 + x.length + N); pad.set(x, N / 2);
  for (let i = 0; i < nFrames; i++) {
    const c = Math.round((i * sr) / fps); const seg = pad.subarray(c, c + N); // centred like features.py
    rows.push(fx.update(specFn(seg), seg));
  }
  return rows;
}

const [wavPath, truthPath, csvPath] = process.argv.slice(2);
const { x, sr } = readWav(wavPath); const truth = JSON.parse(readFileSync(truthPath, 'utf8'));
const fps = 30; const N = 2048; let ok = true;
const hann = windowFn(N, 'hann'); const black = windowFn(N, 'blackman');

const A = run(x, sr, fps, N, (seg) => fftMag(seg, hann, 'sine'));
const onA = A.flatMap((r, i) => (r.onset ? [i / fps] : []));
const evA = evaluate(onA, truth.kicks); const bpm = estimateBpm(A.map((r) => r.flux), fps);
console.log('js  hann  :', JSON.stringify(evA), 'bpm', bpm.toFixed(2), 'truth', truth.bpm);
if (evA.f1 < 0.9 || Math.abs(bpm - truth.bpm) / truth.bpm > 0.02) ok = false;

if (csvPath) {
  const lines = readFileSync(csvPath, 'utf8').trim().split('\n'); const hdr = lines[0].split(',');
  const col = (name) => lines.slice(1).map((l) => +l.split(',')[hdr.indexOf(name)]);
  const pyOn = col('onset'); const pyFlux = col('flux'); const pyBass = col('bass_n');
  let onDiff = 0; let fluxD = 0; let bassD = 0;
  A.forEach((r, i) => { onDiff += r.onset !== pyOn[i]; fluxD = Math.max(fluxD, Math.abs(r.flux - pyFlux[i])); bassD = Math.max(bassD, Math.abs(r.bass_n - pyBass[i])); });
  console.log(`parity vs features.py: onset mismatches=${onDiff}/${A.length} max|dflux_n|=${fluxD.toExponential(2)} max|dbass_n|=${bassD.toExponential(2)}`);
  if (onDiff > 0 || fluxD > 1e-3 || bassD > 1e-3) ok = false;
}

const B = run(x, sr, fps, N, (seg) => {
  const m = fftMag(seg, black, 'analyser'); const bytes = new Uint8Array(m.length);
  for (let k = 0; k < m.length; k++) { // dB -> byte, clipped, as getByteFrequencyData documents
    const db = 20 * Math.log10(m[k] + 1e-12); bytes[k] = Math.max(0, Math.min(255, Math.floor((255 / 70) * (db + 100))));
  }
  return byteToMag(bytes);
});
const evB = evaluate(B.flatMap((r, i) => (r.onset ? [i / fps] : [])), truth.kicks);
console.log('js  bytes :', JSON.stringify(evB), '(Blackman, 1/N, Uint8 dB quantised)');
if (evB.f1 < 0.9) ok = false;
console.log(ok ? 'PASS analysis.js' : 'FAIL analysis.js'); process.exit(ok ? 0 : 1);
