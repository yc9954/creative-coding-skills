# Sonic Pi: live_loops kept in time by cue/sync, plus OSC out (to visuals) and OSC in (from a controller).
# Untested here (no Sonic Pi in this environment). Paste into a Sonic Pi buffer and press Run;
# edit and Run again while it plays - live_loops are replaced in time, not restarted.

use_bpm 120
use_osc "127.0.0.1", 9000            # visuals listen on UDP 9000 (TouchDesigner OSC In, a bridge, ...)

live_loop :clock do
  cue :beat                          # other loops sync to this
  sleep 1
end

live_loop :drums, sync: :beat do
  sample :bd_haus, amp: 1.5
  osc "/kick", 1                     # one message per kick for the visuals
  sleep 0.5
  sample :drum_cymbal_closed, amp: 0.4
  sleep 0.5
end

live_loop :bass, sync: :beat do
  n = (ring :c2, :c2, :c3, :c2, :eb2, :c2, :g1, :bb1).tick
  co = get(:cutoff) || 90            # set by the OSC loop below
  synth :tb303, note: n, release: 0.2, cutoff: co
  osc "/note", note(n)
  sleep 0.25
end

# Incoming OSC (Sonic Pi listens on port 4560). Addresses arrive as "/osc*/<address>".
# Send e.g. /ctl/cutoff 0.5 from TouchDesigner / Python to 127.0.0.1:4560
# (Prefs > IO: enable "Allow incoming OSC" / "receive remote OSC" for other machines).
live_loop :osc_in do
  use_real_time                      # react immediately, no scheduling latency
  v = sync "/osc*/ctl/cutoff"
  set :cutoff, 60 + v[0] * 70
end
