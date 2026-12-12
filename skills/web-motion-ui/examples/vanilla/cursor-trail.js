// Cursor trail + click sparks on a canvas overlay (Canvas 2D). The simulation is a pure step function
// (seeded, dt-based) so it renders identically headless; attachCursorTrail() wires it to a page.
import { rng, damp } from '../lib/motion-math.js';

export function createTrail({ seed = 1, length = 24 } = {}) {
  return { rand: rng(seed), head: { x: 0, y: 0 }, points: [], sparks: [], length, started: false };
}

/** Advance one frame. pointer = {x, y} or null; dt in seconds. */
export function stepTrail(s, pointer, dt) {
  if (pointer) {
    if (!s.started) { s.head = { ...pointer }; s.started = true; }
    s.head.x = damp(s.head.x, pointer.x, 18, dt);           // follower lags slightly behind the pointer
    s.head.y = damp(s.head.y, pointer.y, 18, dt);
    s.points.unshift({ ...s.head });
  }
  if (s.points.length > s.length || (!pointer && s.points.length)) s.points.pop();
  for (const p of s.sparks) { p.x += p.vx * dt; p.y += p.vy * dt; p.vy += 900 * dt; p.life -= dt; }
  s.sparks = s.sparks.filter((p) => p.life > 0);
  return s;
}

/** Emit n sparks at (x, y) with seeded directions. */
export function burst(s, x, y, n = 14) {
  for (let i = 0; i < n; i++) {
    const a = (i / n) * Math.PI * 2 + s.rand() * 0.4, v = 220 + s.rand() * 260;
    s.sparks.push({ x, y, vx: Math.cos(a) * v, vy: Math.sin(a) * v - 120, life: 0.5 + s.rand() * 0.3 });
  }
}

export function drawTrail(ctx, s, { color = '120, 160, 255', width = 14 } = {}) {
  const pts = s.points;
  ctx.lineCap = 'round'; ctx.lineJoin = 'round';
  for (let i = 1; i < pts.length; i++) {                   // taper: width and alpha fall off along the tail
    const k = 1 - i / pts.length;
    ctx.strokeStyle = `rgba(${color}, ${(k * 0.9).toFixed(3)})`;
    ctx.lineWidth = Math.max(1, width * k);
    ctx.beginPath(); ctx.moveTo(pts[i - 1].x, pts[i - 1].y); ctx.lineTo(pts[i].x, pts[i].y); ctx.stroke();
  }
  for (const p of s.sparks) {
    ctx.fillStyle = `rgba(255, 210, 120, ${Math.min(1, p.life * 2).toFixed(3)})`;
    ctx.beginPath(); ctx.arc(p.x, p.y, 2.5, 0, Math.PI * 2); ctx.fill();
  }
}

/** Browser wiring: fixed full-viewport canvas, pointer-events: none, DPR-aware, cleans up. */
export function attachCursorTrail(opts = {}) {
  if (matchMedia('(prefers-reduced-motion: reduce)').matches || matchMedia('(pointer: coarse)').matches) return () => {};
  const c = document.createElement('canvas');
  Object.assign(c.style, { position: 'fixed', inset: '0', pointerEvents: 'none', zIndex: '9999' });
  document.body.appendChild(c);
  const ctx = c.getContext('2d'), s = createTrail(opts);
  let pointer = null, last = performance.now(), raf = 0;
  const resize = () => { const d = Math.min(devicePixelRatio, 2); c.width = innerWidth * d; c.height = innerHeight * d; ctx.setTransform(d, 0, 0, d, 0, 0); };
  const move = (e) => { pointer = { x: e.clientX, y: e.clientY }; };
  const down = (e) => burst(s, e.clientX, e.clientY);
  const leave = () => { pointer = null; };
  const loop = (now) => {
    const dt = Math.min(0.05, (now - last) / 1000); last = now;   // clamp dt after tab switches
    stepTrail(s, pointer, dt);
    ctx.clearRect(0, 0, c.width, c.height); drawTrail(ctx, s, opts);
    raf = requestAnimationFrame(loop);
  };
  resize(); addEventListener('resize', resize); addEventListener('pointermove', move, { passive: true });
  addEventListener('pointerdown', down); document.addEventListener('pointerleave', leave);
  raf = requestAnimationFrame(loop);
  return () => { cancelAnimationFrame(raf); removeEventListener('resize', resize); removeEventListener('pointermove', move);
    removeEventListener('pointerdown', down); document.removeEventListener('pointerleave', leave); c.remove(); };
}
