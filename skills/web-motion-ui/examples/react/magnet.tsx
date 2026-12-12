// Cursor magnet: the element leans toward the pointer inside a radius and springs back when it leaves.
// Motion springs smooth the raw offset; only transform changes, so no layout work per frame.
import { useRef, type ReactNode } from 'react';
import { motion, useMotionValue, useReducedMotion, useSpring } from 'motion/react';
import { magnetOffset } from '../lib/motion-math';

export function Magnet({ children, radius = 120, strength = 0.35 }: { children: ReactNode; radius?: number; strength?: number }) {
  const ref = useRef<HTMLDivElement>(null);
  const reduce = useReducedMotion();
  const x = useMotionValue(0), y = useMotionValue(0);
  const sx = useSpring(x, { stiffness: 250, damping: 18 }), sy = useSpring(y, { stiffness: 250, damping: 18 });
  const onMove = (e: React.PointerEvent) => {
    if (reduce || !ref.current) return;
    const r = ref.current.getBoundingClientRect();
    const o = magnetOffset(e.clientX, e.clientY, r.left + r.width / 2, r.top + r.height / 2, radius, strength);
    x.set(o.x); y.set(o.y);
  };
  const reset = () => { x.set(0); y.set(0); };
  return (
    // the outer padding enlarges the hit area so the pull starts before the pointer touches the button
    <div ref={ref} onPointerMove={onMove} onPointerLeave={reset} style={{ display: 'inline-block', padding: radius / 3 }}>
      <motion.div data-testid="magnet-inner" style={{ x: sx, y: sy }}>{children}</motion.div>
    </div>
  );
}
export default Magnet;
