#!/usr/bin/env node
// Mount React examples in jsdom with a manual frame clock and drive them deterministically:
// GSAP timelines by progress(), Motion springs and our rAF loops by frames(n), pointer/keyboard/click
// via dispatched events, viewport entry via the IntersectionObserver stub. Prints the measured numbers.
import assert from 'node:assert/strict';
import { setupDom } from './dom-env.mjs';

const env = setupDom();
const { document: doc } = env;
const React = await import('react');
const { createRoot } = await import('react-dom/client');
const { act } = React;
const h = React.createElement;
const M = await import('./.build/lib/motion-math.mjs');
const load = async (n) => (await import(`./.build/react/${n}.mjs`)).default;
const log = (...a) => console.log('  ', ...a);
let passed = 0; const mounted = new Set();

async function mount(el) {
  mounted.add(el.type.name);
  const host = doc.createElement('div'); doc.body.appendChild(host);
  const root = createRoot(host);
  await act(async () => { root.render(el); });
  return { host, root, unmount: async () => { await act(async () => root.unmount()); host.remove(); } };
}
const step = async (n) => { await act(async () => { env.frames(n); }); };
const fire = async (el, type, init = {}) => {
  // React derives onPointerLeave from a native pointerout whose relatedTarget is outside the element
  if (type === 'pointerleave') { type = 'pointerout'; init = { relatedTarget: doc.body, ...init }; }
  const Ctor = type.startsWith('pointer') ? env.window.PointerEvent : type.startsWith('key') ? env.window.KeyboardEvent : env.window.MouseEvent;
  await act(async () => { el.dispatchEvent(new Ctor(type, { bubbles: true, cancelable: true, ...init })); });
};
const num = (s) => parseFloat(String(s).replace(/[^0-9.\-e]/g, ''));

// 1. SplitReveal (GSAP + useGSAP): scrub the exposed timeline
{
  let tl; const text = 'Split me';
  const m = await mount(h(await load('split-reveal'), { text, onTimeline: (t) => { tl = t; } }));
  const chars = [...m.host.querySelectorAll('.ch')];
  assert.equal(chars.length, 7); assert.equal(m.host.firstChild.getAttribute('aria-label'), text);
  tl.progress(0); const op0 = chars.map((c) => +c.style.opacity);
  tl.progress(0.5); const mid = chars.map((c) => +c.style.opacity);
  tl.progress(1); const op1 = chars.map((c) => +c.style.opacity);
  log(`split-reveal: duration=${tl.duration().toFixed(2)}s; opacity at p=0: ${op0.join(',')} | p=.5: ${mid.map((v) => v.toFixed(2)).join(',')} | p=1: ${op1.join(',')}`);
  assert.ok(op0.every((v) => v === 0) && op1.every((v) => v === 1));
  assert.ok(mid.every((v, i) => i === 0 || v <= mid[i - 1] + 1e-9), 'stagger: earlier chars are further along');
  assert.ok(Math.abs(tl.duration() - (0.6 + 0.03 * 6)) < 1e-6);
  tl.progress(0.2); assert.match(chars[6].style.transform, /translate/);
  await m.unmount();
  assert.equal(chars[0].style.transform, '', 'useGSAP cleanup reverted inline styles');
  passed++;
}

// 2. ScrollWords (ScrollTrigger + matchMedia): motion allowed vs reduced motion
{
  let tl; const ScrollWords = await load('scroll-words');
  const m = await mount(h(ScrollWords, { text: 'a b c d e', onTimeline: (t) => { tl = t; } }));
  const ws = [...m.host.querySelectorAll('.w')];
  assert.ok(tl && tl.scrollTrigger, 'scrub timeline has a ScrollTrigger');
  tl.progress(0.5);
  const mid = ws.map((w) => +w.style.opacity);
  log(`scroll-words: scrub=${tl.scrollTrigger.vars.scrub}; opacities at progress .5: ${mid.map((v) => v.toFixed(2)).join(',')}`);
  assert.ok(mid[0] > 0.9 && mid[4] < 0.3 && mid.every((v, i) => i === 0 || v < mid[i - 1]));
  await m.unmount();
  env.mq.reduce = true; tl = undefined;
  const m2 = await mount(h(ScrollWords, { text: 'a b c', onTimeline: (t) => { tl = t; } }));
  assert.equal(tl, undefined, 'reduced motion: no timeline'); assert.equal(m2.host.querySelector('.w').style.opacity, '');
  await m2.unmount(); env.mq.reduce = false;
  passed++;
}

// 3. ScrambleText: frame-exact match with the pure function
{
  const text = 'ACCESS GRANTED';
  const m = await mount(h(await load('scramble-text'), { text, seed: 7 }));
  const vis = () => m.host.querySelector('[aria-hidden]').textContent;
  await step(10);
  assert.equal(vis(), M.scrambleAt(text, 10, { seed: 7 }));
  const at10 = vis();
  await step(30);
  log(`scramble-text: frame10="${at10}" frame40="${vis()}"`);
  assert.equal(vis(), text);
  await m.unmount(); passed++;
}

// 4. CountUp: starts on intersection, monotone, lands exactly on target
{
  const m = await mount(h(await load('count-up'), { to: 12840, duration: 1.6 }));
  const span = m.host.querySelector('span');
  await step(5); assert.equal(span.textContent, '0', 'does not start before in view');
  await act(async () => env.intersect(true));
  const seen = [];
  for (let i = 0; i < 110; i++) { await step(1); seen.push(+span.textContent.replace(/,/g, '')); }
  log(`count-up: frames 10/30/60/110 -> ${[9, 29, 59, 109].map((i) => seen[i]).join(', ')}; final "${span.textContent}"`);
  assert.ok(seen.every((v, i) => i === 0 || v >= seen[i - 1]));
  assert.equal(span.textContent, '12,840');
  await m.unmount(); passed++;
}

// 5. Magnet (Motion useSpring): pointer 60px right of centre -> spring settles at magnetOffset
{
  const m = await mount(h(await load('magnet'), { radius: 120, strength: 0.35, children: h('button', null, 'Pull') }));
  const outer = m.host.firstChild, inner = m.host.querySelector('[data-testid="magnet-inner"]');
  env.rect(outer, { left: 0, top: 0, width: 200, height: 200 });
  await fire(outer, 'pointermove', { clientX: 160, clientY: 100 });
  const xs = [];
  for (let i = 0; i < 90; i++) { await step(1); xs.push(num((inner.style.transform.match(/translateX\(([^)]+)\)/) || [0, '0'])[1])); }
  const want = M.magnetOffset(160, 100, 100, 100, 120, 0.35).x;
  log(`magnet: target x=${want}px; spring x at frames 5/15/90 = ${[4, 14, 89].map((i) => xs[i].toFixed(2)).join(' / ')}; peak ${Math.max(...xs).toFixed(2)}`);
  assert.ok(Math.abs(xs[89] - want) < 0.05 && xs[4] > 0 && xs[4] < want);
  await fire(outer, 'pointerleave'); await step(120);
  assert.ok(Math.abs(num((inner.style.transform.match(/translateX\(([^)]+)\)/) || [0, '0'])[1])) < 0.05, 'springs back');
  await m.unmount(); passed++;
}

// 6. TiltGlareCard: pointer move is coalesced into one CSS-variable write per frame
{
  const m = await mount(h(await load('tilt-glare-card'), { maxDeg: 12, children: 'Card' }));
  const card = m.host.querySelector('.tilt-card');
  env.rect(card, { left: 0, top: 0, width: 300, height: 400 });
  await fire(card, 'pointermove', { clientX: 300, clientY: 0, pointerType: 'mouse' });
  assert.equal(card.style.getPropertyValue('--rx'), '', 'no write before the frame');
  await fire(card, 'pointermove', { clientX: 75, clientY: 300, pointerType: 'mouse' });
  await step(1);
  const v = ['--rx', '--ry', '--gx', '--gy', '--glare'].map((k) => card.style.getPropertyValue(k));
  log(`tilt-glare-card: after 2 moves + 1 frame -> ${v.join(' ')}`);
  assert.deepEqual(v, ['-6.00deg', '-6.00deg', '25.0%', '75.0%', '1']);
  await fire(card, 'pointerleave'); await step(1);
  assert.equal(card.style.getPropertyValue('--rx'), '0.00deg');
  await m.unmount(); passed++;
}

// 7. DockBar: the icon under the pointer grows to base*max, neighbours less, far ones stay base
{
  const items = ['A', 'B', 'C', 'D', 'E'].map((l) => ({ label: l, icon: l }));
  const m = await mount(h(await load('dock-bar'), { items, base: 48, max: 1.8, range: 140 }));
  const btns = [...m.host.querySelectorAll('button')];
  btns.forEach((b, i) => env.rect(b, { left: i * 60, top: 0, width: 48, height: 48 }));
  await fire(m.host.querySelector('nav'), 'pointermove', { clientX: 24, clientY: 10 });
  await step(120);
  const ws = btns.map((b) => num(b.style.width));
  log(`dock-bar: widths with pointer over A = ${ws.map((w) => w.toFixed(1)).join(', ')} px (expected ${[0, 60, 120, 180, 240].map((d) => (48 * M.dockScale(d)).toFixed(1)).join(', ')})`);
  ws.forEach((w, i) => assert.ok(Math.abs(w - 48 * M.dockScale(i * 60)) < 0.3));
  await m.unmount(); passed++;
}

// 8. SwipeStack keyboard path, SpringSwitch click, FadeInView intersection, Masonry resize
{
  const m = await mount(h(await load('swipe-stack'), { cards: ['A', 'B', 'C'].map((c) => h('div', null, c)) }));
  const top = () => m.host.querySelector('[data-depth="0"]');
  assert.equal(top().textContent, 'A');
  await fire(top(), 'keydown', { key: 'Enter' });
  log(`swipe-stack: after Enter the top card is "${top().textContent}"`);
  assert.equal(top().textContent, 'B'); await m.unmount();

  const changes = [];
  const s = await mount(h(await load('spring-switch'), { label: 'Dark mode', onChange: (v) => changes.push(v) }));
  const sw = s.host.querySelector('[role="switch"]');
  await fire(sw, 'click'); await fire(sw, 'click'); await fire(sw, 'click');
  log(`spring-switch: aria-checked=${sw.getAttribute('aria-checked')} after 3 clicks, onChange=${JSON.stringify(changes)}`);
  assert.equal(sw.getAttribute('aria-checked'), 'true'); assert.deepEqual(changes, [true, false, true]); await s.unmount();

  const f = await mount(h(await load('fade-in-view'), { children: 'x' }));
  const box = f.host.firstChild;
  assert.equal(box.dataset.armed, 'true'); assert.equal(box.dataset.shown, 'false');
  await act(async () => env.intersect(true, (el) => el === box));
  assert.equal(box.dataset.shown, 'true'); await f.unmount();

  const tiles = Array.from({ length: 6 }, (_, i) => ({ id: 't' + i, height: 100 + i * 10, color: '#444' }));
  const g = await mount(h(await load('masonry'), { tiles, minColumn: 220, gap: 16, initialWidth: 960 }));
  const lefts = () => [...new Set([...g.host.firstChild.children].map((c) => c.style.left))].length;
  const before = lefts();
  await act(async () => env.resize(500));
  log(`masonry: distinct columns at 960px=${before}, after resize to 500px=${lefts()}`);
  assert.equal(before, 4); assert.equal(lefts(), 2); await g.unmount();
  passed++;
}

// 9. BlurWords (Motion variants + stagger) and WordCycle (AnimatePresence)
{
  const m = await mount(h(await load('blur-words'), { text: 'one two three' }));
  const spans = [...m.host.querySelectorAll('span')];
  assert.ok(+spans[0].style.opacity < 0.01, 'starts hidden');
  await act(async () => env.intersect(true));
  await step(12);
  const early = spans.map((s) => (+s.style.opacity).toFixed(2));
  await step(60);
  const done = spans.map((s) => `${(+s.style.opacity).toFixed(2)}/${s.style.filter}`);
  log(`blur-words: opacity after 12 frames ${early.join(',')}; after 72 frames ${done.join(', ')}`);
  assert.ok(+early[0] > +early[2], 'first word ahead of last (stagger)');
  assert.ok(spans.every((s) => +s.style.opacity === 1 && /blur\(0px\)/.test(s.style.filter)));
  await m.unmount();

  const c = await mount(h(await load('word-cycle'), { words: ['fast', 'smooth'], interval: 50 }));
  const first = c.host.textContent;
  await act(async () => { await new Promise((r) => setTimeout(r, 70)); });   // one real interval tick
  const during = c.host.textContent;                                           // exit still running (mode="wait")
  await step(60);                                                              // exit finishes, next word enters
  log(`word-cycle: "${first}" -> (exiting: "${during}") -> "${c.host.textContent}" after 60 frames`);
  assert.equal(first, 'fast'); assert.equal(c.host.textContent, 'smooth');
  await c.unmount(); passed++;
}

console.log(`dom: ${passed} test groups passed; ${mounted.size} components mounted and driven in jsdom (${[...mounted].join(', ')})`);
process.exit(0);
