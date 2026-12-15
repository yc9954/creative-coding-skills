// SuperCollider: a Pbind rendered to a WAV file in non-realtime (NRT) mode, with no audio device.
// sclang turns the pattern into a Score (timed OSC bundles) and runs `scsynth -N` on it, so the file comes
// out as fast as the CPU allows and is the same on every run.
//
//   sclang nrt_pbind.scd out.wav 7          piece with seed 7
//   sclang nrt_pbind.scd out.wav 7 tone     one 440 Hz note, amplitude 0.25, held 1 s (test signal)
//   sclang nrt_pbind.scd out.wav 7 block    the piece with Out.ar instead of OffsetOut.ar (comparison)
//
// Every note is printed as: NOTE <start s> <freq Hz> <sustain s>. check_supercollider.py compares these
// with the audio. Written for this repo; runs with SuperCollider 3.13.
(
var args = thisProcess.argv;
var out = args[0] ? "nrt_pbind.wav";
var seed = (args[1] ? "7").asInteger;
var mode = args[2] ? "piece";
var server = Server(\nrt, options: ServerOptions.new.numOutputBusChannels_(1).numInputBusChannels_(0));
var def, blockDef, pattern, score, len;

// gated envelope: the note sounds until the event sends gate 0 (after \sustain), then fades in 50 ms.
// OffsetOut starts the sound on the exact sample of the bundle's time; with plain Out.ar the synth
// starts with the 64-sample control block that holds that time, up to 1.45 ms early (mode "block").
def = SynthDef(\pluck, { |out = 0, freq = 440, amp = 0.2, harm = 0.3, gate = 1|
    var env = EnvGen.ar(Env.asr(0.005, 1, 0.05), gate, doneAction: Done.freeSelf);
    var sig = SinOsc.ar(freq) + (SinOsc.ar(freq * 2) * harm);   // fundamental + some 2nd harmonic
    OffsetOut.ar(out, sig * env * amp);
});
blockDef = SynthDef(\pluckBlock, { |out = 0, freq = 440, amp = 0.2, harm = 0.3, gate = 1|
    var env = EnvGen.ar(Env.asr(0.005, 1, 0.05), gate, doneAction: Done.freeSelf);
    Out.ar(out, (SinOsc.ar(freq) + (SinOsc.ar(freq * 2) * harm)) * env * amp);
});
// .add puts the SynthDesc in the library, so the event knows the `harm` control and sends it;
// without it asScore only sends the default instrument's controls (out, freq, amp, pan)
def.add; blockDef.add;

pattern = if(mode == "tone") {
    Pbind(\instrument, \pluck, \freq, Pseq([440], 1), \amp, 0.25, \harm, 0, \dur, 1.5, \legato, 1 / 1.5)
} {
    // Pseed makes the random choices repeat for the same seed
    Pseed(Pn(seed, 1), Pbind(
        \instrument, if(mode == "block") { \pluckBlock } { \pluck },
        \scale, Scale.minorPentatonic,
        \root, 0,                                    // C
        \octave, 5,
        \degree, Pwhite(0, 9, 16),                   // two octaves of the scale, 16 notes
        \dur, Pseq([0.25, 0.25, 0.5], inf),          // a 3-note cell: short short long
        \legato, Pseq([0.5, 0.5, 0.8], inf),         // sustain = dur * legato
        \amp, 0.2
    ))
};

len = if(mode == "tone") { 2 } { 7 };
score = pattern.asScore(len, timeOffset: 0.001, server: server);
score.add([0.0, ['/d_recv', def.asBytes]]);
score.add([0.0, ['/d_recv', blockDef.asBytes]]);
score.sort;

// print the notes from the score itself. asScore writes command numbers, not names: 9 is /s_new and
// 15 is /n_set (the default event releases a note with [15, nodeID, 'gate', 0] after \sustain).
score.score.do { |bundle|
    var t = bundle[0], msg = bundle[1];
    if(msg.isArray and: { msg[0] == 9 }) {
        var id = msg[2], freq = msg[msg.indexOf(\freq) + 1];
        var off = score.score.detect { |b| b[1].isArray and: { b[1][0] == 15 } and: { b[1][1] == id } };
        "NOTE % % %".format(t.round(1e-6), freq.round(1e-6), (off[0] - t).round(1e-6)).postln;
    };
};

score.recordNRT(
    outputFilePath: out, headerFormat: "wav", sampleFormat: "int16",
    options: server.options, sampleRate: 44100, duration: len,
    action: { "NRT done".postln; server.remove; 0.exit }
);
)
