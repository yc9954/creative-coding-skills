// OCR images with Tesseract.js in Node, fully offline: the English LSTM model comes from the
// @tesseract.js-data/eng npm package (not the CDN) and nothing is cached to disk.
// usage: node ocr_poster.mjs <out.json> <name>=<image.png> ...
// Writes {passes: {name: {ms, confidence, words: [{text, confidence (0..100), bbox {x0,y0,x1,y1}}]}}}.
import { createWorker } from 'tesseract.js';
import eng from '@tesseract.js-data/eng';
import { writeFileSync } from 'node:fs';

const [out, ...jobs] = process.argv.slice(2);
const worker = await createWorker('eng', 1 /* OEM 1 = LSTM only */, {
  langPath: eng.langPath, gzip: eng.gzip, cacheMethod: 'none',
});
const passes = {};
for (const job of jobs) {
  const [name, img] = job.split('=');
  const t0 = Date.now();
  // blocks: true is needed in v6+ to get per-word boxes; text alone does not include them
  const { data } = await worker.recognize(img, {}, { blocks: true });
  const words = [];
  for (const b of data.blocks ?? []) for (const p of b.paragraphs) for (const l of p.lines)
    for (const w of l.words) words.push({ text: w.text, confidence: w.confidence, bbox: w.bbox });
  passes[name] = { ms: Date.now() - t0, confidence: data.confidence, words };
  console.log(`  ${name}: ${words.length} words in ${passes[name].ms} ms, mean confidence ${data.confidence}`);
}
writeFileSync(out, JSON.stringify({ passes }, null, 1));
await worker.terminate();
