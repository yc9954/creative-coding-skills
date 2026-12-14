// picogl.js (WebGL2) particle swirl: transform feedback updates 20k particles on the GPU (ping-pong
// buffers, RASTERIZER_DISCARD), then one instanced draw renders them as additive soft quads.
// The render pass reads its per-frame values from a std140 uniform block built with createUniformBuffer.
// Shared by index.html (browser) and check-picogl.mjs (Node, recording stub; draws nothing).
//   const sim = await createParticles(PicoGL, canvas, { count: 20000, seed: 7 }); sim.frame(t);

export const UPDATE_VS = `#version 300 es
layout(location = 0) in vec2 aPos;
layout(location = 1) in vec2 aVel;
uniform float uTime;
uniform float uDt;
out vec2 vPos;
out vec2 vVel;
void main() {
  vec2 p = aPos;
  float r = length(p);
  vec2 swirl = vec2(-p.y, p.x) * (0.6 / (0.15 + r));            // orbit, faster near the centre
  vec2 flow = 0.25 * vec2(sin(3.0 * p.y + uTime), cos(3.0 * p.x - uTime));
  vec2 v = aVel * 0.96 + (swirl + flow - 0.8 * p) * uDt;         // damping + pull back to the middle
  vPos = p + v * uDt;
  vVel = v;
}`;

export const UPDATE_FS = `#version 300 es
precision highp float;
out vec4 fragColor;
void main() { fragColor = vec4(0.0); }`;   // never runs: rasterizer discard is on during the update

export const RENDER_VS = `#version 300 es
layout(location = 0) in vec2 aCorner;     // per vertex: 6 corners of a quad
layout(location = 1) in vec2 aPos;        // per instance
layout(location = 2) in vec2 aVel;        // per instance
uniform Frame {
  vec4 tint;
  vec2 resolution;
  float pointSize;
  float time;
};
out vec2 vUv;
out float vSpeed;
void main() {
  vUv = aCorner;
  vSpeed = length(aVel);
  vec2 aspect = vec2(resolution.y / resolution.x, 1.0);
  gl_Position = vec4((aPos + aCorner * pointSize) * aspect, 0.0, 1.0);
}`;

export const RENDER_FS = `#version 300 es
precision highp float;
uniform Frame {
  vec4 tint;
  vec2 resolution;
  float pointSize;
  float time;
};
in vec2 vUv;
in float vSpeed;
out vec4 fragColor;
void main() {
  float d = dot(vUv, vUv);
  if (d > 1.0) discard;
  float a = (1.0 - d) * (1.0 - d);
  vec3 slow = tint.rgb, fast = vec3(1.0, 0.85, 0.55);
  fragColor = vec4(mix(slow, fast, clamp(vSpeed * 1.5, 0.0, 1.0)) * a * tint.a, 1.0);
}`;

function mulberry32(seed) {
  return () => { seed |= 0; seed = (seed + 0x6d2b79f5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}

export async function createParticles(PicoGL, canvas, { count = 20000, seed = 7, dt = 1 / 60 } = {}) {
  const app = PicoGL.createApp(canvas).clearColor(0.03, 0.03, 0.05, 1.0);
  app.enable(PicoGL.BLEND).blendFunc(PicoGL.ONE, PicoGL.ONE);     // additive glow

  const [update, render] = await app.createPrograms(
    [UPDATE_VS, UPDATE_FS, { transformFeedbackVaryings: ['vPos', 'vVel'] }],   // SEPARATE_ATTRIBS by default
    [RENDER_VS, RENDER_FS],
  );

  const rand = mulberry32(seed);
  const pos = new Float32Array(count * 2), vel = new Float32Array(count * 2);
  for (let i = 0; i < count; i++) {
    const a = rand() * Math.PI * 2, r = 0.2 + 0.7 * Math.sqrt(rand());
    pos[2 * i] = r * Math.cos(a); pos[2 * i + 1] = r * Math.sin(a);
  }
  // Two buffer pairs: frame k reads pair k%2 and writes the other one.
  const posBuf = [app.createVertexBuffer(PicoGL.FLOAT, 2, pos), app.createVertexBuffer(PicoGL.FLOAT, 2, count * 2)];
  const velBuf = [app.createVertexBuffer(PicoGL.FLOAT, 2, vel), app.createVertexBuffer(PicoGL.FLOAT, 2, count * 2)];
  const corners = app.createVertexBuffer(PicoGL.FLOAT, 2, new Float32Array([-1, -1, 1, -1, 1, 1, -1, -1, 1, 1, -1, 1]));

  const updateCall = [0, 1].map((i) => {
    const vao = app.createVertexArray().vertexAttributeBuffer(0, posBuf[i]).vertexAttributeBuffer(1, velBuf[i]);
    const tf = app.createTransformFeedback().feedbackBuffer(0, posBuf[1 - i]).feedbackBuffer(1, velBuf[1 - i]);
    return app.createDrawCall(update, vao).transformFeedback(tf).primitive(PicoGL.POINTS);
  });
  const frameUB = app.createUniformBuffer([PicoGL.FLOAT_VEC4, PicoGL.FLOAT_VEC2, PicoGL.FLOAT, PicoGL.FLOAT]);
  const renderCall = [0, 1].map((i) => {
    const vao = app.createVertexArray().vertexAttributeBuffer(0, corners)
      .instanceAttributeBuffer(1, posBuf[i]).instanceAttributeBuffer(2, velBuf[i]);
    return app.createDrawCall(render, vao).uniformBlock('Frame', frameUB);
  });

  let cur = 0;
  return {
    app, frameUB, count,
    frame(time) {
      app.enable(PicoGL.RASTERIZER_DISCARD);
      updateCall[cur].uniform('uTime', time).uniform('uDt', dt).draw();
      app.disable(PicoGL.RASTERIZER_DISCARD);
      cur = 1 - cur;                                                  // the freshly written pair
      frameUB.set(0, new Float32Array([0.25, 0.45, 0.9, 0.35]))
        .set(1, new Float32Array([app.width, app.height]))
        .set(2, 0.006).set(3, time).update();
      app.clear();
      renderCall[cur].draw();
    },
  };
}
