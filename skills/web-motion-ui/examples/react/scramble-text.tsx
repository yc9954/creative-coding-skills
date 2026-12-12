// Scramble / decrypt text: unrevealed characters cycle through seeded glyphs until the reveal front passes.
// Frame-driven (rAF counts frames), so the same seed always shows the same sequence.
import { useEffect, useState } from 'react';
import { scrambleAt, scrambleFrames } from '../lib/motion-math';

export function ScrambleText({ text, seed = 1, framesPerChar = 2, startFrame = 0 }: { text: string; seed?: number; framesPerChar?: number; startFrame?: number }) {
  const [frame, setFrame] = useState(startFrame);
  useEffect(() => {
    if (window.matchMedia?.('(prefers-reduced-motion: reduce)').matches) { setFrame(scrambleFrames(text, framesPerChar)); return; }
    let f = 0, id = 0;
    const end = scrambleFrames(text, framesPerChar);
    const tick = () => { setFrame(++f); if (f < end) id = requestAnimationFrame(tick); };
    id = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(id);              // cleanup: no setState after unmount
  }, [text, seed, framesPerChar]);
  return (
    <span aria-label={text} style={{ fontFamily: 'ui-monospace, monospace' }}>
      <span aria-hidden="true">{scrambleAt(text, frame, { seed, framesPerChar })}</span>
    </span>
  );
}
export default ScrambleText;
