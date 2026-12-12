// Circular text: each character rotated around a centre; the ring spins with a CSS animation
// (cheap: one transform on one element). Pauses for reduced motion via the media query below.
export function CircularLabel({ text, radius = 70, seconds = 18 }: { text: string; radius?: number; seconds?: number }) {
  const chars = Array.from(text);
  const step = 360 / chars.length;
  return (
    <div aria-label={text} role="img" className="ring" style={{ position: 'relative', width: radius * 2, height: radius * 2, animation: `ring-spin ${seconds}s linear infinite` }}>
      <style>{'@keyframes ring-spin{to{transform:rotate(360deg)}}@media (prefers-reduced-motion: reduce){.ring{animation:none!important}}'}</style>
      {chars.map((c, i) => (
        <span key={i} aria-hidden="true" style={{
          position: 'absolute', left: '50%', top: 0, height: radius * 2, transformOrigin: 'center',
          transform: `translateX(-50%) rotate(${(i * step).toFixed(3)}deg)`,
        }}>{c}</span>
      ))}
    </div>
  );
}
export default CircularLabel;
