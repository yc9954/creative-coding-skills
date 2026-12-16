# A short seeded Sonic Pi piece for the gallery spectrogram (run_sonicpi.py records it).
# Two live_loops kept in step with cue/sync; the melody is picked from a scale with a fixed seed,
# so every run plays the same notes.
use_bpm 120
use_random_seed 2026

live_loop :clock do
  cue :tick
  sleep 1
end

live_loop :pad, sync: :tick do
  use_synth :hollow
  play_chord (chord (ring :e3, :c3, :g3, :d3).tick, :minor7), release: 4, amp: 0.6
  sleep 4
end

live_loop :melody, sync: :tick do
  use_synth :pretty_bell
  notes = scale(:e4, :minor_pentatonic, num_octaves: 2)
  8.times do
    play notes.choose, release: 0.3, amp: 0.5
    sleep 0.5
  end
end

live_loop :pulse, sync: :tick do
  use_synth :sine
  play :e2, release: 0.4, amp: 0.8
  sleep 1
end

at 16 do
  File.write("__OUT__", "done")
end
