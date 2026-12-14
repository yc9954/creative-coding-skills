# Text-to-MIDI music languages: Melrose and Handel

Two small languages that write music as text and can save it as a Standard MIDI File, so an agent can
compose, check the notes and hand a `.mid` to any DAW, synth or visual without a sound card.
Both were run here headlessly; see "What was verified" at the end.

| | Melrose | Handel |
|---|---|---|
| Home | melrōse.org, github.com/emicklei/melrose | handel-pl.github.io, github.com/ddj231/Handel |
| Runs in | Go program `melrose` (REPL, VS Code plugin, HTTP API) driving MIDI ports | browser (Tone.js 14 inside), npm `handel-pl` |
| License | MIT | MIT in LICENSE (package.json says ISC) |
| Best at | live-editing sequences sent to hardware/soft synths, chord progressions, transforms | very small readable programs for beginners, chunk = track |
| MIDI out | `export('name', obj)` or our `scripts/melrose-export` | `RunHandel(code, {outputMidi: true})`, our `scripts/handel-to-midi.mjs` |

## Melrose in one page
Notation per note: `(fraction)(dot)(name)(accidental)(octave)(dynamic)`. Default is a quarter note in octave 4.

| Write | Means |
|---|---|
| `c` `e5` `f#` `b_` | C4, E5, F sharp 4, B flat 4 (`#` sharp, `_` flat) |
| `8e5` `2c` `1g` `16a` | eighth, half, whole, sixteenth |
| `.c` / `2.e5` | dotted quarter / dotted half (1.5 x) |
| `=` `8=` | rest (quarter / eighth) |
| `c+` `c++` `c-` `c---` | louder / softer (up to 5 signs) |
| `(c e g)` | notes played together (a group) |
| `c/m` `c#5/m/2` `a/7` | chords: minor, second inversion, seventh |

Functions used most (all return values you can combine):
- `sequence('8c e g')` / `seq`, `note('c#')`, `chord('c/m')`, `scale('e/m')`, `progression('c', 'ii V I')`.
- Transforms: `transpose(n, x)`, `octave(n, x)`, `reverse(x)`, `repeat(n, x)`, `join(a, b)` (or `a + b`),
  `fraction(8, x)` (set every duration), `resequence('1 3 2', x)`, `merge(a, b)`.
- Time: `bpm(90)`, `biab(4)` (beats in a bar), `onbar(1, x)` (start at bar 1).
- Tracks: `track('name', channel, onbar(1, x))`, `multitrack(t1, t2, ...)`.
- `play(x)`, `loop(x)` send to a MIDI port; `export('file', x)` writes `file.mid`.
- An expression can continue on the next line only if that line starts with a TAB or four spaces.

### Headless export (`scripts/melrose-export`)
`melrose` itself wants MIDI devices. `scripts/melrose-export/main.go` uses melrose v1.0.0 as a Go library
with a silent audio device (it only moves the playback clock), evaluates a `.mel` file and exports one variable:

```bash
cd skills/sound-and-livecoding/scripts/melrose-export
go build -o /tmp/melrose-export .     # needs ALSA headers (libasound2-dev): the module links RtMidi via cgo
/tmp/melrose-export -var song -o song.mid ../../examples/melrose/progression.mel
```

Example (`examples/melrose/progression.mel`): Dm-G-C whole-note chords from `progression('c', 'ii V I')`,
a melody with a rest, a dotted half and one louder note, and a bass `octave(-1, ...)`, as three tracks.

## Handel in one page
```
start
    chunk keys using first, second      # a chunk is a track; parameters after "using"
        block
            play first                   # a saved playable already has its duration
            rest for 1b
            play second
            rest for 1b
        endblock loop for 2
    endchunk
    save upper = C4, E4, G4 for 1b       # notelist + duration = playable
    save lower = B3, D4, G4 for 1b
    run keys using upper, lower with bpm 100, loop for 2, sound piano
finish
```
- Notes are `C4`, `Eb3`, `F#2`; a list `C4, E4, G4` is a chord; `for 1b` / `for 3b` is the length in beats.
- `save name = ...` stores a notelist, playable or duration; names are lowercase letters only.
- `update name = ...`, `update name rshift 2` (semitones for notes, beats for durations), `lshift`.
- `block ... endblock loop for N` (blocking loop), `if a > b then ... else ... endif`, `randint 1 to 5`, `eval`.
- `run chunk with bpm 100, loop for 4, sound piano` - chunks run at the same time (tracks). Sounds:
  piano, synth, casio, kick, snare, hihat, or your own sampler with `load ... as`.
- Browser: `Handel.RunHandel(code)` plays through Tone.js; `Handel.StopHandel()` stops;
  `RunHandel(code, {outputMidi: true})` builds a MIDI file and starts a download instead of playing.

### Headless export (`scripts/handel-to-midi.mjs`)
`node scripts/handel-to-midi.mjs <depsDir> song.handel out.mid`, where `<depsDir>` has `handel-pl` and
`node-web-audio-api` (both pinned in `scripts/package.json`). It is a shim around the browser bundle:
1. `window`/`self` = `globalThis` and the Web Audio classes from node-web-audio-api copied onto it.
2. `AudioContext` with `sinkId: {type: 'none'}` (no sound card), suspended once right after creation:
   otherwise standardized-audio-context inside Tone waits for a `statechange` that never comes and
   `RunHandel` hangs forever.
3. `globalThis.length = 0`: Handel's chunk code reads a bare `length`, which in a browser is `window.length`.
4. `document.createElement('a')` and `URL.createObjectURL` stubs that catch the MIDI Blob; `fetch` throws.

## Gotchas
- Melrose `export` writes every track on MIDI channel 1 in v1.0.0 (the channel given to `track()` is not
  written; seen in `midi/file/write.go` and in our output). Re-channel in the DAW if it matters.
- Melrose default velocity is 59 (`Normal` in core/constants.go); `+` raised one note to 64.
- Handel's MIDI has no tempo event: notes are placed in seconds against the default 120 bpm, 480 ticks per
  beat. A beat at `bpm 100` is 576 ticks, at the default 140 bpm 411 ticks. Read times in seconds, not beats.
- Handel's MIDI: every note velocity 127, channel 1, no program change (the `sound` name is not saved),
  plus an empty `global` track when everything is in chunks.
- `update x rshift/lshift` failed in our Node run of handel-pl 0.8.24 ("Cannot read properties of null"),
  also for the README's own example, and `loop while note lessthan C3` from the README did not parse.
  Not checked in a browser, so treat shifting as untested; the example avoids it.

## What was verified
`scripts/verify.sh` step 8 builds `melrose-export`, exports the example and checks all 21 notes (chord
pitches at 0 / 2.5 / 5 s, melody pitches, the rest, the dotted half, the louder note, the bass octave);
runs the Handel example twice (byte-identical .mid) and checks 24 chord notes every 1.2 s and 8 bass notes;
then draws both files with `examples/midi_pianoroll.py` (its own small SMF reader) into
`gallery/sound-and-livecoding/midi_languages_roll.png` and fails if the image is blank.
Not tested: Melrose live playback to MIDI ports, its REPL / VS Code plugin / HTTP API; Handel sound in a
browser, custom samplers, and how either sounds.
