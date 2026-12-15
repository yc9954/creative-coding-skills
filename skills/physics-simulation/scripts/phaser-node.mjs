// Phaser 4 in Node: a jsdom window, jsdom's <canvas>/<img> backed by @napi-rs/canvas, and a game
// loop that never ticks by itself (requestAnimationFrame is a no-op), so the caller steps it:
//   const { Phaser, makeGame } = await setupPhaser();
//   const game = await makeGame({ type: Phaser.CANVAS, width, height, scene, ... });
//   game.stepFrame()  -> one game step at a fixed 1000/60 ms (update + physics + render)
// type Phaser.CANVAS draws real pixels with Phaser's own CanvasRenderer (read them with
// game.canvas.getContext('2d').getImageData); type Phaser.HEADLESS runs scenes, physics and tweens
// with no renderer at all.
import { JSDOM } from 'jsdom';

let cached = null;
export async function setupPhaser() {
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
