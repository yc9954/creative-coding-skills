// Full-section WebGL background with OGL: one fullscreen triangle + a ShaderToy-style fragment.
// Handles: DPR cap, ResizeObserver, pausing when off-screen (IntersectionObserver), a single still frame
// for prefers-reduced-motion, pointer uniform, and full cleanup (rAF, observers, WebGL context).
import { useEffect, useRef } from 'react';
import { Renderer, Program, Mesh, Triangle } from 'ogl';
import { wrapFragment, FULLSCREEN_VERTEX } from '../lib/shader-wrap';

type Props = { fragment: string; maxDpr?: number; timeScale?: number; className?: string; fixedTime?: number };

export function ShaderBackdrop({ fragment, maxDpr = 1.5, timeScale = 1, className, fixedTime }: Props) {
  const host = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const el = host.current;
    if (!el) return;
    const reduce = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
    const renderer = new Renderer({ dpr: Math.min(window.devicePixelRatio || 1, maxDpr), alpha: false, antialias: false });
    const gl = renderer.gl;
    el.appendChild(gl.canvas as HTMLCanvasElement);
    Object.assign((gl.canvas as HTMLCanvasElement).style, { position: 'absolute', inset: '0', width: '100%', height: '100%' });
    const program = new Program(gl, {
      vertex: FULLSCREEN_VERTEX, fragment: wrapFragment(fragment),
      uniforms: { iTime: { value: fixedTime ?? 0 }, iResolution: { value: [1, 1, 1] }, iMouse: { value: [0, 0, 0, 0] } },
    });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    const draw = () => renderer.render({ scene: mesh });
    const resize = () => {
      const w = el.clientWidth || 1, h = el.clientHeight || 1;
      renderer.setSize(w, h);
      program.uniforms.iResolution.value = [gl.drawingBufferWidth, gl.drawingBufferHeight, 1];
      draw();
    };
    const ro = typeof ResizeObserver !== 'undefined' ? new ResizeObserver(resize) : null;
    ro?.observe(el); resize();

    const onMove = (e: PointerEvent) => {
      const r = el.getBoundingClientRect(), d = renderer.dpr;
      program.uniforms.iMouse.value = [(e.clientX - r.left) * d, (r.bottom - e.clientY) * d, 0, 0]; // GL y is up
    };
    window.addEventListener('pointermove', onMove, { passive: true });

    let raf = 0, visible = true; const t0 = performance.now();
    const loop = (now: number) => {
      raf = 0;
      if (!visible) return;                                  // stop the loop when off-screen
      program.uniforms.iTime.value = fixedTime ?? ((now - t0) / 1000) * timeScale;
      draw();
      raf = requestAnimationFrame(loop);
    };
    const io = typeof IntersectionObserver !== 'undefined'
      ? new IntersectionObserver(([e]) => { visible = e.isIntersecting; if (visible && !raf && !reduce) raf = requestAnimationFrame(loop); })
      : null;
    io?.observe(el);
    if (!reduce && fixedTime === undefined) raf = requestAnimationFrame(loop);   // reduced motion: keep the still from resize()

    return () => {
      cancelAnimationFrame(raf); ro?.disconnect(); io?.disconnect();
      window.removeEventListener('pointermove', onMove);
      gl.getExtension('WEBGL_lose_context')?.loseContext();   // browsers cap live contexts (~16)
      (gl.canvas as HTMLCanvasElement).remove();
    };
  }, [fragment, maxDpr, timeScale, fixedTime]);
  // the server renders only the sized container; the canvas is client-only (SSR safe)
  return <div ref={host} className={className} aria-hidden="true" style={{ position: 'absolute', inset: 0, overflow: 'hidden' }} />;
}
export default ShaderBackdrop;
