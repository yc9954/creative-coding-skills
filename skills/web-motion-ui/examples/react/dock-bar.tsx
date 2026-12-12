// Dock: icons magnify by distance to the pointer (cosine bump) with spring smoothing.
// One shared motion value (pointer x); each item derives its own size with useTransform.
import { useRef } from 'react';
import { motion, useMotionValue, useSpring, useTransform, type MotionValue } from 'motion/react';
import { dockScale } from '../lib/motion-math';

type Item = { label: string; icon: string; onClick?: () => void };

function DockItem({ item, mouseX, base, max, range }: { item: Item; mouseX: MotionValue<number>; base: number; max: number; range: number }) {
  const ref = useRef<HTMLButtonElement>(null);
  const size = useTransform(mouseX, (mx) => {
    const r = ref.current?.getBoundingClientRect();
    if (!r || !Number.isFinite(mx)) return base;
    return base * dockScale(mx - (r.left + r.width / 2), max, range);
  });
  const s = useSpring(size, { stiffness: 320, damping: 24, mass: 0.2 });
  return (
    <motion.button ref={ref} aria-label={item.label} onClick={item.onClick}
      style={{ width: s, height: s, borderRadius: 12, display: 'grid', placeItems: 'center', fontSize: 22 }}>
      {item.icon}
    </motion.button>
  );
}

export function DockBar({ items, base = 48, max = 1.8, range = 140 }: { items: Item[]; base?: number; max?: number; range?: number }) {
  const mouseX = useMotionValue(Infinity);
  return (
    <nav aria-label="Dock" onPointerMove={(e) => mouseX.set(e.clientX)} onPointerLeave={() => mouseX.set(Infinity)}
      style={{ display: 'flex', alignItems: 'flex-end', gap: 10, padding: 10, height: base * max + 20 }}>
      {items.map((it) => <DockItem key={it.label} item={it} mouseX={mouseX} base={base} max={max} range={range} />)}
    </nav>
  );
}
export default DockBar;
