// Web Audio PannerNode math in plain JS (no AudioContext needed): azimuth of a source relative to the
// listener, the 'equalpower' panning gains, and the three distance models. Mirrors the formulas used by the
// Web Platform Tests (webaudio/resources/panner-formulas.js) and MDN's distanceModel page.
// Used by spatial-audio.html (to display expected gains) and tested in Node by test_spatial_math.mjs.
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const scale = (a, s) => [a[0] * s, a[1] * s, a[2] * s];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const norm = (a) => { const l = Math.hypot(...a); return l > 0 ? scale(a, 1 / l) : [0, 0, 0]; };

// Listener defaults in Web Audio: position 0,0,0, forward 0,0,-1, up 0,1,0. Returns degrees, 0 = ahead,
// +90 = right, -90 = left, +-180 = behind. Elevation is ignored (as in equal-power panning).
export function azimuthDeg(source, listener = [0, 0, 0], forward = [0, 0, -1], up = [0, 1, 0]) {
  const v = sub(source, listener);
  if (Math.hypot(...v) === 0) return 0;
  const right = norm(cross(forward, up)), upN = norm(cross(right, forward));
  const dir = norm(v);
  const proj = norm(sub(dir, scale(upN, dot(dir, upN))));
  let az = (180 / Math.PI) * Math.acos(Math.max(-1, Math.min(1, dot(proj, right))));
  if (dot(proj, norm(forward)) < 0) az = 360 - az;
  return (az >= 0 && az <= 270) ? 90 - az : 450 - az;
}

// 'equalpower' gains for a mono input: gL^2 + gR^2 = 1 at every azimuth (constant power).
export function equalPowerGains(azDeg, channels = 1) {
  let az = azDeg;
  if (az < -90) az = -180 - az; else if (az > 90) az = 180 - az;   // fold rear onto front
  let x;
  if (channels === 1) x = (az + 90) / 180;
  else x = az <= 0 ? (az + 90) / 90 : az / 90;                        // stereo input: two ranges
  return { gL: Math.cos((Math.PI / 2) * x), gR: Math.sin((Math.PI / 2) * x) };
}

export function distanceGain(model, d, { refDistance = 1, maxDistance = 10000, rolloffFactor = 1 } = {}) {
  if (model === 'linear') {
    const dc = Math.min(Math.max(d, refDistance), maxDistance);
    return 1 - rolloffFactor * (dc - refDistance) / (maxDistance - refDistance);
  }
  if (model === 'inverse') return refDistance / (refDistance + rolloffFactor * (Math.max(d, refDistance) - refDistance));
  if (model === 'exponential') return Math.pow(Math.max(d, refDistance) / refDistance, -rolloffFactor);
  throw new Error('unknown distance model ' + model);
}
