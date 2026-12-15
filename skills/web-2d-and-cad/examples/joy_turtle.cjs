// JOY.JS-style "programs without typing", headless. JOY.JS (Nicky Case, https://ncase.me/joy/, CC0)
// builds programs from *actors*: typed fields (number with min/max, choose with options, color) and an
// `actions` list the user edits by clicking; modules register action types; `onupdate` re-runs the
// program on every edit; hovering a step number previews the program up to that step; the program's
// data lives in the URL. This file is our own small engine on that model (none of Joy's code), so a
// program can be validated, run, previewed step by step and round-tripped through a URL here.
// Usage: node joy_turtle.cjs --out joy.png [--url '#joy=...'] | --selftest
const path = require('node:path');
const fs = require('node:fs');
const zlib = require('node:zlib');
const req = require('node:module').createRequire(path.join(__dirname, '../scripts/package.json'));
const { createCanvas } = req('@napi-rs/canvas');

// ---- actor types: validate a field value against its declaration -------------------------------
const FIELD = {
  number(decl, v) {
    if (typeof v !== 'number' || !Number.isFinite(v)) throw new Error(`${decl.name}: not a number`);
    return Math.min(decl.max ?? Infinity, Math.max(decl.min ?? -Infinity, v));
  },
  choose(decl, v) {
    if (!decl.options.includes(v)) throw new Error(`${decl.name}: ${v} not in ${decl.options}`);
    return v;
  },
  color(decl, v) {                                   // [hue 0..360, saturation 0..1, value 0..1]
    if (!Array.isArray(v) || v.length !== 3) throw new Error(`${decl.name}: color needs [h, s, v]`);
    return [((v[0] % 360) + 360) % 360, Math.min(1, Math.max(0, v[1])), Math.min(1, Math.max(0, v[2]))];
  },
};

// ---- modules: action types with their fields and what they do --------------------------------
const ACTIONS = {};
const module_ = (name, defs) => Object.entries(defs).forEach(([k, d]) => (ACTIONS[`${name}/${k}`] = d));

module_('turtle', {
  forward: { fields: { steps: { type: 'number', min: -400, max: 400 } },
    act: (t, f) => t.forward(f.steps) },
  turn: { fields: { angle: { type: 'number', min: -360, max: 360 } }, act: (t, f) => (t.heading += f.angle) },
  color: { fields: { color: { type: 'color' } }, act: (t, f) => (t.color = f.color) },
  width: { fields: { px: { type: 'number', min: 0.5, max: 20 } }, act: (t, f) => (t.width = f.px) },
  pen: { fields: { state: { type: 'choose', options: ['up', 'down'] } }, act: (t, f) => (t.down = f.state === 'down') },
});
module_('instructions', {
  repeat: { fields: { count: { type: 'number', min: 0, max: 360 }, actions: { type: 'actions' } },
    act: (t, f, run) => { for (let i = 0; i < f.count; i++) run(f.actions); } },
  comment: { fields: { text: { type: 'string' } }, act: () => {} },
});
module_('math', {
  grow: { fields: { by: { type: 'number', min: -50, max: 50 } }, act: (t, f) => (t.scale += f.by / 100) },
});

function validate(list, where = 'program') {
  if (!Array.isArray(list)) throw new Error(`${where}: actions must be a list`);
  return list.map((a, i) => {
    const def = ACTIONS[a.type];
    if (!def) throw new Error(`${where}[${i}]: unknown action ${a.type}`);
    const out = { type: a.type };
    for (const [k, decl] of Object.entries(def.fields)) {
      if (!(k in a)) throw new Error(`${where}[${i}] ${a.type}: missing ${k}`);
      out[k] = decl.type === 'actions' ? validate(a[k], `${where}[${i}].${k}`)
        : decl.type === 'string' ? String(a[k]) : FIELD[decl.type]({ name: k, ...decl }, a[k]);
    }
    return out;
  });
}

// ---- the target: a turtle that records segments ----------------------------------------------
function makeTurtle() {
  return {
    x: 0, y: 0, heading: 0, color: [40, 0.8, 0.95], width: 2, down: true, scale: 1, segments: [],
    forward(n) {
      const r = (this.heading * Math.PI) / 180, d = n * this.scale;
      const nx = this.x + Math.cos(r) * d, ny = this.y + Math.sin(r) * d;
      if (this.down) this.segments.push({ x0: this.x, y0: this.y, x1: nx, y1: ny, color: this.color, width: this.width });
      this.x = nx; this.y = ny;
    },
  };
}

// Run the program; `limit` = stop after that many executed actions (the hover preview).
function run(program, limit = Infinity) {
  const t = makeTurtle();
  let n = 0;
  const exec = (list) => {
    for (const a of list) {
      if (n >= limit) return;
      n++;
      ACTIONS[a.type].act(t, a, exec);
    }
  };
  exec(validate(program));
  t.executed = n;
  return t;
}

// ---- URL saving: data -> JSON -> deflate -> base64url in the hash -----------------------------
const toURL = (program) => '#joy=' + zlib.deflateRawSync(JSON.stringify(program), { level: 9 }).toString('base64url');
const fromURL = (hash) => {
  const m = /#joy=([A-Za-z0-9_-]+)$/.exec(hash);
  if (!m) throw new Error('no #joy= data in URL');
  return JSON.parse(zlib.inflateRawSync(Buffer.from(m[1], 'base64url')).toString());
};

// ---- drawing ------------------------------------------------------------------------------------
const hsv = ([h, s, v]) => {
  const f = (k) => { const x = (k + h / 60) % 6; return v - v * s * Math.max(0, Math.min(x, 4 - x, 1)); };
  return `rgb(${Math.round(f(5) * 255)},${Math.round(f(3) * 255)},${Math.round(f(1) * 255)})`;
};
function draw(ctx, t, x0, y0, size, label) {
  ctx.fillStyle = '#14161c'; ctx.fillRect(x0, y0, size, size);
  ctx.save(); ctx.beginPath(); ctx.rect(x0, y0, size, size); ctx.clip();
  ctx.lineCap = 'round';
  for (const s of t.segments) {
    ctx.strokeStyle = hsv(s.color); ctx.lineWidth = s.width;
    ctx.beginPath(); ctx.moveTo(x0 + size / 2 + s.x0, y0 + size / 2 + s.y0);
    ctx.lineTo(x0 + size / 2 + s.x1, y0 + size / 2 + s.y1); ctx.stroke();
  }
  ctx.restore();
  ctx.fillStyle = '#c8ccd6'; ctx.font = '14px sans-serif'; ctx.fillText(label, x0 + 10, y0 + 22);
}

// The example program: what a user would build by clicking (comment, repeat, turn, colour...).
const PROGRAM = [
  { type: 'instructions/comment', text: 'a flower of squares' },
  { type: 'turtle/width', px: 1.5 },
  { type: 'instructions/repeat', count: 36, actions: [
    { type: 'turtle/color', color: [190, 0.7, 0.95] },
    { type: 'instructions/repeat', count: 4, actions: [
      { type: 'turtle/forward', steps: 95 },
      { type: 'turtle/turn', angle: 90 },
    ] },
    { type: 'turtle/turn', angle: 10 },
  ] },
  { type: 'turtle/pen', state: 'up' },
  { type: 'turtle/forward', steps: -20 },
  { type: 'turtle/pen', state: 'down' },
  { type: 'turtle/color', color: [30, 0.85, 1] },
  { type: 'turtle/width', px: 2.5 },
  { type: 'instructions/repeat', count: 120, actions: [
    { type: 'turtle/forward', steps: 4 },
    { type: 'turtle/turn', angle: 7 },
    { type: 'math/grow', by: 1.2 },
  ] },
];

function selftest() {
  let ok = true;
  const check = (name, cond, info = '') => { ok &&= !!cond; console.log(`${cond ? 'ok  ' : 'FAIL'} ${name} ${info}`); };
  const sq = run([{ type: 'instructions/repeat', count: 4, actions: [{ type: 'turtle/forward', steps: 50 }, { type: 'turtle/turn', angle: 90 }] }]);
  check('square closes (back at start, heading 360)', Math.hypot(sq.x, sq.y) < 1e-9 && sq.heading === 360, `(${sq.segments.length} segments)`);
  const t = run(PROGRAM);
  check('flower: 36 x 4 + 120 segments', t.segments.length === 264, `(${t.segments.length})`);
  const up = run([{ type: 'turtle/pen', state: 'up' }, { type: 'turtle/forward', steps: 30 }]);
  check('pen up moves without drawing', up.segments.length === 0 && Math.abs(up.x - 30) < 1e-9);
  check('executed action count', t.executed === 2 + 1 + 36 * (1 + 1 + 8 + 1) + 5 + 1 + 120 * 3, `(${t.executed})`);
  const p10 = run(PROGRAM, 10);
  check('preview stops after 10 actions', p10.executed === 10 && p10.segments.length === 3, `(${p10.segments.length} segments)`);
  const url = toURL(PROGRAM);
  check('URL round trip gives the same program', JSON.stringify(fromURL('https://example.invalid/joy/' + url)) === JSON.stringify(PROGRAM), `(${url.length} chars)`);
  check('URL is short enough to share (< 2000 chars)', url.length < 2000);
  const big = run([{ type: 'turtle/forward', steps: 9999 }]);
  check('number actor clamps to max', Math.abs(big.x - 400) < 1e-9);
  const bad = [
    [[{ type: 'turtle/jump' }], 'unknown action'],
    [[{ type: 'turtle/pen', state: 'sideways' }], 'choose outside its options'],
    [[{ type: 'turtle/forward' }], 'missing field'],
    [[{ type: 'turtle/forward', steps: 'ten' }], 'number field with text'],
  ];
  for (const [prog, why] of bad) {
    let msg = ''; try { run(prog); } catch (e) { msg = e.message; }
    check(`refuses ${why}`, msg !== '', `(${msg})`);
  }
  let threw = false; try { fromURL('#nothing'); } catch { threw = true; }
  check('refuses a URL without program data', threw);
  const a = render(PROGRAM, 300).toBuffer('image/png'), b = render(fromURL(toURL(PROGRAM)), 300).toBuffer('image/png');
  check('same pixels after URL round trip', a.equals(b));
  console.log(ok ? 'SELFTEST PASSED' : 'SELFTEST FAILED');
  return ok;
}

// A strip: hover previews after 12, 60 and 250 actions, then the whole program.
function render(program, size) {
  const total = run(program).executed;
  const stops = [12, 60, 250, total];
  const c = createCanvas(stops.length * (size + 12) + 12, size + 24);
  const ctx = c.getContext('2d'); ctx.fillStyle = '#0b0c10'; ctx.fillRect(0, 0, c.width, c.height);
  stops.forEach((k, i) => draw(ctx, run(program, k), 12 + i * (size + 12), 12, size,
    k === total ? `all ${total} steps` : `preview: step ${k}`));
  return c;
}

const argv = process.argv.slice(2);
const arg = (k, d) => (argv.includes(k) ? argv[argv.indexOf(k) + 1] : d);
if (argv.includes('--selftest')) process.exit(selftest() ? 0 : 1);
const program = argv.includes('--url') ? fromURL(arg('--url')) : PROGRAM;
const out = arg('--out', 'joy_turtle.png');
fs.writeFileSync(out, render(program, Number(arg('--size', 320))).toBuffer('image/png'));
console.log(`joy turtle: ${run(program).segments.length} segments, share as ${toURL(program).length}-char URL hash -> ${out}`);
