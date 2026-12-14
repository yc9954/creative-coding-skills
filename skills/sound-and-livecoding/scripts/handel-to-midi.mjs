#!/usr/bin/env node
// handel-to-midi.mjs: run a Handel program (npm handel-pl) in Node through its
// own { outputMidi: true } path and save the .mid it builds. No browser, and
// nothing is played: with outputMidi Handel writes notes into a @tonejs/midi
// object instead of scheduling them.
//
//   node handel-to-midi.mjs <depsDir> song.handel out.mid
//
// <depsDir> holds node_modules with handel-pl and node-web-audio-api (install
// scripts/package.json there). handel-pl is a browser bundle with Tone.js 14
// inside, so we give it a Web Audio context from node-web-audio-api and stand
// in for the download link its exportMidi() clicks. A shim, not an official CLI.
// Exit 0 ok, 1 error, 3 = node-web-audio-api could not load.
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';

const [, , DEPS, inFile, outFile = 'out.mid'] = process.argv;
if (!DEPS || !inFile) {
  console.error('usage: handel-to-midi.mjs <depsDir> program.handel [out.mid]');
  process.exit(2);
}
function fail(what, e) {
  // the bundle is minified onto one line, so print the message, not the source line
  console.error(`handel-to-midi: error while ${what}: ${e && e.message ? e.message : e}`);
  process.exit(1);
}
const req = createRequire(path.resolve(DEPS, 'package.json'));

let wa;
try { wa = await import(pathToFileURL(req.resolve('node-web-audio-api')).href); }
catch (e) { console.error('node-web-audio-api unavailable:', e.message); process.exit(3); }

let captured = null;
globalThis.self = globalThis;
globalThis.window = globalThis;
// Handel's chunk code reads a bare `length`, which in a browser is window.length
// (the number of frames, 0). Node has no such global, so give it the browser value.
if (!('length' in globalThis)) globalThis.length = 0;
// Tone looks the Web Audio classes up on window (AudioBuffer, GainNode, ...)
for (const [k, v] of Object.entries(wa)) if (typeof v === 'function' && !(k in globalThis)) globalThis[k] = v;
// A context with no output device (sinkId type 'none'), so no sound card is
// needed. It starts 'running', but standardized-audio-context (inside Tone)
// then waits for a 'statechange' that never comes and Tone.start() hangs, so
// we suspend it once and let Handel resume it.
globalThis.AudioContext = class extends wa.AudioContext {
  constructor(opts = {}) {
    super({ ...opts, sinkId: { type: 'none' } });
    queueMicrotask(() => this.suspend());
  }
};
// Handel only needs the network for instrument samples while playing; with
// outputMidi nothing should be fetched, and we make sure of it.
globalThis.fetch = async (url) => { throw new Error(`handel-to-midi: blocked fetch of ${url}`); };
globalThis.document = { createElement: () => ({ click() {}, href: '', download: '' }) };
URL.createObjectURL = (blob) => { captured = blob; return 'blob:handel'; };
URL.revokeObjectURL = () => {};

let Handel;
try { Handel = req('handel-pl'); } catch (e) { fail('loading handel-pl', e); }
await new Promise((r) => setTimeout(r, 100)); // let the suspend above settle
const code = fs.readFileSync(inFile, 'utf8');
try { await Handel.RunHandel(code, { outputMidi: true }); } catch (e) { fail('running the program', e); }
if (!captured) fail('exporting', 'Handel produced no MIDI');
const bytes = Buffer.from(await captured.arrayBuffer());
fs.writeFileSync(outFile, bytes);
console.log(`wrote ${outFile} (${bytes.length} bytes)`);
process.exit(0); // the audio context keeps the event loop alive
