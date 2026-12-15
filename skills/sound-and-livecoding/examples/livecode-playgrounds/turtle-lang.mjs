// A Shelly-style turtle language: Logo-like drawing with expressions, named functions, loops,
// conditionals and recursion, run as you type. Written for this repo after reading SoftwareMill's
// "Shelly under the hood" write-up (Shelly's own source is not public). The syntax below is OURS,
// not Shelly's. What it keeps from that design:
//   * the parse tree is translated to a separate runnable form, and the runner is TRAMPOLINED:
//     every step returns a thunk to a driver loop, so deep recursion and long loops never grow the
//     JS call stack (Shelly does this so loops don't overflow the browser stack)
//   * re-running on every keystroke, keeping the last drawing that ran
// Syntax:
//   forward n | back n | left deg | right deg | penup | pendown | home | goto x, y
//   pen <colour> | width n | fill <colour> ... end
//   repeat n ... end | if cond ... [else ...] end | let x = expr | x = expr
//   def name(a, b) ... end | name(args) | return [expr]       // comments start with #
import { Image } from './raster.mjs';

export class BudgetExceeded extends Error {}
const COLOURS = { black: [0, 0, 0], white: [255, 255, 255], red: [220, 50, 47], orange: [255, 140, 0], gold: [230, 180, 20], yellow: [240, 220, 40],
  green: [60, 160, 70], teal: [0, 128, 128], blue: [40, 90, 210], navy: [20, 30, 110], purple: [120, 60, 170], pink: [240, 120, 170],
  coral: [255, 127, 80], brown: [130, 80, 40], gray: [128, 128, 128] };
const COMMANDS = new Set(['forward', 'back', 'left', 'right', 'penup', 'pendown', 'home', 'goto', 'pen', 'width']);

function tokenize(src) {
  const toks = []; const lines = src.split('\n');
  lines.forEach((raw, k) => {
    const line = raw.replace(/#.*/, ''); let i = 0; const row = [];
    while (i < line.length) {
      const c = line[i]; let m;
      if (/\s/.test(c)) { i++; continue; }
      if ((m = /^[0-9]+(\.[0-9]+)?/.exec(line.slice(i)))) { row.push({ t: 'num', v: Number(m[0]) }); i += m[0].length; continue; }
      if ((m = /^[a-zA-Z_][a-zA-Z0-9_]*/.exec(line.slice(i)))) { row.push({ t: 'id', v: m[0] }); i += m[0].length; continue; }
      const two = line.slice(i, i + 2);
      if (['==', '!=', '<=', '>='].includes(two)) { row.push({ t: 'op', v: two }); i += 2; continue; }
      if ('+-*/%()<>=,'.includes(c)) { row.push({ t: 'op', v: c }); i++; continue; }
      throw new SyntaxError(`line ${k + 1}: unexpected ${JSON.stringify(c)}`);
    }
    if (row.length) toks.push({ no: k + 1, row });
  });
  return toks;
}

export function parse(src) {
  const lines = tokenize(src); let li = 0, row, p;
  const err = (m) => { throw new SyntaxError(`line ${lines[li]?.no ?? 'end'}: ${m}`); };
  const peek = () => row[p]; const isOp = (v) => peek()?.t === 'op' && peek().v === v;
  const eat = (v) => { if (!isOp(v)) err(`expected '${v}'`); p++; };
  const endLine = () => { if (p < row.length) err(`unexpected '${peek().v}'`); li++; };
  function body(stopAt) {
    const out = [];
    while (true) {
      if (li >= lines.length) err(`missing 'end'`);
      row = lines[li].row; p = 0;
      if (row[0].t === 'id' && stopAt.includes(row[0].v)) return out;
      out.push(stmt());
    }
  }
  function stmt() {
    const t = peek(), no = lines[li].no;
    if (t.t !== 'id') err('expected a command');
    const w = t.v; p++;
    let s;
    if (w === 'repeat') { const n = expr(); endLine(); s = { k: 'repeat', n, body: body(['end']) }; p = 1; endLine(); return { ...s, no }; }
    if (w === 'if') {
      const c = expr(); endLine(); const yes = body(['else', 'end']); let no2 = [];
      if (row[0].v === 'else') { p = 1; endLine(); no2 = body(['end']); }
      p = 1; endLine(); return { k: 'if', c, yes, no: no2, no_: no };
    }
    if (w === 'def') {
      if (peek()?.t !== 'id') err('expected a function name'); const name = peek().v; p++; eat('(');
      const params = []; while (peek()?.t === 'id') { params.push(peek().v); p++; if (isOp(',')) p++; else break; }
      eat(')'); endLine(); const b = body(['end']); p = 1; endLine(); return { k: 'def', name, params, body: b };
    }
    if (w === 'fill') { const c = colour(); endLine(); const b = body(['end']); p = 1; endLine(); return { k: 'fill', c, body: b }; }
    if (w === 'return') { const v = p < row.length ? expr() : null; endLine(); return { k: 'return', v }; }
    if (w === 'let' || (peek() && isOp('='))) {
      if (w === 'let') { if (peek()?.t !== 'id') err('expected a name'); }
      const name = w === 'let' ? row[p++].v : w; eat('='); const v = expr(); endLine(); return { k: 'set', name, v };
    }
    if (w === 'pen') { const c = colour(); endLine(); return { k: 'pen', c }; }
    if (COMMANDS.has(w)) {
      const args = []; if (p < row.length) { args.push(expr()); while (isOp(',')) { p++; args.push(expr()); } }
      endLine(); return { k: 'cmd', w, args, no };
    }
    if (isOp('(')) { p--; const e = expr(); endLine(); return { k: 'expr', e }; }
    err(`unknown command '${w}'`);
  }
  function colour() { const t = peek(); if (t?.t !== 'id' || !COLOURS[t.v]) err('expected a colour name'); p++; return COLOURS[t.v]; }
  const levels = [['==', '!=', '<', '>', '<=', '>='], ['+', '-'], ['*', '/', '%']];
  function expr(l = 0) {
    if (l === levels.length) return unary();
    let a = expr(l + 1);
    while (peek()?.t === 'op' && levels[l].includes(peek().v)) { const op = peek().v; p++; a = { k: 'bin', op, a, b: expr(l + 1) }; }
    return a;
  }
  function unary() {
    if (isOp('-')) { p++; return { k: 'neg', a: unary() }; }
    const t = peek(); if (!t) err('unexpected end of line');
    if (t.t === 'num') { p++; return { k: 'num', v: t.v }; }
    if (isOp('(')) { p++; const e = expr(); eat(')'); return e; }
    if (t.t === 'id') {
      p++;
      if (isOp('(')) { p++; const args = []; if (!isOp(')')) { args.push(expr()); while (isOp(',')) { p++; args.push(expr()); } } eat(')'); return { k: 'call', name: t.v, args }; }
      return { k: 'var', name: t.v };
    }
    err(`unexpected '${t.v}'`);
  }
  const prog = []; while (li < lines.length) { row = lines[li].row; p = 0; if (row[0].v === 'end' || row[0].v === 'else') err(`unexpected '${row[0].v}'`); prog.push(stmt()); }
  return prog;
}

// ---------- turtle ----------
function newTurtle() { return { x: 0, y: 0, h: 0, down: true, col: COLOURS.black, w: 2, segs: [], fills: [], poly: null, moves: 0 }; }
function command(T, w, a) {
  const move = (d) => {
    const nx = T.x + d * Math.sin(T.h * Math.PI / 180), ny = T.y + d * Math.cos(T.h * Math.PI / 180);
    if (T.down) T.segs.push([T.x, T.y, nx, ny, T.col, T.w]);
    T.x = nx; T.y = ny; T.moves++; if (T.poly) T.poly.push([nx, ny]);
  };
  switch (w) {
    case 'forward': return move(a[0]); case 'back': return move(-a[0]);
    case 'left': T.h -= a[0]; return; case 'right': T.h += a[0]; return;
    case 'penup': T.down = false; return; case 'pendown': T.down = true; return;
    case 'width': T.w = a[0]; return;
    case 'home': T.x = 0; T.y = 0; T.h = 0; return;
    case 'goto': if (T.down) T.segs.push([T.x, T.y, a[0], a[1], T.col, T.w]); T.x = a[0]; T.y = a[1]; if (T.poly) T.poly.push([T.x, T.y]); return;
  }
}
const MATH = { sin: (d) => Math.sin(d * Math.PI / 180), cos: (d) => Math.cos(d * Math.PI / 180), abs: Math.abs, sqrt: Math.sqrt, floor: Math.floor, min: Math.min, max: Math.max };
const binop = (op, a, b) => { switch (op) { case '+': return a + b; case '-': return a - b; case '*': return a * b; case '/': return a / b; case '%': return a % b;
  case '==': return a === b; case '!=': return a !== b; case '<': return a < b; case '>': return a > b; case '<=': return a <= b; case '>=': return a >= b; } };
const lookup = (env, n) => { for (let e = env; e; e = e.parent) if (n in e.vars) return e.vars[n]; throw new ReferenceError(`not defined: ${n}`); };
const assign = (env, n, v) => { for (let e = env; e; e = e.parent) if (n in e.vars) { e.vars[n] = v; return; } env.vars[n] = v; };

// ---------- trampolined runner: every step returns a thunk; nothing here recurses on the JS stack ----------
export function runTrampolined(prog, { budget = 2e6 } = {}) {
  const T = newTurtle(), fns = {}, global = { vars: {}, parent: null };
  const DONE = { done: true };
  const ev = (e, env, k) => () => {
    switch (e.k) {
      case 'num': return k(e.v);
      case 'var': return k(lookup(env, e.name));
      case 'neg': return ev(e.a, env, (v) => () => k(-v));
      case 'bin': return ev(e.a, env, (a) => ev(e.b, env, (b) => () => k(binop(e.op, a, b))));
      case 'call': return evList(e.args, env, (vals) => () => call(e.name, vals, k));
    }
  };
  const evList = (list, env, k, i = 0, acc = []) => i === list.length ? () => k(acc) : ev(list[i], env, (v) => evList(list, env, k, i + 1, [...acc, v]));
  const call = (name, vals, k) => {
    if (MATH[name]) return k(MATH[name](...vals));
    const f = fns[name]; if (!f) throw new ReferenceError(`no function ${name}`);
    const env = { vars: Object.fromEntries(f.params.map((q, i) => [q, vals[i]])), parent: global };
    return block(f.body, 0, env, () => () => k(undefined), (v) => () => k(v));
  };
  const block = (list, i, env, k, ret) => () => i === list.length ? k() : exec(list[i], env, () => block(list, i + 1, env, k, ret), ret);
  const exec = (s, env, k, ret) => () => {
    switch (s.k) {
      case 'cmd': return evList(s.args, env, (a) => () => { command(T, s.w, a); return k(); });
      case 'pen': T.col = s.c; return k();
      case 'set': return ev(s.v, env, (v) => () => { assign(env, s.name, v); return k(); });
      case 'def': fns[s.name] = s; return k();
      case 'expr': return ev(s.e, env, () => k);
      case 'return': return s.v ? ev(s.v, env, (v) => () => ret(v)) : ret(undefined);
      case 'if': return ev(s.c, env, (c) => block(c ? s.yes : s.no, 0, env, k, ret));
      case 'repeat': return ev(s.n, env, (n) => { const loop = (j) => () => j >= n ? k() : block(s.body, 0, env, () => loop(j + 1), ret); return loop(0); });
      case 'fill': { const outer = T.poly; T.poly = [[T.x, T.y]];
        return block(s.body, 0, env, () => () => { T.fills.push([T.poly, s.c]); T.poly = outer; return k(); }, ret); }
    }
  };
  let t = block(prog, 0, global, () => DONE, () => DONE), steps = 0;
  while (typeof t === 'function') { if (++steps > budget) throw new BudgetExceeded(`gave up after ${budget} steps`); t = t(); }
  T.steps = steps; return T;
}

// ---------- naive runner (direct recursion), kept only as the negative control ----------
export function runNaive(prog) {
  const T = newTurtle(), fns = {}, global = { vars: {}, parent: null };
  class Ret { constructor(v) { this.v = v; } }
  const ev = (e, env) => { switch (e.k) {
    case 'num': return e.v; case 'var': return lookup(env, e.name); case 'neg': return -ev(e.a, env);
    case 'bin': return binop(e.op, ev(e.a, env), ev(e.b, env));
    case 'call': { const vals = e.args.map(a => ev(a, env)); if (MATH[e.name]) return MATH[e.name](...vals);
      const f = fns[e.name]; const fe = { vars: Object.fromEntries(f.params.map((q, i) => [q, vals[i]])), parent: global };
      try { run(f.body, fe); } catch (r) { if (r instanceof Ret) return r.v; throw r; } return undefined; } } };
  const run = (list, env) => { for (const s of list) switch (s.k) {
    case 'cmd': command(T, s.w, s.args.map(a => ev(a, env))); break; case 'pen': T.col = s.c; break;
    case 'set': assign(env, s.name, ev(s.v, env)); break; case 'def': fns[s.name] = s; break; case 'expr': ev(s.e, env); break;
    case 'return': throw new Ret(s.v ? ev(s.v, env) : undefined);
    case 'if': run(ev(s.c, env) ? s.yes : s.no, env); break;
    case 'repeat': { const n = ev(s.n, env); for (let j = 0; j < n; j++) run(s.body, env); break; }
    case 'fill': { const outer = T.poly; T.poly = [[T.x, T.y]]; run(s.body, env); T.fills.push([T.poly, s.c]); T.poly = outer; break; } } };
  run(prog, global); return T;
}

// ---------- drawing ----------
export function draw(T, W = 360, H = 360, bg = [250, 247, 240]) {
  const img = new Image(W, H, bg);
  const xs = [], ys = []; for (const s of T.segs) { xs.push(s[0], s[2]); ys.push(s[1], s[3]); } for (const [pts] of T.fills) for (const q of pts) { xs.push(q[0]); ys.push(q[1]); }
  if (!xs.length) return img;
  const minx = Math.min(...xs), maxx = Math.max(...xs), miny = Math.min(...ys), maxy = Math.max(...ys);
  const sc = Math.min((W - 24) / Math.max(1e-9, maxx - minx), (H - 24) / Math.max(1e-9, maxy - miny));
  const X = (x) => W / 2 + (x - (minx + maxx) / 2) * sc, Y = (y) => H / 2 - (y - (miny + maxy) / 2) * sc;
  for (const [pts, c] of T.fills) img.polygon(pts.map(([x, y]) => [X(x), Y(y)]), c);
  for (const [x0, y0, x1, y1, c, w] of T.segs) img.line(X(x0), Y(y0), X(x1), Y(y1), w, c);
  return img;
}

// re-run on every edit; a broken or runaway edit keeps the last drawing that ran
export class TurtleLive {
  constructor(budget = 2e5) { this.budget = budget; this.good = null; this.errors = 0; this.timeouts = 0; }
  edit(src) {
    try { const T = runTrampolined(parse(src), { budget: this.budget }); this.good = T; return { T, live: true }; }
    catch (e) {
      if (e instanceof BudgetExceeded) this.timeouts++;
      else if (e instanceof SyntaxError || e instanceof ReferenceError || e instanceof TypeError) this.errors++;
      else throw e;
      return { T: this.good, live: false };
    }
  }
}
