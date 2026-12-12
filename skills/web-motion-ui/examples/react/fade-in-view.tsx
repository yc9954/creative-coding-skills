// Animated content: fade + rise once the element enters the viewport. No library: IntersectionObserver
// toggles a data attribute, CSS does the transition (works with SSR; content is visible without JS
// because the hidden state is only applied after hydration sets data-armed).
import { useEffect, useRef, type ReactNode } from 'react';

const css = `[data-armed="true"][data-shown="false"]{opacity:0;transform:translateY(24px)}
[data-armed]{transition:opacity .6s cubic-bezier(.22,1,.36,1),transform .6s cubic-bezier(.22,1,.36,1)}
@media (prefers-reduced-motion: reduce){[data-armed]{transition:none;transform:none!important}}`;

export function FadeInView({ children, threshold = 0.2, delayMs = 0 }: { children: ReactNode; threshold?: number; delayMs?: number }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const el = ref.current;
    if (!el || typeof IntersectionObserver === 'undefined') return;
    el.dataset.armed = 'true'; el.dataset.shown = 'false';
    const io = new IntersectionObserver(([e]) => {
      if (e.isIntersecting) { el.dataset.shown = 'true'; io.disconnect(); }
    }, { threshold });
    io.observe(el);
    return () => io.disconnect();
  }, [threshold]);
  return (
    <div ref={ref} style={{ transitionDelay: `${delayMs}ms` }}>
      <style>{css}</style>
      {children}
    </div>
  );
}
export default FadeInView;
