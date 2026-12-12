// Use a Strudel pattern as a *pattern engine* for your own Web Audio voices and visuals.
// Any object with queryArc(begin, end) -> haps works (Strudel Pattern from @strudel/core or @strudel/web).
// A hap has whole.begin/end (Fractions, in cycles), value ({s, note, ...}) and hasOnset().
//   const sch = new PatternScheduler(ctx, pattern, { cps: 0.5, play: (v, t, dur) => ... });
//   sch.start();                    // live: look-ahead timer        sch.renderRange(0, 4)  // offline
//   draw: sch.activeAt(sch.cycleAt(ctx.currentTime))  -> haps sounding now, for visuals

export class PatternScheduler {
  constructor(ctx, pattern, { cps = 0.5, play, lookahead = 0.1, interval = 25, origin } = {}) {
    Object.assign(this, { ctx, pattern, cps, play, lookahead, interval });
    this.origin = origin ?? ctx.currentTime + 0.1;   // context time of cycle 0
    this.cursor = 0;                                  // cycles already scheduled
    this.timer = null;
  }
  timeOf(cycle) { return this.origin + cycle / this.cps; }
  cycleAt(time) { return (time - this.origin) * this.cps; }

  // Schedule every hap whose onset lies in [c0, c1). Returns the list (useful for tests/logging).
  renderRange(c0, c1) {
    const out = [];
    for (const hap of this.pattern.queryArc(c0, c1)) {
      if (!hap.hasOnset()) continue;                  // fragments of events that started earlier
      const begin = hap.whole.begin.valueOf(), end = hap.whole.end.valueOf();
      const t = this.timeOf(begin), dur = (end - begin) / this.cps;
      this.play?.(hap.value, t, dur);
      out.push({ cycle: begin, time: t, dur, value: hap.value });
    }
    return out;
  }

  // Live: a timer schedules slightly ahead of the audio clock (setTimeout jitters; the audio clock doesn't).
  start() {
    this.cursor = Math.max(this.cursor, this.cycleAt(this.ctx.currentTime));
    const tick = () => {
      const until = this.cycleAt(this.ctx.currentTime + this.lookahead);
      if (until > this.cursor) { this.renderRange(this.cursor, until); this.cursor = until; }
    };
    tick(); this.timer = setInterval(tick, this.interval);
  }
  stop() { clearInterval(this.timer); this.timer = null; }

  // Haps sounding at a given cycle (for drawing). Cheap: query a tiny arc.
  activeAt(cycle) {
    return this.pattern.queryArc(cycle, cycle + 1e-6).filter((h) => h.whole);
  }
}
