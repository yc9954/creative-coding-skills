// Card stack: drag the top card sideways past a threshold to send it to the back (Motion drag + springs).
// Keyboard: the top card is a button; Enter/Space also cycles, so the component is not pointer-only.
import { useState, type ReactNode } from 'react';
import { motion, type PanInfo } from 'motion/react';

export function SwipeStack({ cards, threshold = 120 }: { cards: ReactNode[]; threshold?: number }) {
  const [order, setOrder] = useState(() => cards.map((_, i) => i));
  const cycle = () => setOrder((o) => [...o.slice(1), o[0]]);
  const onDragEnd = (_: unknown, info: PanInfo) => {
    if (Math.abs(info.offset.x) > threshold || Math.abs(info.velocity.x) > 600) cycle();
  };
  return (
    <div style={{ position: 'relative', width: 260, height: 340 }}>
      {order.map((cardIndex, depth) => {
        const top = depth === 0;
        return (
          <motion.div key={cardIndex} data-depth={depth}
            role={top ? 'button' : undefined} tabIndex={top ? 0 : -1} aria-label={top ? 'Next card' : undefined}
            onKeyDown={top ? (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); cycle(); } } : undefined}
            drag={top ? 'x' : false} dragSnapToOrigin onDragEnd={onDragEnd}
            animate={{ scale: 1 - depth * 0.05, y: depth * 14, opacity: depth > 3 ? 0 : 1 }}
            transition={{ type: 'spring', stiffness: 300, damping: 26 }}
            style={{ position: 'absolute', inset: 0, zIndex: cards.length - depth, borderRadius: 18, cursor: top ? 'grab' : 'default' }}>
            {cards[cardIndex]}
          </motion.div>
        );
      })}
    </div>
  );
}
export default SwipeStack;
