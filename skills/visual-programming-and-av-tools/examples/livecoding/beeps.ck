// ChucK: strongly-timed audio. Run with `chuck beeps.ck`. Untested in this repo.
SinOsc s => ADSR env => dac;
env.set(5::ms, 80::ms, 0.3, 200::ms);
0.3 => s.gain;
while (true) {
    Std.rand2f(200, 900) => s.freq;   // random pitch
    env.keyOn();  120::ms => now;     // advancing `now` is how time passes
    env.keyOff(); 130::ms => now;
}
