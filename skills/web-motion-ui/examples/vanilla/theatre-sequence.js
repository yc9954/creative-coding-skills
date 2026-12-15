// Theatre.js (@theatre/core) keyframes without the studio editor.
// buildState() writes a saved project state (the JSON that studio exports, definitionVersion 0.4.0)
// from a short keyframe list, so a sequence can be authored in code, committed and played back with
// @theatre/core alone. The core package is passed in, so this file has no import of its own:
//   import * as core from '@theatre/core';   // browser / bundler
//   const scene = createScene(core, buildState(TRACKS));
//   scene.sheet.sequence.play({ iterationCount: Infinity });
//   scene.obj.onValuesChange((v) => drawScene(ctx, v, w, h));
// Saved-state layout read from @theatre/core 0.7.2 (dist/index.js): sheetsById[sheet].sequence
// .tracksByObject[object] = { trackIdByPropPath: { '["x"]': id }, trackData: { id: { type:
// 'BasicKeyframedTrack', keyframes: [{ id, position, value, connectedRight, handles, type }] } } }.
// Between two keyframes the curve is cubic-bezier(left.handles[2], left.handles[3],
// right.handles[0], right.handles[1]); connectedRight: false holds the left value until the next key.

export const SHEET = 'Main';
export const OBJECT = 'Dot';

/** One entry per prop. ease: [x1, y1, x2, y2] for the segment that starts at this key, or 'hold'. */
export const TRACKS = {
  x: [{ t: 0, v: 60, ease: [0, 0, 1, 1] }, { t: 2, v: 420, ease: [0, 0, 1, 1] }, { t: 4, v: 60 }],
  y: [{ t: 0, v: 200, ease: [0.42, 0, 0.58, 1] }, { t: 1, v: 60, ease: [0.42, 0, 0.58, 1] },
      { t: 2, v: 200, ease: [0.42, 0, 0.58, 1] }, { t: 3, v: 60, ease: [0.42, 0, 0.58, 1] }, { t: 4, v: 200 }],
  size: [{ t: 0, v: 14, ease: 'hold' }, { t: 1.5, v: 26, ease: 'hold' }, { t: 3, v: 18, ease: 'hold' }],
};
export const LENGTH = 4;

export function buildState(tracks = TRACKS, { length = LENGTH, sheet = SHEET, object = OBJECT } = {}) {
  const trackIdByPropPath = {}, trackData = {};
  for (const [prop, keys] of Object.entries(tracks)) {
    const id = `track-${prop}`;
    trackIdByPropPath[JSON.stringify([prop])] = id;         // path to the prop, JSON-encoded
    trackData[id] = {
      type: 'BasicKeyframedTrack',
      keyframes: keys.map((k, i) => {
        const prev = keys[i - 1], hold = k.ease === 'hold' || !k.ease;
        const [x1, y1] = hold ? [0.5, 0.5] : k.ease;
        const [, , x2, y2] = prev && Array.isArray(prev.ease) ? prev.ease : [0, 0, 0.5, 0.5];
        // handles = [in-x, in-y, out-x, out-y]; in-handle shapes the segment arriving here
        return { id: `${prop}-${i}`, position: k.t, value: k.v, connectedRight: !hold, handles: [x2, y2, x1, y1] };
      }),
    };
  }
  return {
    sheetsById: { [sheet]: { staticOverrides: { byObject: {} }, sequence: {
      type: 'PositionalSequence', length, subUnitsPerUnit: 30, tracksByObject: { [object]: { trackIdByPropPath, trackData } } } } },
    definitionVersion: '0.4.0', revisionHistory: [],
  };
}

export function createScene(core, state, name = 'Theatre keyframe demo') {
  const project = core.getProject(name, { state });
  const sheet = project.sheet(SHEET);
  const obj = sheet.object(OBJECT, {
    x: core.types.number(240, { range: [0, 480] }),
    y: core.types.number(130, { range: [0, 260] }),
    size: core.types.number(16, { range: [4, 40] }),
  });
  return { project, sheet, obj };
}

/** Reference curve: y of CSS cubic-bezier(x1,y1,x2,y2) at x, by bisection on x(s). */
export function cubicBezierY(x1, y1, x2, y2, x) {
  const B = (a, b, s) => 3 * (1 - s) * (1 - s) * s * a + 3 * (1 - s) * s * s * b + s * s * s;
  let lo = 0, hi = 1;
  for (let i = 0; i < 60; i++) { const m = (lo + hi) / 2; if (B(x1, x2, m) < x) lo = m; else hi = m; }
  return B(y1, y2, (lo + hi) / 2);
}

/** Value the track should have at time t, computed from TRACKS without Theatre. */
export function expectedAt(keys, t) {
  if (t <= keys[0].t) return keys[0].v;
  for (let i = 0; i < keys.length - 1; i++) {
    const a = keys[i], b = keys[i + 1];
    if (t >= a.t && t < b.t) {
      if (a.ease === 'hold' || !a.ease) return a.v;
      const p = cubicBezierY(...a.ease, (t - a.t) / (b.t - a.t));
      return a.v + (b.v - a.v) * p;
    }
  }
  return keys[keys.length - 1].v;
}

export function drawScene(ctx, v, w, h, trail = []) {
  ctx.fillStyle = '#0d1117'; ctx.fillRect(0, 0, w, h);
  ctx.strokeStyle = 'rgba(148,163,184,0.35)'; ctx.lineWidth = 1.5; ctx.beginPath();
  trail.forEach((p, i) => (i ? ctx.lineTo(p.x, p.y) : ctx.moveTo(p.x, p.y))); ctx.stroke();
  const hue = 190 + (v.x / w) * 140;
  ctx.fillStyle = `hsl(${hue.toFixed(1)} 85% 62%)`;
  ctx.beginPath(); ctx.arc(v.x, v.y, v.size, 0, Math.PI * 2); ctx.fill();
}
