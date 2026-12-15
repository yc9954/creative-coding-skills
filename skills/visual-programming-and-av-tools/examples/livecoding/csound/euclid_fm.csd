<CsoundSynthesizer>
; Generative Csound piece written for this repo: a conductor instrument computes a Euclidean rhythm
; and schedules FM bell notes (foscili) with pitches drawn by `random` from a pentatonic scale.
; Render offline (no audio device):
;   csound -d -m0 --omacro:SEED=7 -o euclid_fm.wav euclid_fm.csd
; Each scheduled note is printed as "NOTE t=<start> f=<Hz> i=<index>", which check_csound.py
; compares with the audio. SEED (default 7) fixes the pitch sequence; the rhythm does not depend on it.
<CsOptions>
-W
</CsOptions>
<CsInstruments>
sr = 44100
ksmps = 32
nchnls = 1
0dbfs = 1

#ifndef SEED
#define SEED #7#
#end

seed $SEED

gisteps  = 16          ; steps per bar
gihits   = 5           ; pulses per bar: E(5,16)
gibars   = 4
gistep   = 0.125       ; seconds per step (120 bpm sixteenths)
giscale[] fillarray 0, 2, 4, 7, 9   ; major pentatonic, semitones
gibase   = 220         ; Hz

instr 1  ; conductor: runs once at time 0 and schedules every note
  ibar = 0
  while ibar < gibars do
    istep = 0
    while istep < gisteps do
      ; Euclidean pulse test: step s is a hit when (s*k) mod n < k  (evenly spread k hits in n steps)
      if ((istep * gihits) % gisteps) < gihits then
        ideg   = int(random(0, 4.999))
        ioct   = int(random(0, 1.999))
        ifreq  = gibase * 2 ^ ((giscale[ideg] + 12 * ioct) / 12)
        iwhen  = (ibar * gisteps + istep) * gistep
        iindex = 1.5 + ibar          ; brighter each bar
        prints "NOTE t=%.4f f=%.4f i=%.2f\n", iwhen, ifreq, iindex
        schedule 2, iwhen, 0.9, ifreq, iindex
      endif
      istep += 1
    od
    ibar += 1
  od
  turnoff
endin

instr 2  ; FM bell: carrier = p4, modulator = 1.4 * p4 (inharmonic ratio), index decays with the note
  ifreq = p4
  kenv  expseg 0.0001, 0.004, 0.25, p3 - 0.004, 0.0001
  kidx  linseg p5, p3, 0.2
  asig  foscili kenv, ifreq, 1, 1.4, kidx
  out asig
endin

instr 3  ; FM test tone for the spectrum check: kcps=p4, car=p5, mod=p6, index=p7 (constant)
  asig foscili 0.3, p4, p5, p6, p7
  out asig
endin
</CsInstruments>
<CsScore>
#ifdef FMTEST
i 3 0 2 100 5 1 $FMTEST
#else
i 1 0 0.01
e 9
#end
</CsScore>
</CsoundSynthesizer>
