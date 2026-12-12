// Scroll reveal: words go from dim to full opacity as the paragraph scrolls through the viewport.
// GSAP ScrollTrigger with scrub ties progress to scroll position (no time-based playback).
import { useRef } from 'react';
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { useGSAP } from '@gsap/react';

gsap.registerPlugin(ScrollTrigger, useGSAP);

export function ScrollWords({ text, dim = 0.15, onTimeline }: { text: string; dim?: number; onTimeline?: (tl: gsap.core.Timeline) => void }) {
  const root = useRef<HTMLParagraphElement>(null);
  useGSAP(() => {
    const mm = gsap.matchMedia();
    mm.add({ motion: '(prefers-reduced-motion: no-preference)', reduce: '(prefers-reduced-motion: reduce)' }, (ctx) => {
      if (ctx.conditions?.reduce) return;                  // reduced motion: text simply stays readable
      const tl = gsap.timeline({
        scrollTrigger: { trigger: root.current, start: 'top 80%', end: 'bottom 40%', scrub: true },
      });
      tl.fromTo('.w', { opacity: dim }, { opacity: 1, ease: 'none', stagger: 0.1 });
      onTimeline?.(tl);
    });
    return () => mm.revert();
  }, { scope: root });
  return (
    <p ref={root}>
      {text.split(' ').map((w, i) => <span key={i} className="w">{w} </span>)}
    </p>
  );
}
export default ScrollWords;
