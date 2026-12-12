#!/usr/bin/env node
// Server-render every React example with react-dom/server (no DOM globals exist here, so any
// window/document access during render would throw) and assert the markup each one promises.
import assert from 'node:assert/strict';
import { createElement as h } from 'react';
import { renderToString } from 'react-dom/server';
import fs from 'node:fs';

assert.equal(typeof window, 'undefined');
const load = async (n) => (await import(`./.build/react/${n}.mjs`)).default;
const count = (s, re) => (s.match(re) || []).length;
const results = [];
const check = async (name, props, fn) => {
  const html = renderToString(h(await load(name), props));
  fn(html); results.push(`${name} (${html.length} B)`);
};

const TITLE = 'Hello motion';
await check('split-reveal', { text: TITLE }, (s) => {
  assert.match(s, /<h1[^>]*aria-label="Hello motion"/);
  assert.equal(count(s, /class="ch"/g), TITLE.replace(/ /g, '').length);   // one span per non-space char
  assert.equal(count(s, /aria-hidden="true"/g), 2);                         // one hidden wrapper per word
});
await check('scroll-words', { text: 'one two three four' }, (s) => assert.equal(count(s, /class="w"/g), 4));
await check('scramble-text', { text: 'ACCESS GRANTED', seed: 7 }, (s) => {
  assert.match(s, /aria-label="ACCESS GRANTED"/);
  const vis = s.match(/<span aria-hidden="true">([^<]*)<\/span>/)[1];
  assert.equal(vis.length, 14); assert.notEqual(vis, 'ACCESS GRANTED');     // frame 0 = scrambled, same length
});
await check('count-up', { to: 12840, prefix: '$' }, (s) => { assert.match(s, />\$<!-- -->0<\/span>|>\$0<\/span>/); assert.match(s, /tabular-nums/); });
await check('word-cycle', { words: ['fast', 'smooth', 'accessible'] }, (s) => { assert.match(s, /aria-live="polite"/); assert.match(s, />fast</); });
await check('blur-words', { text: 'Blur in by word' }, (s) => {
  assert.equal(count(s, /<span aria-hidden="true"/g), 4);
  assert.match(s, /opacity:0/); assert.match(s, /blur\(10px\)/);           // initial variant is server-rendered
});
await check('circular-label', { text: 'ROUND*TEXT*', radius: 60 }, (s) => {
  assert.equal(count(s, /translateX\(-50%\) rotate\(/g), 11);
  assert.match(s, /rotate\(32\.727deg\)/);                                // 360/11 * 1
});
await check('magnet', { children: h('button', null, 'Pull') }, (s) => assert.match(s, /data-testid="magnet-inner"[^>]*>.*<button>Pull<\/button>/));
await check('tilt-glare-card', { children: 'Card' }, (s) => { assert.match(s, /rotateX\(var\(--rx, 0deg\)\)/); assert.match(s, /radial-gradient/); });
await check('dock-bar', { items: [{ label: 'Home', icon: 'H' }, { label: 'Mail', icon: 'M' }, { label: 'Code', icon: 'C' }] }, (s) => {
  assert.match(s, /<nav aria-label="Dock"/); assert.equal(count(s, /<button aria-label=/g), 3); assert.match(s, /width:48px/);
});
await check('swipe-stack', { cards: ['A', 'B', 'C'].map((c) => h('div', null, c)) }, (s) => {
  assert.equal(count(s, /data-depth=/g), 3); assert.equal(count(s, /role="button"/g), 1);
});
const tiles = Array.from({ length: 9 }, (_, i) => ({ id: 't' + i, height: 120 + ((i * 53) % 140), color: '#333' }));
await check('masonry', { tiles, initialWidth: 960 }, (s) => {
  assert.equal(count(s, /position:absolute/g), 9);
  assert.match(s, /width:228px/);                                          // 4 columns: (960 - 48) / 4
});
await check('shader-backdrop', { fragment: 'void mainImage(out vec4 c, in vec2 f){ c = vec4(1.0); }' }, (s) => {
  assert.match(s, /aria-hidden="true"/); assert.doesNotMatch(s, /<canvas/);    // canvas is client-only
});
await check('spring-switch', { label: 'Dark mode', defaultOn: true }, (s) => { assert.match(s, /role="switch"/); assert.match(s, /aria-checked="true"/); });
await check('fade-in-view', { children: h('p', null, 'Visible without JS') }, (s) => {
  assert.match(s, /Visible without JS/); assert.doesNotMatch(s, /<div[^>]*data-armed/);   // hidden state only after hydration
});
const all = fs.readdirSync(new URL('./.build/react/', import.meta.url)).length;
assert.equal(results.length, all, 'every React example is server-rendered');
console.log(`ssr: ${results.length}/${all} components rendered with renderToString and passed markup assertions`);
console.log('   ' + results.join(', '));
