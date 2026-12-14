// A sketch in Fragment's format (https://github.com/raphaelameaume/fragment, MIT): named exports
// props / init / resize / update / rendering / duration / fps / name / filenamePattern.
// Our own design: rings of rotated tiles driven by `playhead` (0..1); every shape is a function of
// its continuous slot position, so the loop has no jump.
// Run it for real with `npx fragment fragment_sketch.js`; headless here with fragment_shim.mjs.

export let props = {
  background: { value: '#101418' },
  ink: { value: '#f2c14e' },
  accent: { value: '#e4572e' },
  count: { value: 18, params: { min: 3, max: 48, step: 1 } },
  rings: { value: 4, params: { min: 1, max: 8, step: 1 } },
  shape: { value: 'square', params: { options: ['square', 'circle'] } },
};

export let rendering = '2d';
export let duration = 4;          // seconds; enables playhead / playcount / frame in update
export let fps = 30;
export let name = 'Looping tile ring';
export let filenamePattern = ({ filename, props }) => `${filename}-${props.shape.value}-${props.count.value}`;

let cx = 0, cy = 0, radius = 0;

export let init = ({ width, height }) => {
  // whatever init returns is spread into the later hooks
  return { seedPhase: 0.25 };
};

export let resize = ({ width, height }) => {
  cx = width / 2; cy = height / 2; radius = Math.min(width, height) * 0.42;
};

export let update = ({ context, width, height, playhead, seedPhase }) => {
  const p = props;
  context.fillStyle = p.background.value;
  context.fillRect(0, 0, width, height);
  const turn = Math.PI * 2;
  for (let r = 0; r < p.rings.value; r++) {
    const rr = radius * (1 - r / (p.rings.value + 0.5));
    // n is a multiple of 3 and each tile advances 3 slots per loop, so at playhead 1 every tile sits
    // where a tile of the same colour was at playhead 0: frame 0 follows the last frame with no jump
    const n = 3 * Math.max(1, Math.round((p.count.value * (1 - r / (p.rings.value + 1))) / 3));
    const dir = r % 2 ? -1 : 1;
    for (let i = 0; i < n; i++) {
      const k = i + dir * 3 * playhead;                      // continuous slot position
      const a = (k / n) * turn;
      const wave = 0.5 + 0.5 * Math.sin(turn * (2 * k / n + seedPhase * r));
      const s = rr * (turn / n) * (0.18 + 0.22 * wave);
      context.save();
      context.translate(cx + Math.cos(a) * rr, cy + Math.sin(a) * rr);
      context.rotate(a + wave * Math.PI / 2);
      context.fillStyle = (i + r) % 3 === 0 ? p.accent.value : p.ink.value;
      if (p.shape.value === 'circle') {
        context.beginPath(); context.arc(0, 0, s, 0, turn); context.fill();
      } else {
        context.fillRect(-s, -s, 2 * s, 2 * s);
      }
      context.restore();
    }
  }
};
