// Lenis-style smooth scrolling, minimal and original: wheel input moves a target, an exponential
// damp moves the real scroll position toward it each frame. For production, prefer the `lenis` package.
import { damp, clamp } from '../lib/motion-math.js';

/** Pure: advance current toward target. Returns the new position (snaps when within 0.5 px). */
export function smoothStep(current, target, dt, lambda = 10) {
  const next = damp(current, target, lambda, dt);
  return Math.abs(next - target) < 0.5 ? target : next;
}

export function attachSmoothScroll({ lambda = 10, wheelMultiplier = 1 } = {}) {
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) return () => {};   // keep native scrolling
  let target = scrollY, current = scrollY, raf = 0, last = 0;
  const max = () => document.documentElement.scrollHeight - innerHeight;
  const onWheel = (e) => {
    if (e.ctrlKey) return;                                    // pinch-zoom on trackpads
    e.preventDefault();
    target = clamp(target + e.deltaY * wheelMultiplier, 0, max());
    if (!raf) { last = performance.now(); raf = requestAnimationFrame(loop); }
  };
  const loop = (now) => {
    const dt = Math.min(0.05, (now - last) / 1000); last = now;
    current = smoothStep(current, target, dt, lambda);
    scrollTo(0, current);
    raf = current === target ? 0 : requestAnimationFrame(loop);
  };
  const onNative = () => { if (!raf) target = current = scrollY; };  // keyboard, scrollbar, anchor links
  addEventListener('wheel', onWheel, { passive: false });
  addEventListener('scroll', onNative, { passive: true });
  return () => { cancelAnimationFrame(raf); removeEventListener('wheel', onWheel); removeEventListener('scroll', onNative); };
}
