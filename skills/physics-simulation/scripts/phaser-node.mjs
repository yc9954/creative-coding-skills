// Phaser 4 in Node: a jsdom window, jsdom's <canvas>/<img> backed by @napi-rs/canvas, and a game
// loop that never ticks by itself (requestAnimationFrame is a no-op), so the caller steps it:
//   const { Phaser, makeGame } = await setupPhaser();
//   const game = await makeGame({ type: Phaser.CANVAS, width, height, scene, ... });
//   game.stepFrame()  -> one game step at a fixed 1000/60 ms (update + physics + render)
// type Phaser.CANVAS draws real pixels with Phaser's own CanvasRenderer (read them with
// game.canvas.getContext('2d').getImageData); type Phaser.HEADLESS runs scenes, physics and tweens
// with no renderer at all. Pass setupPhaser({ createGL }) with headless-gl's default export (the `gl`
// package) and type Phaser.WEBGL draws with Phaser's WebGLRenderer instead; read pixels with
// game.renderer.gl.readPixels (rows bottom-up). The first call decides: the result is cached.
import { JSDOM } from 'jsdom';

let cached = null;
export async function setupPhaser({ createGL } = {}) {
  if (cached) return cached;
  // resources: 'usable' lets jsdom decode the data-URI PNGs Phaser uses for its default textures.
  const dom = new JSDOM('<!doctype html><html><body></body></html>', { url: 'http://localhost/', resources: 'usable' });
  const w = dom.window;
  w.requestAnimationFrame = () => 0;            // no automatic loop: we call game.step ourselves
  w.cancelAnimationFrame = () => {};
  w.focus = () => {};                           // jsdom: "Not implemented: Window's focus()"
  // Phaser's Features.canvas only checks that this constructor exists on window.
  w.CanvasRenderingContext2D ??= function CanvasRenderingContext2D() {};
  for (const k of ['window', 'document', 'navigator', 'screen', 'location', 'Image', 'HTMLElement', 'Element', 'Node',
    'HTMLCanvasElement', 'HTMLImageElement', 'HTMLVideoElement', 'HTMLAudioElement', 'CanvasRenderingContext2D'])
    Object.defineProperty(globalThis, k, { value: k === 'window' ? w : w[k], configurable: true, writable: true });
  if (createGL) installWebGL(w, createGL);   // before Phaser loads: Features.webGL is tested at import time
  globalThis.requestAnimationFrame = w.requestAnimationFrame;
  globalThis.cancelAnimationFrame = w.cancelAnimationFrame;
  const Phaser = (await import('phaser')).default;

  async function makeGame(config) {
    const game = new Phaser.Game({ banner: false, audio: { noAudio: true }, autoFocus: false, ...config });
    await new Promise((resolve) => game.events.once('ready', resolve));
    const dt = 1000 / 60;
    let t = 0;
    game.stepFrame = () => {
      t += dt;
      if (game.config.renderType === Phaser.HEADLESS) game.headlessStep(t, dt);
      else game.step(t, dt);
    };
    return game;
  }
  cached = { Phaser, makeGame, window: w };
  return cached;
}

// jsdom's <canvas> has no WebGL. Hand Phaser a headless-gl context of the canvas's size instead, one per
// canvas element, with preserveDrawingBuffer so readPixels after a step sees the frame. headless-gl's
// drawing buffer does not follow later canvas.width/height changes: give the game its final size up front.
function installWebGL(w, createGL) {
  const get2d = w.HTMLCanvasElement.prototype.getContext;
  const glOf = new WeakMap();
  w.HTMLCanvasElement.prototype.getContext = function (type, opts) {
    if (type !== 'webgl' && type !== 'experimental-webgl') return get2d.call(this, type, opts);
    if (!glOf.has(this)) {
      const gl = createGL(Math.max(1, this.width), Math.max(1, this.height),
        { ...(opts || {}), antialias: false, preserveDrawingBuffer: true });
      if (gl) Object.defineProperty(gl, 'canvas', { value: this });
      glOf.set(this, gl);
    }
    return glOf.get(this);
  };
  // Phaser checks `gl instanceof WebGLRenderingContext` before it maps the VAO and instancing extensions
  // onto the context (gl.bindVertexArray etc.), so the global must be headless-gl's own class.
  const probe = createGL(1, 1);
  if (!probe) throw new Error('headless-gl gave no context: it needs an X display (run under xvfb-run)');
  w.WebGLRenderingContext = probe.constructor;
  probe.getExtension('STACKGL_destroy_context').destroy();
  globalThis.WebGLRenderingContext = w.WebGLRenderingContext;
}
