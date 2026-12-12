// Tilted card with glare: pointer -> CSS variables (--rx, --ry, --gx, --gy), coalesced to one write per
// animation frame. The transform and the glare gradient read the variables, so React never re-renders.
import { useEffect, useRef, type ReactNode } from 'react';
import { tiltFromPointer } from '../lib/motion-math';

export function TiltGlareCard({ children, maxDeg = 12 }: { children: ReactNode; maxDeg?: number }) {
  const ref = useRef<HTMLDivElement>(null);
  const frame = useRef(0);
  const last = useRef<{ x: number; y: number } | null>(null);
  useEffect(() => () => cancelAnimationFrame(frame.current), []);
  const write = () => {
    frame.current = 0;
    const el = ref.current, p = last.current;
    if (!el) return;
    const t = p ? tiltFromPointer(p.x, p.y, el.getBoundingClientRect(), maxDeg) : { rotateX: 0, rotateY: 0, glareX: 50, glareY: 50 };
    el.style.setProperty('--rx', `${t.rotateX.toFixed(2)}deg`);
    el.style.setProperty('--ry', `${t.rotateY.toFixed(2)}deg`);
    el.style.setProperty('--gx', `${t.glareX.toFixed(1)}%`);
    el.style.setProperty('--gy', `${t.glareY.toFixed(1)}%`);
    el.style.setProperty('--glare', p ? '1' : '0');
  };
  const schedule = () => { if (!frame.current) frame.current = requestAnimationFrame(write); };
  return (
    <div style={{ perspective: 800 }}>
      <div ref={ref} className="tilt-card"
        onPointerMove={(e) => { if (e.pointerType === 'touch') return; last.current = { x: e.clientX, y: e.clientY }; schedule(); }}
        onPointerLeave={() => { last.current = null; schedule(); }}
        style={{
          position: 'relative', borderRadius: 16, overflow: 'hidden',
          transform: 'rotateX(var(--rx, 0deg)) rotateY(var(--ry, 0deg))', transition: 'transform 120ms ease-out',
          transformStyle: 'preserve-3d',
        }}>
        {children}
        <div aria-hidden="true" style={{
          position: 'absolute', inset: 0, pointerEvents: 'none', opacity: 'var(--glare, 0)' as unknown as number,
          background: 'radial-gradient(circle at var(--gx, 50%) var(--gy, 50%), rgba(255,255,255,.35), transparent 55%)',
          transition: 'opacity 200ms', mixBlendMode: 'overlay',
        }} />
      </div>
    </div>
  );
}
export default TiltGlareCard;
