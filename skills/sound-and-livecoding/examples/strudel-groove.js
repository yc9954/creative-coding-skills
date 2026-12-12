// A Strudel groove written as a function of the Strudel namespace, so the SAME code runs
// in the browser (@strudel/web globals after initStrudel()) and in Node (@strudel/core + @strudel/mini).
//   import { groove, voiceFor } from './strudel-groove.js';
//   const pat = groove(globalThis);                 // browser, after initStrudel()
//   pat.play();                                     // Strudel's own audio engine (superdough), or:
//   new PatternScheduler(ctx, pat, { cps: 0.5, play: voiceFor(ctx, out) })   // your own voices
import { kick, hat, pluck, fmBell, midiToFreq, noteToMidi } from './webaudio-voices.js';

export function groove({ s, note, stack }) {
  return stack(
    s('bd*4'),                                    // four on the floor
    s('~ sd ~ sd'),                               // backbeat
    s('[~ hh]*4'),                                // off-beat hats
    note('<c2 c2 eb2 g1>*8').s('pluck'),          // 8ths stepping through c2 c2 eb2 g1
    note('<[g4 bb4 c5] ~ [eb5 d5] ~>(3,8)').s('bell'),  // 3-in-8 Euclid; a new phrase every 2nd cycle
  );
}

// Map a hap value to a Web Audio voice. Unknown sounds are ignored (Strudel names them freely).
export function voiceFor(ctx, dest) {
  return (v, t, dur) => {
    const freq = v.note !== undefined ? midiToFreq(noteToMidi(v.note)) : 0;
    switch (v.s) {
      case 'bd': return kick(ctx, dest, t);
      case 'sd': return hat(ctx, dest, t, { decay: 0.18, cutoff: 1500, gain: 0.35 });
      case 'hh': return hat(ctx, dest, t);
      case 'pluck': return pluck(ctx, dest, t, freq, dur * 0.8);
      case 'bell': return fmBell(ctx, dest, t, freq, { decay: 0.9, gain: 0.15 });
      default: return undefined;
    }
  };
}
