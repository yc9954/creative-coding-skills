// ChucK: a 3-against-4 polyrhythm written as two sporked shreds that each keep their own time.
// Strongly timed: a shred sounds a note, then advances `now` by its own step; the VM interleaves the
// shreds sample-exactly, so the two voices line up on every cycle without any shared clock code.
//
// Offline render (no sound card):
//   chuck --silent --srate:44100 polyrhythm.ck:out.wav:7          (file, seed)
//   chuck --silent --srate:44100 polyrhythm.ck:out.wav:7:clicks   (sample-exact click test)
//   chuck --silent --srate:44100 polyrhythm.ck:out.wav:7:tone     (440 Hz test tone)
// Live: drop --silent and the file argument still records while you listen.
// Every note is printed as: NOTE <voice> <sample> <Hz>. check_chuck.py compares these with the audio.

me.arg(0) => string outfile;
if (outfile.length() == 0) "polyrhythm.wav" => outfile;
7 => int seed;
if (me.args() > 1) Std.atoi(me.arg(1)) => seed;
"piece" => string mode;
if (me.args() > 2) me.arg(2) => mode;
Math.srandom(seed);

Gain master => dac;
0.3 => master.gain;
dac => WvOut rec => blackhole;      // record whatever reaches the dac
outfile => rec.wavFilename;

1.2::second => dur cycle;           // one bar: 3 steps of 0.4 s against 4 steps of 0.3 s
3 => int bars;
[0, 2, 4, 7, 9] @=> int penta[];    // major pentatonic, semitones above the root

fun void voice(int split, int root)
{
    SinOsc s => ADSR env => master;
    env.set(2::ms, 60::ms, 0.25, 80::ms);
    cycle / split => dur step;
    for (0 => int i; i < bars * split; i++)
    {
        Std.mtof(root + penta[Math.random2(0, 4)]) => float hz;
        hz => s.freq;
        <<< "NOTE", split, (now / samp) $ int, hz >>>;
        env.keyOn();
        180::ms => now;             // hold
        env.keyOff();
        step - 180::ms => now;      // the release rings into the rest of the step
    }
}

fun void click(dur period, int count)
{
    Impulse imp => dac;
    for (0 => int i; i < count; i++)
    {
        period => now;
        0.5 => imp.next;
        <<< "CLICK", (now / samp) $ int >>>;
    }
    // A shred's own UGens leave the graph when the shred ends, before the sample it just set is
    // computed. Without this extra sample the last click of each shred is never heard
    // (mode "clicks-nohold" leaves it out so check_chuck.py can show the difference).
    if (mode != "clicks-nohold") 1::samp => now;
}

if (mode == "clicks" || mode == "clicks-nohold")
{
    spork ~ click(1000::samp, 4);   // 1000, 2000, 3000, 4000
    spork ~ click(1500::samp, 2);   // 1500, 3000 (lands on the same sample as the other shred)
    5000::samp => now;
}
else if (mode == "tone")
{
    SinOsc t => dac;
    440 => t.freq;
    0.5 => t.gain;
    1::second => now;
}
else
{
    spork ~ voice(3, 48);          // low voice, 3 per bar
    spork ~ voice(4, 72);          // high voice, 4 per bar
    bars * cycle + 400::ms => now;  // children end when this parent shred ends
}
rec.closeFile();
