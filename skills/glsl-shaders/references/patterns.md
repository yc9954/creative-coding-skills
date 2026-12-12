# Patterns: coordinates, polar, kaleidoscope, tiling/repetition, Truchet, motion

All GLSL blocks here are compiled together (ES 1.00 + 3.00) by `scripts/verify.sh`.

## Coordinate setups (ShaderToy `fragCoord` is in pixels, origin bottom-left, centres at +0.5)

```glsl
vec2 uv01(vec2 fragCoord){ return fragCoord/iResolution.xy; }                           // [0,1]^2, stretched
vec2 uvCentered(vec2 fragCoord){ return (fragCoord - 0.5*iResolution.xy)/iResolution.y; } // y in [-0.5,0.5], aspect-correct
vec2 uvUnit(vec2 fragCoord){ return (2.0*fragCoord - iResolution.xy)/min(iResolution.x, iResolution.y); } // short side in [-1,1]
```
Pixel size for AA in `uvCentered` units: `1.0/iResolution.y`. Flip y (`uv.y = 1.0 - uv.y`) only when
matching an image/texture convention whose origin is top-left.

## Polar coordinates and kaleidoscope

```glsl
vec2 toPolar(vec2 p){ return vec2(length(p), atan(p.y, p.x)); }      // (r, angle in [-pi, pi])
vec2 fromPolar(vec2 rp){ return rp.x*vec2(cos(rp.y), sin(rp.y)); }
vec2 kaleido(vec2 p, float n){                                       // n mirrored wedges
  float w = 6.28318/n;
  float a = mod(atan(p.y, p.x), w);
  a = abs(a - 0.5*w);
  return length(p)*vec2(cos(a), sin(a));
}
vec2 polarRepeat(vec2 p, float n){                                   // n rotated copies (no mirror)
  float w = 6.28318/n;
  float a = mod(atan(p.y, p.x) + 0.5*w, w) - 0.5*w;
  return length(p)*vec2(cos(a), sin(a));
}
```
`atan(y, x)` with two arguments is the full-circle version (GLSL has no `atan2`).
`atan(0.0, 0.0)` is undefined — avoid the exact centre or add a tiny epsilon.

## Tiling / grid repetition

```glsl
// returns local coords in [-0.5,0.5] (xy) and integer cell id (zw)
vec4 grid(vec2 p, float scale){ vec2 q = p*scale; vec2 id = floor(q); return vec4(fract(q) - 0.5, id); }
vec2 brickOffset(vec2 q){ q.x += 0.5*mod(floor(q.y), 2.0); return q; }  // stagger alternate rows
vec2 mirrorTile(vec2 q){ vec2 m = mod(floor(q), 2.0); vec2 f = fract(q); return mix(f, 1.0 - f, m); } // seamless mirrored tiles
float hashCell(vec2 id){ return fract(sin(dot(id, vec2(41.3, 289.1)))*43758.5453); }
```
- Drawing a shape per cell: evaluate the SDF in local coords; shapes larger than the cell get
  cut at cell borders — check neighbours (3x3 loop) if they overlap.
- Hexagonal grids: two offset rectangular grids, pick the nearer centre.
- Integer `%` and bit ops are ES 3.00 only: use `mod(x, 2.0)` for parity, `floor` for ids.

## Truchet tiles

Each cell randomly picks one of two mirror states of a tile; arcs connect across cells.
Full version with AA and stripes: `examples/truchet.frag`.

```glsl
float truchetArcs(vec2 p, float scale){            // returns distance to the arcs (tile units)
  vec2 q = p*scale;
  vec2 id = floor(q), f = fract(q) - 0.5;
  if (hashCell(id) < 0.5) f.x = -f.x;
  return min(abs(length(f - 0.5) - 0.5), abs(length(f + 0.5) - 0.5));
}
```

## Shaping functions (motion and easing)

```glsl
float easeInOutCubic(float x){ return x < 0.5 ? 4.0*x*x*x : 1.0 - pow(-2.0*x + 2.0, 3.0)/2.0; }
float pulse(float c, float w, float x){ return smoothstep(c - w, c, x) - smoothstep(c, c + w, x); }
float sawtooth(float x){ return fract(x); }
float triangleWave(float x){ return abs(fract(x) - 0.5)*2.0; }
float loopT(float seconds){ return fract(iTime/seconds); }           // seamless loop phase 0..1
vec2 circularPath(float phase){ return vec2(cos(6.28318*phase), sin(6.28318*phase)); } // loopable motion
```
For a perfectly looping GIF/video: make every time input periodic in `loopT(L)`
(e.g. sample noise on a circle: `snoise(vec3(p, 0.0) + vec3(circularPath(loopT(L)), 0.0))`).

## Moiré / lines / rings quick recipes
- Rings: `0.5 + 0.5*cos(k*length(p) - t)`; stripes: `smoothstep(0.5 - px*k, 0.5 + px*k, fract(p.x*k))`.
- Iso-lines of any scalar field `f`: `abs(fract(f*n) - 0.5)` with AA width `n*px*|grad f|`.
