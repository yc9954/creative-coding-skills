// Blur-in by word with Motion variants: the parent staggers its children via delayChildren: stagger().
import { motion, stagger } from 'motion/react';

const parent = { hidden: {}, show: { transition: { delayChildren: stagger(0.08) } } };
const child = {
  hidden: { opacity: 0, filter: 'blur(10px)', y: 12 },
  show: { opacity: 1, filter: 'blur(0px)', y: 0, transition: { duration: 0.5, ease: [0.22, 1, 0.36, 1] as const } },
};

export function BlurWords({ text, once = true }: { text: string; once?: boolean }) {
  return (
    <motion.p aria-label={text} variants={parent} initial="hidden" whileInView="show" viewport={{ once, amount: 0.6 }}>
      {text.split(' ').map((w, i) => (
        <motion.span key={i} aria-hidden="true" variants={child} style={{ display: 'inline-block', marginRight: '0.25em' }}>{w}</motion.span>
      ))}
    </motion.p>
  );
}
export default BlurWords;
