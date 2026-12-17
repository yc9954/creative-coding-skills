#!/usr/bin/env node
// A small patch engine that follows the execution rules of cables.gl (MIT, cables-gl/cables),
// as described in the cables docs (trigger ports, creating ports, callbacks) and the jsdoc page
// of its core_port.js. Our own code: nothing from cables is copied or loaded.
//
// Rules modelled (see SKILL.md, "cables-style patches"):
//  - value ports: set() only fires onChange when the new value !== the old one, unless the port
//    has changeAlways, or it is an array/object port (those fire on every set);
//    undefined becomes null; an OUTPUT port pushes the value to every linked input port.
//  - trigger ports: trigger() walks its links in insertion order, depth first: each downstream
//    chain finishes before the next link runs. A patch-wide trigger stack records the nesting.
//  - an exception in onChange marks the port crashed (later sets do nothing) and emits an
//    "exception" event; an exception in a triggered op disables that op, the other links still run.
//  - removing a link from a value input restores the value the user had set before linking;
//    an array/object input becomes null.
//  - MainLoop fires its trigger output once per frame; ops read values that were pushed earlier,
//    so trigger order decides whether a value is this frame's or last frame's.
//
// Usage: node cablescore.mjs --selftest [--out patch.png] [--save patch.json] [--load patch.json]
import fs from 'node:fs';
import zlib from 'node:zlib';

export const TYPE = { VALUE: 0, FUNCTION: 1, OBJECT: 2, ARRAY: 3, STRING: 5 };

export class Port {
  constructor(op, name, type, dir, value = null) {
    Object.assign(this, { op, name, type, dir, value, links: [], changeAlways: false,
      crashed: false, onChange: null, onTriggered: null, activity: 0 });
    this.formValue = value;                      // what the user typed in the op pane
  }
  get() { return this.value; }
  set(v) {
    if (v === undefined) v = null;
    if (!this.op.enabled || this.crashed) return;
    const always = this.changeAlways || this.type === TYPE.ARRAY || this.type === TYPE.OBJECT;
    if (v !== this.value || always) {
      this.value = v;
      try { this.forceChange(); } catch (e) {
        this.crashed = true;
        this.op.patch.emit('exception', { op: this.op.id, port: this.name, error: String(e.message || e) });
        return;
      }
    }
    if (this.dir === 'out') for (const l of this.links) l.portIn.set(v);
  }
  forceChange() { this.activity++; if (this.onChange) this.onChange(this, this.value); }
  trigger() {
    this.activity++;
    if (!this.links.length || !this.op.enabled) return;
    const stack = this.op.patch.triggerStack;
    for (const l of this.links) {
      stack.push(`${l.portIn.op.id}.${l.portIn.name}`);
      this.op.patch.maxDepth = Math.max(this.op.patch.maxDepth, stack.length);
      try { l.portIn._onTriggered(); } catch (e) {
        l.portIn.op.enabled = false;
        this.op.patch.emit('exception', { op: l.portIn.op.id, port: l.portIn.name, error: String(e.message || e) });
      }
      stack.pop();
    }
  }
  _onTriggered() { this.activity++; if (this.op.enabled && this.onTriggered) this.onTriggered(); }
}

class Op {
  constructor(patch, objName, id) {
    Object.assign(this, { patch, objName, id, enabled: true, portsIn: [], portsOut: [] });
  }
  _p(list, name, type, dir, v) { const p = new Port(this, name, type, dir, v); list.push(p); return p; }
  inTrigger(n) { return this._p(this.portsIn, n, TYPE.FUNCTION, 'in'); }
  outTrigger(n) { return this._p(this.portsOut, n, TYPE.FUNCTION, 'out'); }
  inFloat(n, v = 0) { return this._p(this.portsIn, n, TYPE.VALUE, 'in', v); }
  outNumber(n, v = 0) { return this._p(this.portsOut, n, TYPE.VALUE, 'out', v); }
  inArray(n) { return this._p(this.portsIn, n, TYPE.ARRAY, 'in'); }
  outArray(n) { return this._p(this.portsOut, n, TYPE.ARRAY, 'out'); }
  inObject(n) { return this._p(this.portsIn, n, TYPE.OBJECT, 'in'); }
  outObject(n) { return this._p(this.portsOut, n, TYPE.OBJECT, 'out'); }
  getPort(name, dir) {
    const p = (dir === 'out' ? this.portsOut : this.portsIn).find((q) => q.name === name);
    if (!p) throw new Error(`${this.objName}: no ${dir} port "${name}"`);
    return p;
  }
}

// ---- ops (names follow cables' Ops.Category.Name convention; the code is ours) -------------
export const OPS = {
  'Ops.Ours.MainLoop'(op) { op.trig = op.outTrigger('Trigger'); op.time = op.outNumber('Time'); },
  'Ops.Ours.Sequence'(op) {
    const ex = op.inTrigger('Execute'); const outs = [0, 1, 2, 3].map((i) => op.outTrigger(`Trigger ${i}`));
    ex.onTriggered = () => outs.forEach((o) => o.trigger());
  },
  'Ops.Ours.Timer'(op) {                          // time in seconds of the frame being drawn
    const ex = op.inTrigger('Update'); const out = op.outNumber('Time');
    ex.onTriggered = () => out.set(op.patch.time);
  },
  'Ops.Ours.Counter'(op) {
    const ex = op.inTrigger('Increment'); const out = op.outNumber('Count'); let c = 0;
    ex.onTriggered = () => out.set(++c);
  },
  'Ops.Ours.Multiply'(op) {
    const a = op.inFloat('Number 1', 1), b = op.inFloat('Number 2', 1), r = op.outNumber('Result');
    a.onChange = b.onChange = () => r.set(a.get() * b.get());
  },
  'Ops.Ours.Sin'(op) {
    const v = op.inFloat('Value'), r = op.outNumber('Result');
    v.onChange = () => r.set(Math.sin(v.get()));
  },
  'Ops.Ours.ArrayRange'(op) {                     // [0 .. n-1] as an array port
    const n = op.inFloat('Length', 8), r = op.outArray('Array');
    n.onChange = () => r.set(Array.from({ length: Math.max(0, n.get() | 0) }, (_, i) => i));
    n.onChange();
  },
  'Ops.Ours.ArrayLength'(op) {
    const a = op.inArray('Array'), r = op.outNumber('Length');
    a.onChange = () => r.set(a.get() ? a.get().length : 0);
  },
  'Ops.Ours.Repeat'(op) {                         // runs the child chain n times, index as value
    const ex = op.inTrigger('Execute'), n = op.inFloat('Num', 4);
    const next = op.outTrigger('Next'), idx = op.outNumber('Index');
    ex.onTriggered = () => { for (let i = 0; i < (n.get() | 0); i++) { idx.set(i); next.trigger(); } };
  },
  'Ops.Ours.Clear'(op) {
    const ex = op.inTrigger('Render'), next = op.outTrigger('Next');
    const r = op.inFloat('r', 0.07), g = op.inFloat('g', 0.07), b = op.inFloat('b', 0.1);
    ex.onTriggered = () => { op.patch.canvas.clear([r.get(), g.get(), b.get()]); next.trigger(); };
  },
  'Ops.Ours.Circle'(op) {                         // x, y in -1..1 like cables' GL ops, radius in px
    const ex = op.inTrigger('Render'), next = op.outTrigger('Next');
    const x = op.inFloat('x', 0), y = op.inFloat('y', 0), rad = op.inFloat('Radius', 10);
    const hue = op.inFloat('Hue', 0.6);
    ex.onTriggered = () => {
      const c = op.patch.canvas;
      c.circle((x.get() * 0.5 + 0.5) * c.w, (0.5 - y.get() * 0.5) * c.h, rad.get(), hsv(hue.get(), 0.65, 1));
      next.trigger();
    };
  },
  'Ops.Ours.Log'(op) {                            // records what reached it, for tests
    const ex = op.inTrigger('Execute'), v = op.inFloat('Value'), next = op.outTrigger('Next');
    ex.onTriggered = () => { op.patch.log.push(`${op.id}:${v.get()}`); next.trigger(); };
  },
  'Ops.Ours.Throw'(op) {
    const ex = op.inTrigger('Execute'), v = op.inFloat('Value');
    ex.onTriggered = () => { throw new Error('boom'); };
    v.onChange = () => { if (v.get() === 13) throw new Error('unlucky value'); };
  },
};

function hsv(h, s, v) {
  h = ((h % 1) + 1) % 1; const i = Math.floor(h * 6), f = h * 6 - i;
  const p = v * (1 - s), q = v * (1 - f * s), t = v * (1 - (1 - f) * s);
  return [[v, t, p], [q, v, p], [p, v, t], [p, q, v], [t, p, v], [v, p, q]][i % 6];
}

export class Canvas {
  constructor(w, h) { this.w = w; this.h = h; this.px = new Float32Array(w * h * 3); }
  clear(c) { for (let i = 0; i < this.w * this.h; i++) this.px.set(c, i * 3); }
  circle(cx, cy, r, c) {                         // 4x4 supersampled coverage, alpha 0.85
    for (let y = Math.max(0, Math.floor(cy - r - 1)); y <= Math.min(this.h - 1, Math.ceil(cy + r + 1)); y++)
      for (let x = Math.max(0, Math.floor(cx - r - 1)); x <= Math.min(this.w - 1, Math.ceil(cx + r + 1)); x++) {
        let cov = 0;
        for (let sy = 0; sy < 4; sy++) for (let sx = 0; sx < 4; sx++) {
          const dx = x + (sx + 0.5) / 4 - cx, dy = y + (sy + 0.5) / 4 - cy; if (dx * dx + dy * dy <= r * r) cov++;
        }
        const a = 0.85 * cov / 16, k = (y * this.w + x) * 3;
        for (let j = 0; j < 3; j++) this.px[k + j] = this.px[k + j] * (1 - a) + c[j] * a;
      }
  }
  bytes() { return Uint8Array.from(this.px, (v) => Math.max(0, Math.min(255, Math.round(v * 255)))); }
}

export class Patch {
  constructor(w = 240, h = 240) {
    Object.assign(this, { ops: [], triggerStack: [], maxDepth: 0, log: [], events: [], time: 0,
      frame: 0, fps: 30, canvas: new Canvas(w, h) });
  }
  emit(name, data) { this.events.push({ name, ...data }); }
  addOp(objName, id, values = {}) {
    if (!OPS[objName]) throw new Error(`unknown op ${objName}`);
    if (this.ops.some((o) => o.id === id)) throw new Error(`duplicate op id ${id}`);
    const op = new Op(this, objName, id); OPS[objName](op); this.ops.push(op);
    for (const [k, v] of Object.entries(values)) { const p = op.getPort(k, 'in'); p.formValue = v; p.set(v); }
    return op;
  }
  op(id) { const o = this.ops.find((q) => q.id === id); if (!o) throw new Error(`no op ${id}`); return o; }
  link(aId, aPort, bId, bPort) {
    const out = this.op(aId).getPort(aPort, 'out'), inp = this.op(bId).getPort(bPort, 'in');
    const trig = (p) => p.type === TYPE.FUNCTION;
    if (trig(out) !== trig(inp)) throw new Error(`cannot link ${aId}.${aPort} to ${bId}.${bPort}: trigger and value ports do not mix`);
    if (!trig(inp) && inp.links.length) throw new Error(`${bId}.${bPort} already has a link`);
    const l = { portOut: out, portIn: inp }; out.links.push(l); inp.links.push(l);
    if (!trig(out)) inp.set(out.get());
    return l;
  }
  unlink(aId, aPort, bId, bPort) {
    const out = this.op(aId).getPort(aPort, 'out'), inp = this.op(bId).getPort(bPort, 'in');
    out.links = out.links.filter((l) => l.portIn !== inp); inp.links = inp.links.filter((l) => l.portOut !== out);
    if (inp.type === TYPE.ARRAY || inp.type === TYPE.OBJECT) inp.set(null);
    else if (inp.type !== TYPE.FUNCTION) inp.set(inp.formValue);
  }
  renderFrame() {
    this.time = this.frame / this.fps;
    for (const o of this.ops) if (o.objName === 'Ops.Ours.MainLoop') { o.time.set(this.time); o.trig.trigger(); }
    this.frame++;
  }
  toJSON() {
    return { format: 'cables-style patch (our own JSON, not the cables.gl file format)', ops: this.ops.map((o) => ({
      objName: o.objName, id: o.id,
      values: Object.fromEntries(o.portsIn.filter((p) => p.type === TYPE.VALUE).map((p) => [p.name, p.formValue])),
      links: o.portsOut.flatMap((p) => p.links.map((l) => [p.name, l.portIn.op.id, l.portIn.name])) })) };
  }
  static fromJSON(doc, w, h) {
    const p = new Patch(w, h);
    for (const o of doc.ops) p.addOp(o.objName, o.id, o.values);
    for (const o of doc.ops) for (const [a, b, c] of o.links) p.link(o.id, a, b, c);
    return p;
  }
}

// ---- the demo patch: MainLoop -> Sequence -> Clear, Timer, Repeat(24) -> Circle ---------------
export function demoPatch(timerFirst = true) {
  const p = new Patch(240, 240);
  p.addOp('Ops.Ours.MainLoop', 'loop');
  p.addOp('Ops.Ours.Sequence', 'seq');
  p.addOp('Ops.Ours.Clear', 'clear');
  p.addOp('Ops.Ours.Timer', 'timer');
  p.addOp('Ops.Ours.Repeat', 'rep', { Num: 24 });
  p.addOp('Ops.Ours.Multiply', 'ang', { 'Number 2': (2 * Math.PI) / 24 });   // index -> angle
  p.addOp('Ops.Ours.Multiply', 'spin', { 'Number 2': 1.5 });                 // time -> phase
  p.addOp('Ops.Ours.Sin', 'sx'); p.addOp('Ops.Ours.Sin', 'sy');
  p.addOp('Ops.Ours.Multiply', 'rx', { 'Number 2': 0.7 }); p.addOp('Ops.Ours.Multiply', 'ry', { 'Number 2': 0.7 });
  p.addOp('Ops.Ours.Multiply', 'hue', { 'Number 2': 1 / 24 });
  p.addOp('Ops.Ours.Circle', 'dot', { Radius: 9 });
  p.link('loop', 'Trigger', 'seq', 'Execute');
  p.link('seq', 'Trigger 0', 'clear', 'Render');
  p.link('seq', timerFirst ? 'Trigger 1' : 'Trigger 3', 'timer', 'Update');
  p.link('seq', 'Trigger 2', 'rep', 'Execute');
  p.link('rep', 'Next', 'dot', 'Render');
  p.link('rep', 'Index', 'ang', 'Number 1');
  p.link('rep', 'Index', 'hue', 'Number 1');
  p.link('timer', 'Time', 'spin', 'Number 1');
  // angle + phase: sin(angle+phase) for y, and sin(angle+phase+pi/2) for x, via two adders
  p.addOp('Ops.Ours.Sum', 'phy'); p.addOp('Ops.Ours.Sum', 'phx', { 'Number 2': Math.PI / 2 });
  p.link('ang', 'Result', 'phy', 'Number 1'); p.link('spin', 'Result', 'phy', 'Number 2');
  p.link('phy', 'Result', 'phx', 'Number 1');
  p.link('phy', 'Result', 'sy', 'Value'); p.link('phx', 'Result', 'sx', 'Value');
  p.link('sx', 'Result', 'rx', 'Number 1'); p.link('sy', 'Result', 'ry', 'Number 1');
  p.link('rx', 'Result', 'dot', 'x'); p.link('ry', 'Result', 'dot', 'y'); p.link('hue', 'Result', 'dot', 'Hue');
  return p;
}
OPS['Ops.Ours.Sum'] = (op) => {
  const a = op.inFloat('Number 1', 0), b = op.inFloat('Number 2', 0), r = op.outNumber('Result');
  a.onChange = b.onChange = () => r.set(a.get() + b.get());
  r.value = a.get() + b.get();
};

// ---- PNG writer (zlib from Node, CRC32 here) -------------------------------------------------
const CRC = Array.from({ length: 256 }, (_, n) => { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; return c >>> 0; });
function crc32(buf) { let c = 0xffffffff; for (const b of buf) c = CRC[(c ^ b) & 255] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; }
export function png(w, h, rgb) {
  const chunk = (t, d) => { const len = Buffer.alloc(4); len.writeUInt32BE(d.length); const td = Buffer.concat([Buffer.from(t), d]); const c = Buffer.alloc(4); c.writeUInt32BE(crc32(td)); return Buffer.concat([len, td, c]); };
  const ihdr = Buffer.alloc(13); ihdr.writeUInt32BE(w, 0); ihdr.writeUInt32BE(h, 4); ihdr[8] = 8; ihdr[9] = 2;
  const raw = Buffer.alloc((w * 3 + 1) * h);
  for (let y = 0; y < h; y++) Buffer.from(rgb.buffer, rgb.byteOffset + y * w * 3, w * 3).copy(raw, y * (w * 3 + 1) + 1);
  return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk('IHDR', ihdr), chunk('IDAT', zlib.deflateSync(raw, { level: 9 })), chunk('IEND', Buffer.alloc(0))]);
}

// renders frames [0, 10, 20, 30] side by side
export function strip(p, frames = [0, 10, 20, 30]) {
  const { w, h } = p.canvas, out = new Uint8Array(w * frames.length * h * 3);
  let f = 0;
  for (const want of frames) {
    while (p.frame <= want) p.renderFrame();
    const b = p.canvas.bytes();
    for (let y = 0; y < h; y++) out.set(b.subarray(y * w * 3, (y + 1) * w * 3), (y * w * frames.length + f * w) * 3);
    f++;
  }
  return { w: w * frames.length, h, rgb: out };
}

// ---- self-test ------------------------------------------------------------------------------
export function selftest() {
  const results = []; const ok = (name, cond, info = '') => results.push({ name, pass: !!cond, info });

  { // 1 depth first, link insertion order: fan-out A then B, A has a child C -> A, C, B
    const p = new Patch(); p.addOp('Ops.Ours.MainLoop', 'm');
    for (const id of ['A', 'B', 'C']) p.addOp('Ops.Ours.Log', id, { Value: 0 });
    p.link('m', 'Trigger', 'A', 'Execute'); p.link('m', 'Trigger', 'B', 'Execute'); p.link('A', 'Next', 'C', 'Execute');
    p.renderFrame(); ok('trigger fan-out runs depth first in link order', p.log.join() === 'A:0,C:0,B:0', p.log.join());
    p.unlink('m', 'Trigger', 'A', 'Execute'); p.link('m', 'Trigger', 'A', 'Execute'); p.log = [];
    p.renderFrame(); ok('relinking moves a link to the end of the order', p.log.join() === 'B:0,A:0,C:0', p.log.join());
    ok('trigger stack depth equals chain depth', p.maxDepth === 2, `max depth ${p.maxDepth}`);
  }
  { // 2 value equality: same number twice fires once, changeAlways twice, arrays every time
    const p = new Patch(); const op = p.addOp('Ops.Ours.Sin', 's'); const port = op.getPort('Value', 'in');
    let n = 0; const orig = port.onChange; port.onChange = (...a) => { n++; orig(...a); };
    port.set(1); port.set(1); const plain = n; port.changeAlways = true; port.set(1); port.set(1);
    const al = p.addOp('Ops.Ours.ArrayLength', 'al'); const ap = al.getPort('Array', 'in'); let m = 0;
    const o2 = ap.onChange; ap.onChange = (...a) => { m++; o2(...a); }; const arr = [1, 2, 3]; ap.set(arr); ap.set(arr);
    ok('equal values are dropped, changeAlways and arrays fire every set', plain === 1 && n === 3 && m === 2, `plain ${plain}, changeAlways total ${n}, array ${m}`);
    port.set(undefined); ok('undefined becomes null', port.get() === null);
  }
  { // 3 output pushes, input does not; unlink restores form value / null
    const p = new Patch(); p.addOp('Ops.Ours.Multiply', 'a', { 'Number 1': 3, 'Number 2': 4 });
    p.addOp('Ops.Ours.Multiply', 'b', { 'Number 1': 5, 'Number 2': 2 });
    p.link('a', 'Result', 'b', 'Number 1'); const linked = p.op('b').getPort('Result', 'out').get();
    p.unlink('a', 'Result', 'b', 'Number 1'); const restored = p.op('b').getPort('Result', 'out').get();
    p.addOp('Ops.Ours.ArrayRange', 'r', { Length: 5 }); p.addOp('Ops.Ours.ArrayLength', 'l');
    p.link('r', 'Array', 'l', 'Array'); const len = p.op('l').getPort('Length', 'out').get();
    p.unlink('r', 'Array', 'l', 'Array');
    ok('output set reaches linked input, unlink restores the typed value', linked === 24 && restored === 10, `linked ${linked}, after unlink ${restored}`);
    ok('unlinking an array input sets it to null', len === 5 && p.op('l').getPort('Array', 'in').get() === null && p.op('l').getPort('Length', 'out').get() === 0);
  }
  { // 4 exceptions: onChange crash marks the port; triggered crash disables only that op
    const p = new Patch(); p.addOp('Ops.Ours.MainLoop', 'm'); p.addOp('Ops.Ours.Throw', 't');
    p.addOp('Ops.Ours.Log', 'after', { Value: 7 });
    p.link('m', 'Trigger', 't', 'Execute'); p.link('m', 'Trigger', 'after', 'Execute');
    p.renderFrame(); p.renderFrame();
    ok('a throwing op is disabled, later links still run', !p.op('t').enabled && p.log.join() === 'after:7,after:7' && p.events.filter((e) => e.op === 't').length === 1, p.log.join());
    const q = new Patch(); const th = q.addOp('Ops.Ours.Throw', 'x'); const vp = th.getPort('Value', 'in');
    vp.set(13); vp.set(14);
    ok('onChange exception marks the port crashed, later sets do nothing', vp.crashed && vp.get() === 13 && q.events.length === 1, `value ${vp.get()}`);
  }
  { // 5 type rules
    const p = new Patch(); p.addOp('Ops.Ours.MainLoop', 'm'); p.addOp('Ops.Ours.Sin', 's');
    let msg = ''; try { p.link('m', 'Trigger', 's', 'Value'); } catch (e) { msg = e.message; }
    ok('trigger output cannot link to a value input', /do not mix/.test(msg), msg);
  }
  { // 6 trigger order decides frame lag: Timer after the draw -> circles show last frame's time
    const a = demoPatch(true), b = demoPatch(false);
    for (let i = 0; i < 5; i++) { a.renderFrame(); b.renderFrame(); }
    const ta = a.op('spin').getPort('Number 1', 'in').get(), tb = b.op('spin').getPort('Number 1', 'in').get();
    const c = demoPatch(true); for (let i = 0; i < 4; i++) c.renderFrame();
    const same = Buffer.compare(Buffer.from(b.canvas.bytes()), Buffer.from(c.canvas.bytes())) === 0;
    ok('Timer after the draw lags one frame (frame 4 image equals the timer-first frame 3)', same && ta === tb, `both timers read ${ta.toFixed(4)} s after frame 4, timer-last image equals frame 3: ${same}`);
  }
  { // 7 the ring: 24 circles at radius 0.7 drawn per frame, colours by index
    const p = demoPatch(); p.renderFrame(); const px = p.canvas.bytes(); const { w } = p.canvas;
    let hits = 0;
    for (let i = 0; i < 24; i++) {
      const ang = (i * 2 * Math.PI) / 24; const x = Math.round((Math.sin(ang + Math.PI / 2) * 0.7 * 0.5 + 0.5) * w);
      const y = Math.round((0.5 - Math.sin(ang) * 0.7 * 0.5) * p.canvas.h); const k = (y * w + x) * 3;
      if (px[k] + px[k + 1] + px[k + 2] > 300) hits++;
    }
    const mid = ((p.canvas.h / 2) * w + w / 2) * 3, dark = px[mid] + px[mid + 1] + px[mid + 2] < 100;
    ok('24 circles land where sin/cos of the index puts them at frame 0', hits === 24 && dark, `${hits}/24 centres lit, ring centre dark: ${dark}`);
  }
  { // 8 save/load round trip is byte-identical
    const a = demoPatch(); const doc = JSON.parse(JSON.stringify(a.toJSON())); const b = Patch.fromJSON(doc, 240, 240);
    const sa = strip(a), sb = strip(b);
    ok('JSON save/load renders the same bytes', Buffer.compare(Buffer.from(sa.rgb), Buffer.from(sb.rgb)) === 0, `${doc.ops.length} ops`);
  }
  return results;
}

// ---- CLI ------------------------------------------------------------------------------------
if (import.meta.url === `file://${process.argv[1]}`) {
  const arg = (k) => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] : null; };
  let failed = 0;
  if (process.argv.includes('--selftest')) {
    for (const r of selftest()) { console.log(`${r.pass ? 'PASS' : 'FAIL'} ${r.name}${r.info ? ` (${r.info})` : ''}`); if (!r.pass) failed++; }
    console.log(failed ? `${failed} check(s) failed` : 'all checks passed');
  }
  if (arg('--save')) fs.writeFileSync(arg('--save'), JSON.stringify(demoPatch().toJSON(), null, 1));
  if (arg('--out')) {
    const p = arg('--load') ? Patch.fromJSON(JSON.parse(fs.readFileSync(arg('--load'), 'utf8')), 240, 240) : demoPatch();
    const s = strip(p); fs.writeFileSync(arg('--out'), png(s.w, s.h, s.rgb)); console.log(`wrote ${arg('--out')} ${s.w}x${s.h}`);
  }
  process.exit(failed ? 1 : 0);
}
