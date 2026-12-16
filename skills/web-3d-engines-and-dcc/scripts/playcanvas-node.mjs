// PlayCanvas engine in Node on headless WebGPU (Dawn, via webgpu-node.mjs).
// PlayCanvas asks for `navigator.gpu`, a canvas with getContext('webgpu') and a few window/document
// fields. Here the canvas context is a stand-in whose getCurrentTexture() is an ordinary GPU texture
// (RENDER_ATTACHMENT | COPY_SRC), so the frame PlayCanvas draws can be copied back and saved as PNG.
// The engine needs no glslang/twgsl for its built-in WGSL shaders (only GLSL user shaders need them).
import { getDevice, readTextureRGBA8 } from './webgpu-node.mjs';

export async function createPlayCanvasApp({ width, height, clear = [0.06, 0.07, 0.09], systems = [], handlers = [] }) {
  const g = await getDevice();
  if (!g) return null;
  let cfg = null, tex = null;
  const context = {
    configure(c) { cfg = c; tex = null; },
    unconfigure() {},
    getCurrentTexture() {
      tex ??= cfg.device.createTexture({ size: [width, height], format: cfg.format,
        usage: cfg.usage | GPUTextureUsage.COPY_SRC, viewFormats: cfg.viewFormats });
      return tex;
    },
  };
  const noop = () => {};
  const canvas = { width, height, clientWidth: width, clientHeight: height, style: {},
    addEventListener: noop, removeEventListener: noop,
    getContext: (type) => (type === 'webgpu' ? context : null),
    getBoundingClientRect: () => ({ left: 0, top: 0, width, height }) };
  // A fresh adapter for PlayCanvas (an adapter gives out one device); same backend and feature level.
  const gpu = { requestAdapter: (o = {}) => g.gpu.requestAdapter({ ...o, featureLevel: g.featureLevel }),
    getPreferredCanvasFormat: () => 'rgba8unorm', wgslLanguageFeatures: g.gpu.wgslLanguageFeatures };
  Object.defineProperty(globalThis.navigator, 'gpu', { value: gpu, configurable: true });
  globalThis.window ??= globalThis;
  Object.assign(globalThis, { devicePixelRatio: 1, location: { href: 'http://localhost/' },
    matchMedia: () => ({ matches: false, addEventListener: noop, removeEventListener: noop }),
    addEventListener: noop, removeEventListener: noop, requestAnimationFrame: () => 0, cancelAnimationFrame: noop });
  globalThis.document ??= { baseURI: 'http://localhost/', hidden: false, addEventListener: noop,
    removeEventListener: noop, createElement: () => ({ style: {}, getContext: () => null }) };

  const pc = await import('playcanvas');
  const device = await pc.createGraphicsDevice(canvas, { deviceTypes: ['webgpu'], antialias: false });
  const opts = new pc.AppOptions();
  opts.graphicsDevice = device;
  // extra systems/handlers are given by name, e.g. systems: ['AnimComponentSystem'], handlers: ['ContainerHandler']
  opts.componentSystems = [pc.RenderComponentSystem, pc.CameraComponentSystem, pc.LightComponentSystem, ...systems.map((n) => pc[n])];
  opts.resourceHandlers = handlers.map((n) => pc[n]);
  const app = new pc.AppBase(canvas);
  app.init(opts);
  app.start();
  return {
    pc, app, device, label: g.label,
    /** step the app by dt seconds (fires 'update' handlers) and draw one frame */
    frame(dt = 0) { app.update(dt); app.render(); },
    /** copy the last drawn frame back: tight RGBA8, row 0 = top */
    async read() {
      await cfg.device.queue.onSubmittedWorkDone();
      return readTextureRGBA8(cfg.device, context.getCurrentTexture(), width, height);
    },
    clear,
  };
}
