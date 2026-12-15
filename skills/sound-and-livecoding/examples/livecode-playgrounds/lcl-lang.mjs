// A LiveCodeLab-style language, written from scratch for this repo after reading LiveCodeLab's
// livelangv2 grammar (PEG.js) and interpreter (MIT, github.com/davidedc/livecodelab). No LiveCodeLab
// code is copied. What it keeps from that model:
//   * tab indentation makes blocks; `>>` (or nothing) chains an "inlinable" call into the next one
//   * inlinable calls (rotate, move, scale, fill, stroke, ...) take an optional trailing block and
//     scope their effect to it (push, run block, pop); without a block the effect persists
//   * missing transform arguments fall back to the beat clock (rotate -> beat/4*pi, scale -> 0.5+pulse)
//   * `n times [with i]`, `if ... then ... else`, lambdas `(a) -> expr`, lazy `<app>`, `doOnce` / `✓ doOnce`
//   * a live session re-runs the program every frame and keeps the last program that parsed
// What is ours: the hand-written recursive-descent parser, the software renderer, the camera,
// primitive sizes, default colours and how a lazy lambda forwards a trailing block.
import { Image } from './raster.mjs';

const KEYWORDS = new Set(['else', 'times', 'with', 'then', 'if', 'doOnce']);

// ---------- tokenizer (per line) ----------
function tokenizeLine(src, lineNo) {
  const toks = []; let i = 0;
  while (i < src.length) {
    const c = src[i];
    if (c === ' ' || c === '\t') { i++; continue; }
    if (src.startsWith('//', i)) break;
    let m;
    if ((m = /^[0-9]+(\.[0-9]+)?/.exec(src.slice(i)))) { toks.push({ t: 'num', v: Number(m[0]) }); i += m[0].length; continue; }
    if ((m = /^[a-zA-Z][a-zA-Z0-9]*/.exec(src.slice(i)))) { toks.push({ t: 'id', v: m[0] }); i += m[0].length; continue; }
    if (c === "'" || c === '"') {
      const j = src.indexOf(c, i + 1); if (j < 0) throw new SyntaxError(`line ${lineNo}: unterminated string`);
      toks.push({ t: 'str', v: src.slice(i + 1, j) }); i = j + 1; continue;
    }
    const two = src.slice(i, i + 2);
    if (['>>', '->', '=>', '==', '>=', '<=', '&&', '||'].includes(two)) { toks.push({ t: 'op', v: two }); i += 2; continue; }
    if ('+-*/%^()[],=<>!'.includes(c)) { toks.push({ t: 'op', v: c }); i++; continue; }
    if (c === '✓') { toks.push({ t: 'op', v: '✓' }); i++; continue; }
    throw new SyntaxError(`line ${lineNo}: unexpected character ${JSON.stringify(c)}`);
  }
  return toks;
}

// ---------- parser ----------
export function parse(source, { functions = [], inlinables = [] } = {}) {
  const lines = [];
  source.split('\n').forEach((raw, k) => {
    const indent = /^\t*/.exec(raw)[0].length;
    const toks = tokenizeLine(raw.slice(indent), k + 1);
    if (toks.length) lines.push({ indent, toks, no: k + 1 });
  });
  const fnNames = new Set(functions), inl = new Set(inlinables);
  let li = 0, ts = null, tp = 0;
  const err = (msg) => { throw new SyntaxError(`line ${lines[li]?.no ?? 'end'}: ${msg}`); };
  const peek = (o = 0) => ts[tp + o];
  const atEnd = () => tp >= ts.length;
  const isOp = (v, o = 0) => peek(o)?.t === 'op' && peek(o).v === v;
  const isId = (v, o = 0) => peek(o)?.t === 'id' && peek(o).v === v;
  const expectOp = (v) => { if (!isOp(v)) err(`expected '${v}'`); tp++; };
  const nextIndented = (level) => atEnd() && lines[li + 1] && lines[li + 1].indent === level + 1;
  const attempt = (f) => { const save = tp; try { return f(); } catch (e) { if (!(e instanceof SyntaxError)) throw e; tp = save; return null; } };
  let level = 0;

  function block(lvl) {
    const out = [];
    while (li < lines.length && lines[li].indent >= lvl) {
      if (lines[li].indent > lvl) err('unexpected indent');
      ts = lines[li].toks; tp = 0; level = lvl;
      const st = statement();
      if (!atEnd()) err(`unexpected '${peek().v}'`);
      li++;
      if (st) out.push(st);
      // `else` belongs to the if just parsed
    }
    return { type: 'block', body: out };
  }
  // consume the indented block that follows the current line
  function childBlock() { const lvl = level; li++; const b = block(lvl + 1); li--; ts = lines[li].toks; tp = ts.length; level = lvl; return b; }

  function statement() {
    if (isOp('✓')) { tp++; if (!isId('doOnce')) err("expected doOnce after ✓"); const d = doOnce(); d.active = false; return d; }
    if (isId('doOnce')) return doOnce();
    if (isId('if')) return ifStatement();
    if (peek()?.t === 'id' && isOp('=', 1)) {
      const id = peek().v; tp += 2; const expr = expression();
      if (expr.type === 'closure') { fnNames.add(id); if (expr.lazy) inl.add(id); }
      return { type: 'assign', id, expr };
    }
    if (peek()?.t === 'id' && inl.has(peek().v)) return fullApplication();
    if (peek()?.t === 'id' && fnNames.has(peek().v)) return simpleApplication();
    const t = timesLoop(); if (t) return t;
    err('expected a statement');
  }
  function doOnce() {
    tp++;
    if (nextIndented(level) || atEnd()) return { type: 'doOnce', active: true, block: atEnd() && nextIndented(level) ? childBlock() : { type: 'block', body: [] } };
    if (peek()?.t === 'id' && inl.has(peek().v)) return { type: 'doOnce', active: true, block: { type: 'block', body: [fullApplication()] } };
    return { type: 'doOnce', active: true, block: { type: 'block', body: [expression()] } };
  }
  function ifStatement() {
    tp++; const pred = expression();
    if (isId('then')) {
      tp++; const a = statement(); let b = null;
      if (isId('else')) { tp++; b = { type: 'block', body: [statement()] }; }
      return { type: 'if', pred, yes: { type: 'block', body: [a] }, no: b };
    }
    if (!nextIndented(level)) err('if needs "then" or an indented block');
    const yes = childBlock(); let no = null;
    const nx = lines[li + 1];
    if (nx && nx.indent === level && nx.toks[0]?.t === 'id' && nx.toks[0].v === 'else') {
      li++; ts = nx.toks; tp = 1;
      if (isId('if')) no = { type: 'block', body: [ifStatement()] };
      else { if (!nextIndented(level)) err('else needs an indented block'); no = childBlock(); }
    }
    return { type: 'if', pred, yes, no };
  }
  function timesLoop() {
    const save = tp;
    const expr = attempt(expression); if (!expr || !isId('times')) { tp = save; return null; }
    tp++; let loopVar = null;
    if (isId('with')) { tp++; if (peek()?.t !== 'id') err('expected loop variable'); loopVar = peek().v; tp++; }
    const body = appBlock(); if (!body) err('times needs a block');
    return { type: 'times', count: expr, loopVar, block: body };
  }
  // ApplicationBlock: newline + indented block, or `>>`? followed by an inlinable call / times loop
  function appBlock() {
    if (atEnd()) return nextIndented(level) ? childBlock() : null;
    const save = tp; if (isOp('>>')) tp++;
    if (peek()?.t === 'id' && inl.has(peek().v)) return { type: 'block', body: [fullApplication()] };
    const t = timesLoop(); if (t) return { type: 'block', body: [t] };
    tp = save; return null;
  }
  function fullApplication() {
    const name = peek().v; tp++;
    let args = [];
    let body = appBlock();
    if (!body && !atEnd() && !isOp('>>')) { args = attempt(argumentList) || []; body = appBlock(); }
    return { type: 'app', name, args, block: body };
  }
  function simpleApplication() {
    const name = peek().v; tp++;
    if (isOp('(')) { tp++; const args = isOp(')') ? [] : argumentList(); expectOp(')'); return { type: 'app', name, args, block: null }; }
    return { type: 'app', name, args: attempt(argumentList) || [], block: null };
  }
  function argumentList() {
    const out = [expression()];
    while (isOp(',')) { tp++; out.push(expression()); }
    return out;
  }
  function binary(next, ops) {
    return () => { let left = next(); while (peek()?.t === 'op' && ops.includes(peek().v)) { const save = tp, op = peek().v; tp++; const right = attempt(next); if (!right) { tp = save; break; } left = { type: 'bin', op, a: left, b: right }; } return left; };
  }
  const exponent = binary(primary, ['^']);
  const factor = binary(exponent, ['*', '/', '%']);
  const addSub = binary(factor, ['+', '-']);
  const logic = binary(addSub, ['>=', '<=', '==', '>', '<']);
  const expression = binary(logic, ['&&', '||']);
  function primary() {
    if (isOp('(')) { const l = attempt(lambda); if (l) return l; }
    if (isOp('<')) { tp++; const t = peek(); if (t?.t !== 'id' || !(fnNames.has(t.v) || inl.has(t.v))) err('lazy needs an application');
      const app = inl.has(t.v) ? fullApplication() : simpleApplication(); expectOp('>'); return { type: 'closure', params: [], body: { type: 'block', body: [app] }, lazy: true }; }
    if (isOp('-')) { tp++; return { type: 'un', op: '-', a: base() }; }
    if (isOp('!')) { tp++; return { type: 'un', op: '!', a: addSub() }; }
    if (peek()?.t === 'str') { const v = peek().v; tp++; return { type: 'str', v }; }
    let b = base();
    while (isOp('[')) { tp++; const idx = expression(); expectOp(']'); b = { type: 'index', coll: b, idx }; }
    return b;
  }
  function lambda() {
    expectOp('('); const params = [];
    while (peek()?.t === 'id') { params.push(peek().v); tp++; if (isOp(',')) tp++; else break; }
    expectOp(')'); if (!isOp('->') && !isOp('=>')) err('expected ->'); tp++;
    const body = atEnd() && nextIndented(level) ? childBlock() : expression();
    return { type: 'closure', params, body, lazy: false };
  }
  function base() {
    const t = peek(); if (!t) err('unexpected end of line');
    if (t.t === 'num') { tp++; return { type: 'num', v: t.v }; }
    if (isOp('[')) { tp++; const items = isOp(']') ? [] : argumentList(); expectOp(']'); return { type: 'list', items }; }
    if (isOp('(')) { tp++; const e = expression(); expectOp(')'); return e; }
    if (t.t === 'id' && fnNames.has(t.v) && !inl.has(t.v)) return simpleApplication();
    if (t.t === 'id' && !inl.has(t.v) && !KEYWORDS.has(t.v)) { tp++; return { type: 'var', id: t.v }; }
    err(`unexpected '${t.v}'`);
  }

  const prog = block(0);
  if (li < lines.length) err('unexpected indent');
  return prog;
}

// ---------- interpreter (same evaluation model as livelangv2's interpreter) ----------
export function run(program, globalScope) {
  const state = { doOnceTriggered: false };
  evaluate(state, program, globalScope);
  return state;
}
const child = (s) => Object.create(s);
function evaluate(state, n, scope) {
  switch (n.type) {
    case 'block': { const s = child(scope); let out; for (const el of n.body) out = evaluate(state, el, s); return out; }
    case 'assign': scope[n.id] = evaluate(state, n.expr, scope); return scope[n.id];
    case 'num': case 'str': return n.v;
    case 'list': return n.items.map(e => evaluate(state, e, scope));
    case 'index': return evaluate(state, n.coll, scope)[evaluate(state, n.idx, scope)];
    case 'var': { if (!(n.id in scope)) throw new ReferenceError(`not defined: ${n.id}`); const v = scope[n.id]; return v && v.type === 'builtin' && v.isVar ? v.get() : v; }
    case 'un': { const a = evaluate(state, n.a, scope); return n.op === '-' ? -a : !a; }
    case 'bin': {
      const a = evaluate(state, n.a, scope), b = evaluate(state, n.b, scope);
      switch (n.op) { case '+': return a + b; case '-': return a - b; case '*': return a * b; case '/': return a / b; case '%': return a % b;
        case '^': return a ** b; case '>': return a > b; case '<': return a < b; case '>=': return a >= b; case '<=': return a <= b;
        case '==': return a === b; case '&&': return a && b; case '||': return a || b; }
      throw new Error('bad op ' + n.op);
    }
    case 'if': if (evaluate(state, n.pred, scope)) return evaluate(state, n.yes, scope); return n.no ? evaluate(state, n.no, scope) : undefined;
    case 'times': {
      const count = evaluate(state, n.count, scope), s = child(scope);
      for (let i = 0; i < count; i++) { if (n.loopVar) s[n.loopVar] = i; evaluate(state, n.block, s); }
      return undefined;
    }
    case 'doOnce': if (!n.active) return undefined; state.doOnceTriggered = true; return evaluate(state, n.block, scope);
    case 'closure': return { type: 'closure', lazy: n.lazy, func: (argv) => {
      const s = child(scope); n.params.forEach((p, i) => { s[p] = argv[i]; });
      if (n.lazy && typeof argv[argv.length - 1] === 'function') {
        // ours: a lazy lambda used as an inlinable forwards the trailing block to its inner application
        const inner = n.body.body[0], fwd = argv[argv.length - 1];
        const args = inner.args.map(a => evaluate(state, a, s));
        if (inner.block) args.push(() => evaluate(state, inner.block, s));
        args.push(fwd);
        return callFn(s, inner.name, args);
      }
      return evaluate(state, n.body, s);
    } };
    case 'app': {
      const args = n.args.map(a => evaluate(state, a, scope));
      if (n.block) args.push(() => evaluate(state, n.block, scope));
      return callFn(scope, n.name, args);
    }
  }
  throw new Error('unknown node ' + n.type);
}
function callFn(scope, name, args) {
  const f = scope[name];
  if (f == null) throw new ReferenceError('Function not defined: ' + name);
  if (f.type === 'builtin') return f.func.apply(scope, args);
  if (f.type === 'closure') return f.func(args);
  throw new TypeError('not a function: ' + name);
}

// ---------- 4x4 matrices (column-major) ----------
const I4 = () => { const m = new Float64Array(16); m[0] = m[5] = m[10] = m[15] = 1; return m; };
function mul(a, b) { const o = new Float64Array(16); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) { let s = 0; for (let k = 0; k < 4; k++) s += a[k * 4 + r] * b[c * 4 + k]; o[c * 4 + r] = s; } return o; }
const T = (x, y, z) => { const m = I4(); m[12] = x; m[13] = y; m[14] = z; return m; };
const S = (x, y, z) => { const m = I4(); m[0] = x; m[5] = y; m[10] = z; return m; };
function R(x, y, z) { // Euler XYZ, same convention as THREE.Matrix4.makeRotationFromEuler(..., 'XYZ') = Rx * Ry * Rz
  const rx = I4(), ry = I4(), rz = I4();
  rx[5] = Math.cos(x); rx[6] = Math.sin(x); rx[9] = -Math.sin(x); rx[10] = Math.cos(x);
  ry[0] = Math.cos(y); ry[2] = -Math.sin(y); ry[8] = Math.sin(y); ry[10] = Math.cos(y);
  rz[0] = Math.cos(z); rz[1] = Math.sin(z); rz[4] = -Math.sin(z); rz[5] = Math.cos(z);
  return mul(mul(rx, ry), rz);
}
export const apply4 = (m, p) => [m[0] * p[0] + m[4] * p[1] + m[8] * p[2] + m[12], m[1] * p[0] + m[5] * p[1] + m[9] * p[2] + m[13], m[2] * p[0] + m[6] * p[1] + m[10] * p[2] + m[14]];

// ---------- runtime: builtins, beat clock, scene ----------
export const COLOURS = { red: [255, 0, 0], orange: [255, 165, 0], yellow: [255, 255, 0], lime: [0, 255, 0], green: [0, 128, 0],
  aqua: [0, 255, 255], blue: [0, 0, 255], navy: [0, 0, 128], purple: [128, 0, 128], magenta: [255, 0, 255], pink: [255, 192, 203],
  white: [255, 255, 255], black: [0, 0, 0], gray: [128, 128, 128], gold: [255, 215, 0], coral: [255, 127, 80], teal: [0, 128, 128] };

export function makeWorld({ time = 0, bpm = 120, seed = 1 } = {}) {
  const w = { time, bpm, items: [], bg: [16, 18, 28], matrix: I4(), stack: [], fill: [255, 255, 255], stroke: null, strokeSize: 1, functions: [], inlinables: [], plays: [], bpmCalls: [] };
  let rs = seed >>> 0;
  const rand = () => { rs = (rs + 0x6d2b79f5) >>> 0; let t = rs; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  const scope = {};
  const fn = (name, f) => { scope[name] = { type: 'builtin', func: f }; w.functions.push(name); };
  const inl = (name, f) => { fn(name, f); w.inlinables.push(name); };
  w.beat = () => w.time * w.bpm / 60;
  w.pulse = (f) => { f = typeof f === 'number' ? f : 1; return Math.exp(-Math.pow(Math.pow((w.beat() * f) % 1, 0.3) - 0.5, 2) / 0.05); };
  w.wave = (f) => { f = typeof f === 'number' ? f : 1; return Math.sin(w.beat() * f * Math.PI); };
  const isF = (v) => typeof v === 'function';
  // transform with LiveCodeLab's argument rules: first non-number arg decides the defaults and where the blocks start
  function transform(args, defaults, make) {
    let [a, b, c] = args, start = null;
    if (typeof a !== 'number') { if (isF(a)) start = 0; [a, b, c] = defaults.none(); }
    else if (typeof b !== 'number') { if (isF(b)) start = 1; [b, c] = defaults.one(a); }
    else if (typeof c !== 'number') { if (isF(c)) start = 2; c = defaults.two; }
    else if (isF(args[3])) start = 3;
    if (start !== null) w.stack.push(w.matrix);
    w.matrix = mul(w.matrix, make(a, b, c));
    if (start !== null) { for (let k = start; isF(args[k]); k++) args[k](); w.matrix = w.stack.pop(); }
  }
  inl('move', (...a) => transform(a, { none: () => { const s = Math.sin(w.beat() / 2 * Math.PI); return [s, Math.cos(w.beat() / 2 * Math.PI), s]; }, one: (x) => [x, x], two: 0 }, T));
  inl('rotate', (...a) => transform(a, { none: () => { const r = w.beat() / 4 * Math.PI; return [r, r, 0]; }, one: (x) => [x, x], two: 0 }, R));
  inl('scale', (...a) => transform(a, { none: () => { const s = 0.5 + w.pulse(); return [s, s, s]; }, one: (x) => [x, x], two: 1 }, S));
  inl('bigger', (blk) => scope.scale.func(1.2, blk));
  inl('smaller', (blk) => scope.scale.func(0.8, blk));
  fn('pushMatrix', () => { w.stack.push(w.matrix); });
  fn('popMatrix', () => { w.matrix = w.stack.length ? w.stack.pop() : I4(); });
  fn('resetMatrix', () => { w.matrix = I4(); });
  const colourOf = (args) => {
    const fns = args.filter(isF), vals = args.filter(v => !isF(v));
    let rgb;
    if (Array.isArray(vals[0])) rgb = vals[0];
    else if (vals.length >= 3) rgb = vals.slice(0, 3);
    else if (vals.length >= 1) rgb = [vals[0], vals[0], vals[0]];
    else rgb = [255, 255, 255];
    return { rgb: rgb.map(Number), fns };
  };
  const styled = (key, value, fns) => {
    if (!fns.length) { w[key] = value; return; }
    const keep = w[key]; w[key] = value; for (const f of fns) f(); w[key] = keep;
  };
  inl('fill', (...a) => { const { rgb, fns } = colourOf(a); styled('fill', rgb, fns); });
  inl('stroke', (...a) => { const { rgb, fns } = colourOf(a); styled('stroke', rgb, fns); });
  inl('noFill', (...a) => styled('fill', null, a.filter(isF)));
  inl('noStroke', (...a) => styled('stroke', null, a.filter(isF)));
  fn('strokeSize', (s) => { w.strokeSize = s; });
  fn('background', (...a) => { w.bg = colourOf(a).rgb; });
  const prim = (kind) => (...a) => {
    const n = a.filter(v => typeof v === 'number'), sx = n[0] ?? 1, sy = n[1] ?? sx, sz = n[2] ?? sx;
    w.items.push({ kind, m: mul(w.matrix, S(sx, sy, sz)), fill: w.fill, stroke: w.stroke, strokeSize: w.strokeSize });
    for (const f of a.filter(isF)) f();
  };
  for (const k of ['box', 'ball', 'peg', 'rect', 'line']) inl(k, prim(k));
  fn('bpm', (b) => { w.bpm = b; w.bpmCalls.push(b); });
  // sound (LiveCodeLab's SoundSystem.play): queue a sample name + pattern for the next quarter-beat tick; see lcl-sound.mjs
  fn('play', (name, pattern) => { if (name && pattern) w.plays.push({ name, pattern }); });
  fn('beat', () => w.beat()); fn('pulse', (f) => w.pulse(f)); fn('wave', (f) => w.wave(f));
  for (const k of ['sin', 'cos', 'tan', 'abs', 'sqrt', 'floor', 'round', 'min', 'max']) fn(k, (...a) => Math[k](...a.filter(v => !isF(v))));
  fn('random', (lo, hi) => (typeof hi === 'number' ? lo + rand() * (hi - lo) : typeof lo === 'number' ? rand() * lo : rand()));
  scope.time = time; scope.pi = Math.PI;
  for (const [k, v] of Object.entries(COLOURS)) scope[k] = v;
  w.scope = scope;
  return w;
}

export function runFrame(source, opts = {}) {
  const w = makeWorld(opts);
  const prog = parse(source, { functions: w.functions, inlinables: w.inlinables });
  const state = run(prog, w.scope);
  return { world: w, state };
}

// ---------- software renderer ----------
function mesh(kind) {
  const tris = [], edges = [];
  if (kind === 'box') {
    const v = []; for (let i = 0; i < 8; i++) v.push([(i & 1) - 0.5, ((i >> 1) & 1) - 0.5, ((i >> 2) & 1) - 0.5]);
    for (const [a, b, c, d] of [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]) { tris.push([v[a], v[b], v[c]], [v[a], v[c], v[d]]); }
    for (let i = 0; i < 8; i++) for (const bit of [1, 2, 4]) if (!(i & bit)) edges.push([v[i], v[i | bit]]);
  } else if (kind === 'ball' || kind === 'peg') {
    const N = 20, M = 12, r = 0.5;
    const P = kind === 'ball'
      ? (i, j) => { const th = Math.PI * j / M, ph = 2 * Math.PI * i / N; return [r * Math.sin(th) * Math.cos(ph), r * Math.cos(th), r * Math.sin(th) * Math.sin(ph)]; }
      : (i, j) => { const ph = 2 * Math.PI * i / N; return j === 0 ? [0, 0.5, 0] : j === 3 ? [0, -0.5, 0] : [r * Math.cos(ph), j === 1 ? 0.5 : -0.5, r * Math.sin(ph)]; };
    const rows = kind === 'ball' ? M : 3;
    for (let j = 0; j < rows; j++) for (let i = 0; i < N; i++) {
      const a = P(i, j), b = P(i + 1, j), c = P(i + 1, j + 1), d = P(i, j + 1);
      tris.push([a, b, c], [a, c, d]);
    }
  } else if (kind === 'rect') {
    const v = [[-0.5, -0.5, 0], [0.5, -0.5, 0], [0.5, 0.5, 0], [-0.5, 0.5, 0]];
    tris.push([v[0], v[1], v[2]], [v[0], v[2], v[3]]); for (let i = 0; i < 4; i++) edges.push([v[i], v[(i + 1) % 4]]);
  } else if (kind === 'line') edges.push([[-0.5, 0, 0], [0.5, 0, 0]]);
  return { tris, edges };
}
const MESH = Object.fromEntries(['box', 'ball', 'peg', 'rect', 'line'].map(k => [k, mesh(k)]));

export function render(world, W = 320, H = 240, { camZ = 7, fov = 50 } = {}) {
  const img = new Image(W, H, world.bg);
  const f = 1 / Math.tan(fov * Math.PI / 360);
  const proj = (p) => { const z = camZ - p[2]; return [W / 2 + f * p[0] / z * H / 2, H / 2 - f * p[1] / z * H / 2, z]; };
  const L = (() => { const l = [0.4, 0.8, 1]; const n = Math.hypot(...l); return l.map(x => x / n); })();
  let drawn = 0;
  for (const it of world.items) {
    const ms = MESH[it.kind];
    if (it.fill) for (const t of ms.tris) {
      const p = t.map(v => apply4(it.m, v));
      const u = [p[1][0] - p[0][0], p[1][1] - p[0][1], p[1][2] - p[0][2]], v = [p[2][0] - p[0][0], p[2][1] - p[0][1], p[2][2] - p[0][2]];
      let n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
      const nl = Math.hypot(...n); if (nl < 1e-12) continue; n = n.map(x => x / nl);
      const toCam = [-p[0][0], -p[0][1], camZ - p[0][2]];
      if (n[0] * toCam[0] + n[1] * toCam[1] + n[2] * toCam[2] < 0) n = n.map(x => -x);   // face the camera
      const shade = 0.3 + 0.7 * Math.max(0, n[0] * L[0] + n[1] * L[1] + n[2] * L[2]);
      drawn += img.triangle(proj(p[0]), proj(p[1]), proj(p[2]), it.fill.map(c => c * shade)) || 0;
    }
    if (it.stroke || (it.kind === 'line' && it.fill)) for (const [a, b] of ms.edges) {
      const pa = proj(apply4(it.m, a)), pb = proj(apply4(it.m, b));
      img.line(pa[0], pa[1], pb[0], pb[1], 1.2 * it.strokeSize, it.stroke || it.fill);
    }
  }
  img.pixelsDrawn = drawn;
  return img;
}

// ---------- live session: run as you type ----------
// Every frame re-runs the newest source that parses and runs; a broken edit keeps the last good one.
// A doOnce that ran is marked done in the source with ✓, as LiveCodeLab's editor does.
export class LiveSession {
  constructor(opts = {}) { this.opts = opts; this.good = null; this.errors = 0; this.source = ''; }
  edit(source) { this.source = source; }
  frame(time) {
    const tryRun = (src) => runFrame(src, { ...this.opts, time });
    try {
      const r = tryRun(this.source);
      this.good = this.source;
      if (r.state.doOnceTriggered) { this.source = this.source.replace(/^(\t*)doOnce\b/gm, '$1✓ doOnce'); this.good = this.source; }
      return { ...r, live: true };
    } catch (e) {
      if (!(e instanceof SyntaxError || e instanceof ReferenceError || e instanceof TypeError)) throw e;
      this.errors++; this.lastError = e.message;
      return this.good === null ? null : { ...tryRun(this.good), live: false };
    }
  }
}
