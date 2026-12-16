# Sonic Pi 3.x program measured by run_sonicpi.py. __OUT__ is replaced with a scratch file path.
# Timeline (use_bpm 120, one beat = 0.5 s), all with the :sine synth:
#   beats 0-3   tempo + ring/tick: C4 E4 G4 C5, one per beat
#   beats 5, 6  amp: a4 at amp 1, then amp 0.5
#   beats 8, 12 reverb: a dry a4, then the same note inside with_fx :reverb
use_bpm 120
use_synth :sine

first_rand = rand                 # fresh run, no seed set: Sonic Pi's default seed

4.times do
  play (ring :c4, :e4, :g4, :c5).tick, release: 0.2
  sleep 1
end
sleep 1

play :a4, amp: 1, release: 0.3
sleep 1
play :a4, amp: 0.5, release: 0.3
sleep 2

play :a4, release: 0.1
sleep 4
with_fx :reverb, room: 0.9, mix: 0.6 do
  play :a4, release: 0.1
end
sleep 4

use_random_seed 1234
seeded = 4.times.map { rand }
use_random_seed 1234
again = 4.times.map { rand }
use_random_seed 1235
other = 4.times.map { rand }
use_random_seed 1234
picks = 4.times.map { choose([60, 62, 64, 67, 69]) }

File.write("__OUT__", [first_rand, seeded, again, other, picks].inspect)
