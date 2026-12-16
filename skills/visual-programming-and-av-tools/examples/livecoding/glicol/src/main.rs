// Renders Glicol code offline with the `glicol` crate (the engine behind glicol.org), no audio device.
// Usage: glicol-render <out.f32> <seconds> <bpm> <seed> <code.glicol> [<edit_at_seconds> <code2.glicol>]
// Writes interleaved stereo f32 little-endian at 44100 Hz. With a second file, that code is handed to the
// engine at <edit_at_seconds>, the way the editor does on Ctrl-Enter; stderr reports when it was handed over
// and any error code the engine returned (1 parse, 2 unknown sample, 3 unknown reference). When the engine
// applied the edit is measured from the audio (check_glicol.py).
use glicol::Engine;
use std::{env, fs, io::Write};

const N: usize = 128;
const SR: usize = 44100;

fn main() {
    let a: Vec<String> = env::args().collect();
    if a.len() != 6 && a.len() != 8 {
        eprintln!("usage: glicol-render <out.f32> <seconds> <bpm> <seed> <code.glicol> [<edit_at_seconds> <code2.glicol>]");
        std::process::exit(2);
    }
    let secs: f32 = a[2].parse().expect("seconds");
    let bpm: f32 = a[3].parse().expect("bpm");
    let seed: usize = a[4].parse().expect("seed");
    let code = fs::read_to_string(&a[5]).expect("code file");
    let edit = if a.len() == 8 {
        let at = (a[6].parse::<f32>().expect("edit time") * SR as f32) as usize;
        Some((at, fs::read_to_string(&a[7]).expect("second code file")))
    } else {
        None
    };

    let mut e = Engine::<N>::new();
    e.set_sr(SR);
    e.set_bpm(bpm);
    e.set_seed(seed);
    e.update_with_code(&code);

    let total = (secs * SR as f32) as usize;
    let mut out: Vec<f32> = Vec::with_capacity(total * 2 + 2 * N);
    let mut n = 0usize;
    let mut handed = false;
    while n < total {
        if let Some((at, c2)) = &edit {
            if !handed && n >= *at {
                e.update_with_code(c2);
                handed = true;
                eprintln!("edit handed to engine at sample {n}");
            }
        }
        let (bufs, result) = e.next_block(vec![]);
        if result[0] != 0 {
            eprintln!("engine error code {} at sample {n}", result[0]);
        }
        for i in 0..N {
            out.push(bufs[0][i]);
            out.push(bufs[1][i]);
        }
        n += N;
    }
    let mut f = fs::File::create(&a[1]).expect("out file");
    let bytes: Vec<u8> = out.iter().flat_map(|v| v.to_le_bytes()).collect();
    f.write_all(&bytes).expect("write");
}
