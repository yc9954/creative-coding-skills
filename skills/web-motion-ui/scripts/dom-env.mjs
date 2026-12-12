// Deterministic browser-like environment for tests: jsdom + a manual animation-frame clock.
// requestAnimationFrame callbacks run only when the test calls frames(n); performance.now() and
// Date.now() advance by exactly 1000/60 ms per frame, so GSAP, Motion and our own rAF loops step
// identically on every run. IntersectionObserver / ResizeObserver / matchMedia are controllable stubs.
import { JSDOM } from 'jsdom';

export function setupDom({ reduceMotion = false } = {}) {
  const dom = new JSDOM('<!doctype html><html><body><div id="root"></div></body></html>', { url: 'http://localhost/', pretendToBeVisual: false });
  const w = dom.window;
  let now = 1000, rafId = 0; let queue = new Map();
  const clock = { now: () => now };
  w.requestAnimationFrame = (cb) => { queue.set(++rafId, cb); return rafId; };
  w.cancelAnimationFrame = (id) => { queue.delete(id); };
  Object.defineProperty(w.performance, 'now', { value: () => now, configurable: true });
  const realDateNow = Date.now; const dateBase = realDateNow();
  Date.now = () => dateBase + now;

  const mq = { reduce: reduceMotion };
  w.matchMedia = (q) => {
    const matches = /prefers-reduced-motion:\s*no-preference/.test(q) ? !mq.reduce
      : /prefers-reduced-motion/.test(q) ? mq.reduce   // "(prefers-reduced-motion)" and ": reduce"
 : /pointer:\s*coarse/.test(q) ? false : true;
    return { matches, media: q, onchange: null, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {}, dispatchEvent() { return false; } };
  };
  const observers = [];
  class IO { constructor(cb, opts) { this.cb = cb; this.opts = opts; this.els = new Set(); observers.push(this); }
    observe(el) { this.els.add(el); } unobserve(el) { this.els.delete(el); } disconnect() { this.els.clear(); } takeRecords() { return []; } }
  const resizers = [];
  class RO { constructor(cb) { this.cb = cb; this.els = new Set(); resizers.push(this); }
    observe(el) { this.els.add(el); } unobserve(el) { this.els.delete(el); } disconnect() { this.els.clear(); } }
  w.IntersectionObserver = IO; w.ResizeObserver = RO;

  // expose as globals (React DOM, GSAP and Motion look for these)
  const g = globalThis;
  for (const k of ['window', 'document', 'navigator', 'HTMLElement', 'HTMLCanvasElement', 'Element', 'Node', 'SVGElement',
    'Event', 'MouseEvent', 'PointerEvent', 'KeyboardEvent', 'getComputedStyle', 'requestAnimationFrame', 'cancelAnimationFrame',
    'matchMedia', 'IntersectionObserver', 'ResizeObserver', 'MutationObserver', 'CSSStyleDeclaration']) {
    Object.defineProperty(g, k, { value: k in w ? w[k] : undefined, configurable: true, writable: true });
  }
  g.window = w; g.self = w; g.IS_REACT_ACT_ENVIRONMENT = true;
  Object.defineProperty(g, 'performance', { value: w.performance, configurable: true, writable: true });

  return {
    window: w, document: w.document, clock, mq,
    /** run n animation frames at 60 fps */
    frames(n = 1) {
      for (let i = 0; i < n; i++) {
        now += 1000 / 60;
        const cbs = [...queue.values()]; queue = new Map();
        for (const cb of cbs) cb(now);
      }
    },
    /** fire intersection for every observed element (or those matching filter) */
    intersect(isIntersecting = true, filter = () => true) {
      for (const o of observers) for (const el of [...o.els]) if (filter(el))
        o.cb([{ target: el, isIntersecting, intersectionRatio: isIntersecting ? 1 : 0, boundingClientRect: el.getBoundingClientRect(), time: now }], o);
    },
    resize(width, height = 400) {
      for (const r of resizers) for (const el of [...r.els]) r.cb([{ target: el, contentRect: { width, height, top: 0, left: 0, right: width, bottom: height } }], r);
    },
    rect(el, r) { el.getBoundingClientRect = () => ({ x: r.left, y: r.top, left: r.left, top: r.top, width: r.width, height: r.height, right: r.left + r.width, bottom: r.top + r.height }); },
  };
}
