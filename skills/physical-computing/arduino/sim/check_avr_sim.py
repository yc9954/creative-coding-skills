#!/usr/bin/env python3
"""Checks what sensor_to_serial.ino does when it runs, compiled for an Arduino Uno and simulated in simavr.

Reads the log of sim_sensor.c ("ADC <cycle> <mV>" per analogRead, "TX <cycle> <byte>" per byte sent) and checks:
  1. 2 s of running gives 1 setup read + 200 loop reads (100 Hz) and 200 frames on the serial port
  2. every frame decodes with scripts/pclib.py (COBS, then CRC-8 0x07), payload is 4 bytes, and seq counts
     0, 1, 2, ... with none lost
  3. frames are 10 ms apart on average (each gap 9 to 11 ms: millis() ticks every 1.024 ms)
  4. every sent value equals a model of the sketch: ADC count = mV * 1023 / 5000 (simavr's scaling, measured; AVR
     datasheets say Vin * 1024 / Vref, so a real board reads 819 where simavr gives 818 at 4 V),
     EMA with alpha 0.2 in 32-bit float as the AVR computes it, rounded with +0.5f. The 1024 version is
     checked to fail, so the check can tell the two apart
  5. step response: the 1000 -> 4000 mV step at 0.5 s reaches 90% after the number of frames that
     1 - 0.8^n >= 0.9 predicts (11), and the 2 Hz sine part lags its input as an EMA should (control:
     the raw ADC counts do not match the sent values, so the smoothing really runs on the board)
  6. a plot of input counts and sent values goes to --png
Usage: check_avr_sim.py log.txt --png out.png
"""
import argparse, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'scripts'))
import pclib  # noqa: E402

F_CPU = 16_000_000
fails = 0


def check(ok, msg):
    global fails
    print(('OK   ' if ok else 'FAIL ') + msg)
    fails += 0 if ok else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('log')
    ap.add_argument('--png', required=True)
    a = ap.parse_args()
    adc, tx = [], []
    for line in open(a.log):
        p = line.split()
        if len(p) == 3 and p[0] == 'ADC':
            adc.append((int(p[1]), int(p[2])))
        elif len(p) == 3 and p[0] == 'TX':
            tx.append((int(p[1]), int(p[2])))

    # split the byte stream into frames at 0x00, remembering when each frame's first byte left
    frames, cur, start = [], [], None
    for cyc, b in tx:
        if start is None:
            start = cyc
        if b == 0:
            frames.append((start, bytes(cur)))
            cur, start = [], None
        else:
            cur.append(b)
    check(len(adc) == 201 and len(frames) == 200,
          f'{len(adc)} analogRead calls (1 in setup + 200 in loop) and {len(frames)} frames in 2 s')

    payloads, good = [], 0
    for _, fr in frames:
        d = pclib.cobs_decode(fr)
        if d is not None and len(d) == 4 and pclib.crc8(d[:3]) == d[3]:
            good += 1
        payloads.append(d)
    check(good == len(frames), f'{good}/{len(frames)} frames decode (COBS) with a correct CRC-8')
    seqs = [p[0] for p in payloads]
    check(seqs == [i % 256 for i in range(len(seqs))], f'seq runs 0..{seqs[-1]} with no gaps')

    t_frame = np.array([c for c, _ in frames]) / F_CPU
    gaps = np.diff(t_frame) * 1000
    check(abs(gaps.mean() - 10) < 0.1 and gaps.min() >= 9 and gaps.max() <= 11,
          f'frame gaps mean {gaps.mean():.3f} ms, min {gaps.min():.3f}, max {gaps.max():.3f} (10 ms target)')

    sent = np.array([p[1] << 8 | p[2] for p in payloads])
    def ema_model(counts):
        alpha = np.float32(0.2)
        s = np.float32(counts[0])
        out = []
        for c in counts[1:]:
            s = np.float32(s + np.float32(alpha * np.float32(np.float32(c) - s)))
            out.append(int(np.float32(s + np.float32(0.5))))
        return np.array(out)

    counts = [min(1023, mv * 1023 // 5000) for _, mv in adc]
    model = ema_model(counts)
    same = int((model == sent).sum())
    check(same == len(sent), f'sent values match the float32 EMA model {same}/{len(sent)} '
                             f'(max diff {np.abs(model - sent).max()})')
    m1024 = ema_model([min(1023, (mv << 10) // 5000) for _, mv in adc])
    check(int((m1024 == sent).sum()) < len(sent) * 0.9,
          f'control: with the datasheet scaling (x1024) only {int((m1024 == sent).sum())}/{len(sent)} match')
    raw = np.array(counts[1:])
    check(int((raw == sent).sum()) < len(sent) // 2,
          f'control: raw ADC counts equal the sent values in only {int((raw == sent).sum())}/{len(sent)} frames')

    t_read = np.array([c for c, _ in adc[1:]]) / F_CPU
    lo, hi = 1000 * 1023 // 5000, 4000 * 1023 // 5000
    after = np.where(t_read >= 0.5)[0]
    k0 = after[0]
    n90 = int(np.argmax(sent[k0:] >= lo + 0.9 * (hi - lo))) + 1
    check(n90 == 11, f'step 1000 -> 4000 mV: 90% reached after {n90} frames (1 - 0.8^n >= 0.9 gives 11)')
    sl = slice(int(np.searchsorted(t_read, 1.25)), len(t_read))
    lag = []
    for d in range(0, 15):
        lag.append(np.corrcoef(raw[sl][:len(raw[sl]) - d], sent[sl][d:])[0, 1])
    best = int(np.argmax(lag))
    # an EMA with alpha 0.2 at 100 Hz delays a 2 Hz sine by atan(w*tau)/w, tau = (1-a)/a * 10 ms = 40 ms
    w = 2 * np.pi * 2
    tau = (1 - 0.2) / 0.2 * 0.010
    expect = np.arctan(w * tau) / w * 100
    check(abs(best - expect) <= 1, f'2 Hz sine: sent values lag the input by {best} frames '
                                   f'(EMA phase lag predicts {expect:.1f})')

    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(9, 4.2), dpi=100)
    ax.plot(t_read, raw, color='#888888', lw=1, label='A0 reading (counts)')
    ax.plot(t_frame, sent, color='#e4572e', lw=1.6, label='value in each serial frame (EMA)')
    ax.set_xlabel('seconds (simulated ATmega328P at 16 MHz)'); ax.set_ylabel('ADC counts')
    ax.set_title('sensor_to_serial.ino compiled for Uno, run in simavr, decoded from its UART')
    ax.legend(loc='upper left'); ax.set_ylim(0, 1024)
    fig.tight_layout(); fig.savefig(a.png); plt.close(fig)
    print(f'plot -> {a.png}')
    print('avr-sim: ALL PASSED' if not fails else f'avr-sim: {fails} FAILED')
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
