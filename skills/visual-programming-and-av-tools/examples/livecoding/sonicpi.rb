# Sonic Pi. Paste into a buffer and press Run; edit while it plays. Untested in this repo.
live_loop :kick do
  sample :bd_haus, rate: 1
  sleep 0.5
end

live_loop :hats do
  with_fx :reverb, room: 0.6 do
    sample :drum_cymbal_closed, rate: 1.5, amp: 0.6
  end
  sleep 0.25
end
