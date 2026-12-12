// Micro interaction: a toggle switch whose knob moves with a spring and squashes while pressed.
// Real semantics: a <button role="switch" aria-checked>, so keyboard and screen readers just work.
import { useState } from 'react';
import { motion } from 'motion/react';

export function SpringSwitch({ label, defaultOn = false, onChange }: { label: string; defaultOn?: boolean; onChange?: (on: boolean) => void }) {
  const [on, setOn] = useState(defaultOn);
  const toggle = () => { setOn(!on); onChange?.(!on); };
  return (
    <button type="button" role="switch" aria-checked={on} aria-label={label} onClick={toggle}
      style={{ width: 56, height: 32, borderRadius: 999, padding: 4, border: 0, display: 'flex',
        justifyContent: on ? 'flex-end' : 'flex-start', background: on ? '#22c55e' : '#3f3f46', transition: 'background 200ms' }}>
      <motion.span layout transition={{ type: 'spring', stiffness: 700, damping: 30 }}
        whileTap={{ scaleX: 1.25, scaleY: 0.85 }}
        style={{ width: 24, height: 24, borderRadius: 999, background: '#fff', display: 'block' }} />
    </button>
  );
}
export default SpringSwitch;
