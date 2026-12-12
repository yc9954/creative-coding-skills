// Text animation: split a heading into per-character spans and reveal them with a GSAP stagger.
// Accessible: the parent carries aria-label, the generated spans are aria-hidden.
// Original implementation (no SplitText plugin needed); for multi-line masks prefer GSAP SplitText.
import { useRef } from 'react';
import gsap from 'gsap';
import { useGSAP } from '@gsap/react';

gsap.registerPlugin(useGSAP);

type Props = {
  text: string;
  as?: 'h1' | 'h2' | 'p';
  stagger?: number;          // seconds between characters
  duration?: number;
  onTimeline?: (tl: gsap.core.Timeline) => void; // exposes the timeline (tests, scrubbing, replay)
};

export function SplitReveal({ text, as: Tag = 'h1', stagger = 0.03, duration = 0.6, onTimeline }: Props) {
  const root = useRef<HTMLHeadingElement>(null);
  useGSAP(() => {
    const reduce = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
    const tl = gsap.timeline({ paused: !!onTimeline });
    if (reduce) tl.from('.ch', { opacity: 0, duration: 0.2 });        // no movement, just a fade
    else tl.from('.ch', { yPercent: 110, opacity: 0, rotate: 6, duration, ease: 'power3.out', stagger });
    onTimeline?.(tl);
  }, { scope: root, dependencies: [text] });

  const words = text.split(' ');
  return (
    <Tag ref={root} aria-label={text} style={{ overflow: 'hidden' }}>
      {words.map((w, wi) => (
        <span key={wi} aria-hidden="true" style={{ display: 'inline-block', whiteSpace: 'nowrap' }}>
          {Array.from(w).map((c, ci) => (
            <span key={ci} className="ch" style={{ display: 'inline-block', willChange: 'transform' }}>{c}</span>
          ))}
          {wi < words.length - 1 ? ' ' : null}
        </span>
      ))}
    </Tag>
  );
}
export default SplitReveal;
