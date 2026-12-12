// Rotating words: one word at a time slides in/out with AnimatePresence (mode="wait" = exit before enter).
import { useEffect, useState } from 'react';
import { AnimatePresence, motion, useReducedMotion } from 'motion/react';

export function WordCycle({ words, interval = 2200, initialIndex = 0 }: { words: string[]; interval?: number; initialIndex?: number }) {
  const [i, setI] = useState(initialIndex);
  const reduce = useReducedMotion();
  useEffect(() => {
    const id = setInterval(() => setI((n) => (n + 1) % words.length), interval);
    return () => clearInterval(id);
  }, [words.length, interval]);
  const y = reduce ? 0 : 24;
  return (
    <span style={{ display: 'inline-flex', overflow: 'hidden', verticalAlign: 'bottom' }} aria-live="polite">
      <AnimatePresence mode="wait" initial={false}>
        <motion.span key={words[i]}
          initial={{ y, opacity: 0 }} animate={{ y: 0, opacity: 1 }} exit={{ y: -y, opacity: 0 }}
          transition={{ type: 'spring', stiffness: 400, damping: 32 }}
          style={{ display: 'inline-block' }}>
          {words[i]}
        </motion.span>
      </AnimatePresence>
    </span>
  );
}
export default WordCycle;
