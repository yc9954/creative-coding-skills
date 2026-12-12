// Ballpit: matter-js rigid bodies (circles) dropped into a box; the pointer pushes balls away.
// Pass the Matter module in (import Matter from 'matter-js'), so the file has no bundler assumptions.
import { rng } from '../lib/motion-math.js';

const PALETTE = ['#f43f5e', '#f59e0b', '#22c55e', '#3b82f6', '#a855f7', '#e5e7eb'];

export function createBallpit(Matter, { width = 800, height = 500, count = 70, seed = 1 } = {}) {
  const { Engine, Bodies, Composite } = Matter;
  const r = rng(seed);
  const engine = Engine.create({ gravity: { x: 0, y: 1 } });
  const wall = { isStatic: true, restitution: 0.4 };
  Composite.add(engine.world, [
    Bodies.rectangle(width / 2, height + 25, width * 2, 50, wall),
    Bodies.rectangle(-25, height / 2, 50, height * 2, wall),
    Bodies.rectangle(width + 25, height / 2, 50, height * 2, wall),
  ]);
  const balls = [];
  for (let i = 0; i < count; i++) {
    const rad = 14 + r() * 22;
    const b = Bodies.circle(rad + r() * (width - 2 * rad), -r() * height * 1.5, rad, { restitution: 0.55, friction: 0.02, frictionAir: 0.01 });
    b.plugin = { color: PALETTE[Math.floor(r() * PALETTE.length)] };
    balls.push(b);
  }
  Composite.add(engine.world, balls);
  return { Matter, engine, balls, width, height };
}

/** Fixed-step update (1/60 s) for determinism; push balls within `radius` of the pointer. */
export function stepBallpit(pit, pointer = null, radius = 90) {
  const { Body } = pit.Matter;
  if (pointer) for (const b of pit.balls) {
    const dx = b.position.x - pointer.x, dy = b.position.y - pointer.y, d = Math.hypot(dx, dy);
    if (d < radius && d > 0) Body.applyForce(b, b.position, { x: (dx / d) * 0.002 * b.mass, y: (dy / d) * 0.002 * b.mass });
  }
  pit.Matter.Engine.update(pit.engine, 1000 / 60);
}

export function drawBallpit(ctx, pit, bg = '#0b0b10') {
  ctx.fillStyle = bg; ctx.fillRect(0, 0, pit.width, pit.height);
  for (const b of pit.balls) {
    const g = ctx.createRadialGradient(b.position.x - b.circleRadius * 0.4, b.position.y - b.circleRadius * 0.4, 1, b.position.x, b.position.y, b.circleRadius);
    g.addColorStop(0, '#ffffff'); g.addColorStop(0.25, b.plugin.color); g.addColorStop(1, '#000000');
    ctx.fillStyle = g; ctx.beginPath(); ctx.arc(b.position.x, b.position.y, b.circleRadius, 0, Math.PI * 2); ctx.fill();
  }
}
