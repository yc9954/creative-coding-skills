<CsoundSynthesizer>
; Csound: run with `csound tone.csd` (writes tone.wav). Checked: csound/check_csound.py renders it and measures the pitches.
<CsOptions>
-o tone.wav -W
</CsOptions>
<CsInstruments>
sr = 48000
ksmps = 32
nchnls = 2
0dbfs = 1
instr 1
  kenv linseg 0, 0.02, 0.4, p3 - 0.22, 0.3, 0.2, 0
  aout oscili kenv, p4
  outs aout, aout
endin
</CsInstruments>
<CsScore>
i 1 0   1   220
i 1 1   1   330
i 1 2   2   440
</CsScore>
</CsoundSynthesizer>
