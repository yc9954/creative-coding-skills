// p5.js 2.x + p5.sound.js 0.4.x audio-reactive sketch (mic).  UNTESTED IN A BROWSER.
// index.html:
//   <script src="https://cdn.jsdelivr.net/npm/p5@2/lib/p5.min.js"></script>
//   <script src="https://cdn.jsdelivr.net/npm/p5.sound@0.4.2/dist/p5.sound.min.js"></script>
//   <script src="p5sound-sketch.js"></script>
// API notes (read from p5.sound.js 0.4.2 source, see references/web-audio-and-p5sound.md):
//  - new p5.FFT(size): size 16..1024 (default 32). analyze() -> Float32Array(size) of LINEAR 0..1
//    magnitudes (normalRange), NOT 0..255 like p5.sound 1.x. There is no getEnergy() in 0.4.x.
//  - p5.Amplitude(smoothing).getLevel() -> 0..1. Connect sources explicitly: src.connect(amp).
//  - Every p5.sound node's output is wired to the speakers on creation -> mic.disconnect() first
//    or the mic plays through the speakers (feedback).
let mic, fft, amp, started = false;
const SIZE = 1024; // bins; equivalent AnalyserNode fftSize = 2 * SIZE
let peak = { bass: 1e-4, mid: 1e-4, treble: 1e-4 }, env = 0, prevBass = 0;

function setup() {
  createCanvas(windowWidth, windowHeight);
  fft = new p5.FFT(SIZE);
  amp = new p5.Amplitude(0.8);
  textAlign(CENTER, CENTER);
}

function mousePressed() { // user gesture -> allowed to start audio
  if (started) return;
  userStartAudio();
  mic = new p5.AudioIn();
  mic.start();
  mic.disconnect();      // no monitoring through speakers
  mic.connect(fft);
  mic.connect(amp);
  started = true;
}

// mean energy between two frequencies, using the bin spacing sampleRate / (2 * SIZE)
function bandEnergy(spec, lo, hi) {
  const hz = getAudioContext().sampleRate / (2 * SIZE);
  const a = Math.ceil(lo / hz), b = Math.max(a + 1, Math.ceil(hi / hz));
  let s = 0; for (let k = a; k < b; k++) s += spec[k] * spec[k];
  return Math.sqrt(s / (b - a));
}

function norm(name, v) { // auto-gain: divide by a decaying running peak (~5 s at 60 fps)
  peak[name] = Math.max(v, peak[name] * 0.9967, 1e-4);
  return v / peak[name];
}

function draw() {
  background(12, 12, 20);
  if (!started) { fill(220); text('click to start the microphone', width / 2, height / 2); return; }
  const spec = fft.analyze();
  const bass = norm('bass', bandEnergy(spec, 20, 150));
  const mid = norm('mid', bandEnergy(spec, 150, 2000));
  const treble = norm('treble', bandEnergy(spec, 2000, 16000));
  // crude kick trigger: rising bass (use analysis.js OnsetPicker for the robust version)
  const kick = bass - prevBass > 0.25; prevBass = bass;
  env = kick ? 1 : env * 0.9;            // instant attack, ~250 ms release at 60 fps
  noStroke();
  fill(255, 60, 160); circle(width / 2, height / 2, min(width, height) * (0.15 + 0.25 * env));
  stroke(120, 220, 255); strokeWeight(1 + 6 * mid); noFill();
  circle(width / 2, height / 2, min(width, height) * (0.5 + 0.3 * treble));
  noStroke(); fill(255); text(`level ${amp.getLevel().toFixed(3)}`, width / 2, height - 30);
}

function windowResized() { resizeCanvas(windowWidth, windowHeight); }
