// analysis.js - audio-reactive feature extraction, same maths as features.py.
// Works in the browser (feed AnalyserNode data) and in Node (feed your own FFT via fftMag).
// ES module, no dependencies.  Verified in Node by test_analysis_node.mjs.
//
//   const fx = new AudioFeatures({ sampleRate: ctx.sampleRate, fftSize: analyser.fftSize, fps: 60 });
//   analyser.getByteFrequencyData(bytes);  analyser.getFloatTimeDomainData(wave);
//   const f = fx.update(byteToMag(bytes), wave);   // {rms, bass, mid, treble, flux, onset, env, bass_n, ...}

export const BANDS = { bass: [20, 150], mid: [150, 2000], treble: [2000, 16000] };
export const FLUX_BAND = [70, 160]; // kick ATTACK region (above sub-bass drones and kick tails)
export const DEFAULTS = { logC: 10, winS: 1.0, k: 1.5, delta: 0.1, refractoryS: 0.1, peakS: 4.0,
  attackS: 0.01, releaseS: 0.25, agcS: 5.0 };

/** AnalyserNode byte data (dB mapped minDb..maxDb -> 0..255) back to linear magnitude. */
export function byteToMag(bytes, minDb = -100, maxDb = -30, out = new Float32Array(bytes.length)) {
  for (let i = 0; i < bytes.length; i++) {
    out[i] = bytes[i] === 0 ? 0 : 10 ** ((minDb + (bytes[i] / 255) * (maxDb - minDb)) / 20);
  }
  return out;
}

/** dB (getFloatFrequencyData) to linear magnitude. */
export const dbToMag = (db, out = new Float32Array(db.length)) => { for (let i = 0; i < db.length; i++) out[i] = 10 ** (db[i] / 20); return out; };

export function windowFn(n, type = 'hann') {
  const w = new Float64Array(n);
  for (let i = 0; i < n; i++) {
    const p = (2 * Math.PI * i) / (n - 1);
    w[i] = type === 'blackman' ? 0.42 - 0.5 * Math.cos(p) + 0.08 * Math.cos(2 * p) : 0.5 - 0.5 * Math.cos(p);
  }
  return w;
}

/** Windowed magnitude spectrum, N/2 bins. scale 'sine' => full-scale sine ~ 1.0 (like features.py). */
export function fftMag(samples, win = windowFn(samples.length), scale = 'sine') {
  const n = samples.length; const re = new Float64Array(n); const im = new Float64Array(n);
  let wsum = 0;
  for (let i = 0; i < n; i++) { re[i] = samples[i] * win[i]; wsum += win[i]; }
  for (let i = 1, j = 0; i < n; i++) { // bit reversal
    let bit = n >> 1; for (; j & bit; bit >>= 1) j ^= bit; j ^= bit;
    if (i < j) { [re[i], re[j]] = [re[j], re[i]]; [im[i], im[j]] = [im[j], im[i]]; }
  }
  for (let len = 2; len <= n; len <<= 1) { // iterative radix-2 Cooley-Tukey
    const ang = (-2 * Math.PI) / len; const wr = Math.cos(ang); const wi = Math.sin(ang);
    for (let i = 0; i < n; i += len) {
      let cr = 1; let ci = 0;
      for (let k = 0; k < len / 2; k++) {
        const a = i + k; const b = a + len / 2;
        const tr = re[b] * cr - im[b] * ci; const ti = re[b] * ci + im[b] * cr;
        re[b] = re[a] - tr; im[b] = im[a] - ti; re[a] += tr; im[a] += ti;
        const t = cr * wr - ci * wi; ci = cr * wi + ci * wr; cr = t;
      }
    }
  }
  const norm = scale === 'sine' ? 2 / wsum : 1 / n; // 1/n ~ AnalyserNode-style scaling
  const out = new Float32Array(n / 2);
  for (let k = 0; k < n / 2; k++) out[k] = Math.hypot(re[k], im[k]) * norm;
  return out;
}

export const binRange = (sr, fftSize, lo, hi) => [Math.ceil((lo * fftSize) / sr), Math.ceil((hi * fftSize) / sr)];

export function bandRms(mag, sr, fftSize, lo, hi) {
  const [a, b] = binRange(sr, fftSize, lo, hi); let s = 0;
  for (let k = a; k < b; k++) s += mag[k] * mag[k];
  return Math.sqrt(s / Math.max(1, b - a));
}

/** n log-spaced band edges in Hz, for spectrum bars that look musical. */
export function logBandEdges(n, fmin = 30, fmax = 16000) {
  return Array.from({ length: n + 1 }, (_, i) => fmin * (fmax / fmin) ** (i / n));
}

export const coef = (tauS, fps) => 1 - Math.exp(-1 / (tauS * fps));

export class Envelope { // attack/release follower
  constructor(attackS, releaseS, fps) { this.a = coef(attackS, fps); this.r = coef(releaseS, fps); this.v = 0; }
  update(x) { this.v += (x - this.v) * (x > this.v ? this.a : this.r); return this.v; }
}

export class AutoGain { // divide by a slowly decaying running peak -> 0..1
  constructor(holdS, fps, floor = 1e-4) { this.d = Math.exp(-1 / (holdS * fps)); this.p = floor; this.floor = floor; }
  update(x) { this.p = Math.max(x, this.p * this.d, this.floor); return x / this.p; }
}

export class OnsetPicker { // causal adaptive threshold on peak-normalised flux
  constructor(o, fps) {
    Object.assign(this, { k: o.k, delta: o.delta, W: Math.max(2, Math.floor(o.winS * fps)),
      R: Math.max(1, Math.round(o.refractoryS * fps)), d: Math.exp(-1 / (o.peakS * fps)) });
    this.peak = 1e-9; this.hist = []; this.n = 0; this.last = -1e9;
  }
  update(flux) {
    this.peak = Math.max(flux, this.peak * this.d); const f = flux / this.peak;
    let onset = 0; const h = this.hist;
    if (h.length >= 2) {
      const s = [...h].sort((x, y) => x - y); const m = s.length;
      const med = m % 2 ? s[(m - 1) / 2] : 0.5 * (s[m / 2 - 1] + s[m / 2]);
      let mad = 0; for (const v of h) mad += Math.abs(v - med); mad /= m;
      if (f > med + this.k * mad + this.delta && f >= h[m - 1] && this.n - this.last >= this.R) { onset = 1; this.last = this.n; }
    }
    h.push(f); if (h.length > this.W) h.shift(); this.n++;
    return { onset, fluxN: f };
  }
}

export class AudioFeatures {
  constructor({ sampleRate, fftSize = 2048, fps = 60, ...opts }) {
    const o = { ...DEFAULTS, ...opts }; Object.assign(this, { sr: sampleRate, fftSize, fps, o });
    this.fluxBins = binRange(sampleRate, fftSize, ...FLUX_BAND); this.prevLog = null;
    this.picker = new OnsetPicker(o, fps); this.env = new Envelope(o.attackS, o.releaseS, fps);
    this.bandEnv = {}; this.agc = {};
    for (const b in BANDS) { this.bandEnv[b] = new Envelope(o.attackS, o.releaseS, fps); this.agc[b] = new AutoGain(o.agcS, fps); }
  }
  /** mag: linear magnitudes (fftSize/2). wave: optional time-domain Float32Array for RMS. */
  update(mag, wave) {
    const out = {};
    if (wave) { let s = 0; for (let i = 0; i < wave.length; i++) s += wave[i] * wave[i]; out.rms = Math.sqrt(s / wave.length); }
    for (const b in BANDS) {
      out[b] = bandRms(mag, this.sr, this.fftSize, ...BANDS[b]);
      out[b + '_n'] = this.agc[b].update(this.bandEnv[b].update(out[b]));
    }
    const [a, z] = this.fluxBins; const L = new Float64Array(z - a); let flux = 0;
    for (let k = a; k < z; k++) L[k - a] = Math.log1p(this.o.logC * mag[k]);
    if (this.prevLog) for (let i = 0; i < L.length; i++) flux += Math.max(0, L[i] - this.prevLog[i]);
    this.prevLog = L;
    const { onset, fluxN } = this.picker.update(flux);
    out.flux = fluxN; out.onset = onset; out.env = this.env.update(onset);
    return out;
  }
}

/** Tempo from a flux history by autocorrelation, searched in one octave (80-160 BPM). */
export function estimateBpm(flux, fps, lo = 80, hi = 160) {
  const n = flux.length; const mean = flux.reduce((s, v) => s + v, 0) / n; const f = flux.map((v) => v - mean);
  const ac = (L) => { let s = 0; for (let i = L; i < n; i++) s += f[i] * f[i - L]; return s; };
  const l0 = Math.floor((fps * 60) / hi); const l1 = Math.floor((fps * 60) / lo);
  let best = l0; let bv = -Infinity;
  for (let L = l0; L <= l1; L++) { const v = ac(L); if (v > bv) { bv = v; best = L; } }
  const y0 = ac(best - 1); const y2 = ac(best + 1); const den = y0 - 2 * bv + y2;
  return (60 * fps) / (best + (den ? (0.5 * (y0 - y2)) / den : 0));
}
