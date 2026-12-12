// Count-up number that starts when scrolled into view (Motion's useInView = IntersectionObserver).
// tabular-nums keeps the width stable while digits change.
import { useEffect, useRef, useState } from 'react';
import { useInView } from 'motion/react';
import { countUpAt } from '../lib/motion-math';

export function CountUp({ to, from = 0, duration = 1.6, decimals = 0, prefix = '', suffix = '' }:
  { to: number; from?: number; duration?: number; decimals?: number; prefix?: string; suffix?: string }) {
  const ref = useRef<HTMLSpanElement>(null);
  const inView = useInView(ref, { once: true, margin: '0px 0px -10% 0px' });
  const [value, setValue] = useState(from);
  useEffect(() => {
    if (!inView) return;
    if (window.matchMedia?.('(prefers-reduced-motion: reduce)').matches) { setValue(to); return; }
    let id = 0; const t0 = performance.now();
    const tick = (now: number) => {
      const t = (now - t0) / (duration * 1000);
      setValue(countUpAt(t, from, to, decimals));
      if (t < 1) id = requestAnimationFrame(tick);
    };
    id = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(id);
  }, [inView, from, to, duration, decimals]);
  const fmt = value.toLocaleString('en-US', { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
  return <span ref={ref} style={{ fontVariantNumeric: 'tabular-nums' }}>{prefix}{fmt}{suffix}</span>;
}
export default CountUp;
