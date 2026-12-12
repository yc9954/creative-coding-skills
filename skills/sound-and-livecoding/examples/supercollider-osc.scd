// SuperCollider: a SynthDef, a Pbind pattern, and OSC both ways (sound -> visuals, controller -> sound).
// Untested here (no sclang/scsynth in this environment). Run block by block in the SC IDE (Cmd/Ctrl+Enter
// inside each ( ... )). Visuals (TouchDesigner OSC In CHOP/DAT, p5 via a WebSocket bridge) listen on UDP 9000.

s.boot;

(
SynthDef(\pluck, { |out = 0, freq = 220, amp = 0.2, pan = 0, cutoff = 2000, rel = 0.4|
    var env = EnvGen.kr(Env.perc(0.005, rel), doneAction: Done.freeSelf);
    var sig = RLPF.ar(Saw.ar(freq * [1, 1.005]).sum, cutoff * env.linexp(0, 1, 0.3, 1), 0.3);
    Out.ar(out, Pan2.ar(sig * env * amp, pan));
}).add;          // .add (not .send) so patterns know the argument names
)

(
~vis = NetAddr("127.0.0.1", 9000);         // where the visuals listen
Pdef(\bass,
    Pbind(
        \instrument, \pluck,
        \degree, Pseq([0, 0, 7, 0, 2, 0, -3, -1], inf),
        \octave, 3,
        \dur, 0.25,
        \cutoff, Pwhite(800, 3000),
        // send every note to the visuals, timed with the audio: schedule the message at the
        // event's logical time + server latency, so the flash lines up with the sound
        \vis, Pfunc { |ev|
            var lat = s.latency;
            SystemClock.sched(lat, { ~vis.sendMsg("/note", ev.use { ~freq.value }, ev[\cutoff]); nil });
            0
        }
    )
).play(TempoClock(120/60));
)

// Receive control from a controller / TouchDesigner / Python on sclang's port (57120 by default).
(
OSCdef(\cutoff, { |msg, time, addr, recvPort|
    // msg = ['/ctl/cutoff', value]
    Pdef(\bass).set(\cutoff, msg[1].linexp(0, 1, 200, 8000));
}, '/ctl/cutoff');
)
NetAddr.langPort.postln;      // confirm the port
// test from SC itself: NetAddr("127.0.0.1", NetAddr.langPort).sendMsg("/ctl/cutoff", 0.5);

// Stop: Pdef(\bass).stop; OSCdef(\cutoff).free;   or Cmd/Ctrl + . (stops everything)
