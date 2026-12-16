#!/usr/bin/env python3
"""Checks the simavr log of the XOD threshold-dimmer patch (../threshold-dimmer).

The patch: analog-read A0 -> pwm-write D9, and analog-read A0 -> greater(0.5) -> digital-write D13.
Each log line is taken when the firmware starts an ADC conversion, so the registers in line k+1 show
what loop() wrote for the reading in line k. The model of the transpiled XOD code, in 32-bit float
as avr-gcc computes it:
  count = mV * 1023 // 5000          (simavr's ADC scaling, measured in arduino/sim)
  VAL   = count / 1023.              (xod/gpio/analog-read)
  pwm   = int(clamp(VAL) * 255.0)    (xod/gpio/pwm-write -> analogWrite(9, pwm))
  D13   = VAL > 0.5                  (xod/core/greater -> xod/gpio/digital-write)
analogWrite(9, 0 or 255) drives the pin LOW/HIGH with PWM off (COM1A1 clear); 1..254 sets COM1A1
and OCR1A. Usage: check_xod_sim.py log.txt [--png out.png]
"""
import sys

import numpy as np

F_CPU = 16_000_000
fails = 0


def check(ok, msg):
    global fails
    print(("OK   " if ok else "FAIL ") + msg)
    if not ok:
        fails += 1


rows = [tuple(int(x) for x in ln.split()[1:]) for ln in open(sys.argv[1]) if ln.startswith("ADC ")]
cyc, mv, tccr, ocr, portb = (np.array(c) for c in zip(*rows))
n = len(rows)
check(n > 1500, f"{n} analog reads in 2 s ({(cyc[-1] - cyc[0]) / (n - 1) / F_CPU * 1e3:.3f} ms per XOD transaction)")
check(abs(cyc[0] / F_CPU - 0.100) < 0.002,
      f"first read at {cyc[0] / F_CPU * 1e3:.1f} ms (the XOD runtime's setup() waits delay(100) first)")

count = np.minimum(1023, mv * 1023 // 5000)
val = count.astype(np.float32) / np.float32(1023.0)
pwm = (np.clip(val, 0, 1) * np.float32(255.0)).astype(np.int64)
led = val > np.float32(0.5)

# registers in row k+1 answer the reading in row k
p, t, o, b = pwm[:-1], tccr[1:], ocr[1:], portb[1:]
com1a1 = (t & 0x80) != 0
pb1 = (b >> 1) & 1
pb5 = ((b >> 5) & 1).astype(bool)
mid = (p > 0) & (p < 255)
ok_mid = mid & com1a1 & (o == p)
ok_lo = (p == 0) & ~com1a1 & (pb1 == 0)
ok_hi = (p == 255) & ~com1a1 & (pb1 == 1)
match = ok_mid | ok_lo | ok_hi
check(match.all(), f"D9 PWM matches the model for {int(match.sum())}/{len(match)} readings "
      f"({int(mid.sum())} via OCR1A, {int((p == 0).sum())} at 0, {int((p == 255).sum())} at 255)")
check(len(np.unique(o[mid])) > 200, f"{len(np.unique(o[mid]))} distinct OCR1A values seen on the ramp")
check((pb5 == led[:-1]).all(), f"D13 equals VAL > 0.5 for {int((pb5 == led[:-1]).sum())}/{len(pb5)} readings")
edges = np.flatnonzero(np.diff(pb5.astype(int)))
check(len(edges) == 2, f"D13 switches {len(edges)} times (one rise, one fall)")
if len(edges) == 2:
    up_mv, dn_mv = mv[edges[0] + 1], mv[edges[1] + 1]
    check(up_mv >= 2503 and mv[edges[0]] < 2503 and dn_mv < 2503,
          f"D13 rises at the first reading of {up_mv} mV (count >= 512 needs 2503 mV) and falls at {dn_mv} mV")
# control: a model that rounds instead of truncating the duty is wrong somewhere
rounded = np.rint(np.clip(val, 0, 1) * 255).astype(np.int64)[:-1]
check(int(((rounded != p) & mid).sum()) > 50,
      f"control: rounding the duty instead of int() disagrees on {int(((rounded != p) & mid).sum())} readings")

if "--png" in sys.argv:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ts = cyc / F_CPU
    duty_seen = np.where(com1a1, o, np.where(pb1 == 1, 255, 0))
    fig, ax = plt.subplots(2, 1, figsize=(8, 5), sharex=True, gridspec_kw={"height_ratios": [3, 1]})
    ax[0].plot(ts, mv * 255 / 5000, color="0.6", lw=1, label="A0 in (mV, scaled to 0..255)")
    ax[0].plot(ts[1:], duty_seen, color="tab:orange", lw=1.5, label="D9 PWM duty read from Timer1")
    ax[0].set_ylabel("0..255"); ax[0].legend(loc="upper right", fontsize=8)
    ax[0].set_title("XOD patch transpiled by xod-cli, compiled for Uno, run in simavr")
    ax[1].step(ts[1:], pb5, color="tab:red", where="post"); ax[1].set_yticks([0, 1])
    ax[1].set_ylabel("D13"); ax[1].set_xlabel("simulated seconds")
    fig.tight_layout(); fig.savefig(sys.argv[sys.argv.index("--png") + 1], dpi=110)
sys.exit(1 if fails else 0)
