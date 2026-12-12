// Masonry grid: shortest-column placement computed in JS (pure function), items animate to new slots
// with Motion's layout animation when the column count changes.
import { useEffect, useRef, useState } from 'react';
import { motion } from 'motion/react';
import { masonryLayout } from '../lib/motion-math';

type Tile = { id: string; height: number; color: string };

export function Masonry({ tiles, minColumn = 220, gap = 16, initialWidth = 960 }: { tiles: Tile[]; minColumn?: number; gap?: number; initialWidth?: number }) {
  const ref = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(initialWidth);
  useEffect(() => {
    const el = ref.current;
    if (!el || typeof ResizeObserver === 'undefined') return;
    const ro = new ResizeObserver(([e]) => setWidth(e.contentRect.width));
    ro.observe(el);
    return () => ro.disconnect();
  }, []);
  const cols = Math.max(1, Math.floor((width + gap) / (minColumn + gap)));
  const { boxes, height } = masonryLayout(tiles.map((t) => t.height), cols, width, gap);
  return (
    <div ref={ref} style={{ position: 'relative', height }}>
      {tiles.map((t, i) => (
        <motion.div key={t.id} layout transition={{ type: 'spring', stiffness: 260, damping: 30 }}
          style={{ position: 'absolute', left: boxes[i].x, top: boxes[i].y, width: boxes[i].w, height: boxes[i].h, background: t.color, borderRadius: 12 }} />
      ))}
    </div>
  );
}
export default Masonry;
