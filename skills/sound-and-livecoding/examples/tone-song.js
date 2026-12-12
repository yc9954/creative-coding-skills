// A small Tone.js 15 arrangement that takes the Tone namespace as an argument, so the same file runs in a
// browser (UMD global `Tone`) and offline in Node (tests). Visual hooks go through Tone.getDraw().
//   import { buildSong } from './tone-song.js';
//   const song = buildSong(Tone, { bpm: 120, onStep: (name, value, step) => flash(name) });
//   await Tone.start(); Tone.getTransport().start();          // in a click handler
export function buildSong(Tone, { bpm = 120, onStep = () => {}, out } = {}) {
  const transport = Tone.getTransport();
  transport.bpm.value = bpm;
  const dest = out ?? Tone.getDestination();   // levels below leave headroom; a Limiter would add latency
  const draw = Tone.getDraw();
  const visual = (time, name, value, step) => draw.schedule(() => onStep(name, value, step), time);

  const kick = new Tone.MembraneSynth({ pitchDecay: 0.05, octaves: 4,
    envelope: { attack: 0.001, decay: 0.3, sustain: 0, release: 0.1 }, volume: -6 }).connect(dest);
  const hat = new Tone.NoiseSynth({ noise: { type: 'white' },
    envelope: { attack: 0.001, decay: 0.05, sustain: 0 }, volume: -18 }).connect(dest);
  const delay = new Tone.FeedbackDelay('8n.', 0.3).connect(dest);
  delay.wet.value = 0.25;
  const bass = new Tone.MonoSynth({ oscillator: { type: 'sawtooth' }, filter: { Q: 3 },
    filterEnvelope: { attack: 0.001, decay: 0.15, sustain: 0.2, baseFrequency: 120, octaves: 3 },
    envelope: { attack: 0.005, decay: 0.2, sustain: 0.4, release: 0.1 }, volume: -10 }).connect(dest);
  const lead = new Tone.PolySynth(Tone.FMSynth, { harmonicity: 3, modulationIndex: 8, volume: -16 }).connect(delay);

  // Sequence: one value per subdivision; null = rest. Callback gets the exact audio time.
  const kicks = new Tone.Sequence((time, v) => {
    kick.triggerAttackRelease('C1', '8n', time); visual(time, 'kick', v);
  }, [1, 1, 1, 1], '4n');
  const hats = new Tone.Sequence((time, v) => {
    if (v) { hat.triggerAttackRelease('16n', time); visual(time, 'hat', v); }
  }, [null, 1, null, 1, null, 1, null, 1], '8n');
  const bassline = new Tone.Sequence((time, note) => {
    bass.triggerAttackRelease(note, '16n', time); visual(time, 'bass', note);
  }, ['C2', 'C2', 'C3', 'C2', 'Eb2', 'C2', 'G1', 'Bb1'], '8n');
  // Part: explicit [time, value] pairs in bars:beats:sixteenths; loops every 2 bars.
  const melody = new Tone.Part((time, ev) => {
    lead.triggerAttackRelease(ev.notes, ev.dur, time); visual(time, 'lead', ev.notes);
  }, [
    ['0:0:0', { notes: ['G4', 'C5'], dur: '8n' }],
    ['0:2:2', { notes: ['Eb5'], dur: '8n' }],
    ['1:0:0', { notes: ['D5', 'Bb4'], dur: '4n' }],
    ['1:3:0', { notes: ['C5'], dur: '8n' }],
  ]);
  melody.loop = true; melody.loopEnd = '2m';
  for (const p of [kicks, hats, bassline, melody]) p.start(0);

  return { transport, parts: { kicks, hats, bassline, melody },
    dispose() { for (const n of [kick, hat, delay, bass, lead, kicks, hats, bassline, melody]) n.dispose(); } };
}
