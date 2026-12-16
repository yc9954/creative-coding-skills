# ML in the browser: TensorFlow.js, ml5.js, Teachable Machine, Tesseract.js

For webcam pose / hand / face tracking (MediaPipe, ml5 bodyPose / handPose, optical flow) use the
**computer-vision-input** skill; this file is about training and running your own small models.

## TensorFlow.js
- Layers API: `tf.sequential({layers: [tf.layers.dense({inputShape: [784], units: 32, activation: 'relu'}), ...]})`
  or functional `tf.model({inputs, outputs})`; the first layer needs `inputShape` without the batch size.
- Core API (`tf.matMul`, `tf.tanh`, `tf.sin`, `tf.sigmoid`, `tf.meshgrid`) is handy for CPPNs because the Layers
  API has no `sin` activation. `examples/cppn_tf.js` is the numpy CPPN ported 1:1; with the same weights the
  64x64 output matches numpy to 3e-6 (tfjs 4.22.0, CPU backend in Node).
- Memory: wrap per-frame maths in `tf.tidy(() => ...)` and `dispose()` returned tensors - the test prints
  `tensors alive=0`. `tf.browser.toPixels(tensor, canvas)` draws a float [h, w, 3] tensor.
- Backends: WebGL / WebGPU in browsers; in Node the pure-JS `cpu` backend works without native builds
  (slow - it prints a hint to install `@tensorflow/tfjs-node`).

## ml5.js 1.x (with p5.js 2.x)
- `ml5.neuralNetwork({task: 'regression' | 'classification', debug: true})`; `addData(inputs, outputs)`;
  `normalizeData()`; `train({epochs, batchSize}, whileTraining?, finished)`; `predict(input, cb)` /
  `classify(input, cb)`. In 1.x the callback receives the results only (`callback(result)`); regression results
  are `[{value, label}, ...]`. Names checked in the published `ml5@1.5.1` bundle (`API_CHECK=1`).
- `examples/ml5-regression-sketch.js`: hold keys 1-4 to record mouse -> preset pairs, press T to train, then the
  model drives size + hue continuously (Wekinator-style, in the browser). Not run here.
- Older docs/tutorials use 0.x signatures (`(error, results)` callbacks, `preload`) - check the version.

## Teachable Machine
- Train image / sound / pose classifiers in the browser, export a TF.js model (`model.json`, `metadata.json`,
  weights). Load with `@teachablemachine/image`: `await tmImage.load(modelURL, metadataURL)`,
  `await model.predict(canvasOrVideo)`, `model.getTotalClasses()`. Its npm README pins an old tfjs (1.3.1) script
  tag - load the versions the export page gives you. Not tested here.

## Tesseract.js (OCR)
- `const worker = await createWorker('eng'); const {data} = await worker.recognize(img); data.text;
  await worker.terminate();` Apache-2.0. Creative uses: read handwritten cards from visitors, turn found text
  into generative typography, poetry from street signs.
- Offline (installations, no CDN): `npm i tesseract.js@7.0.0 @tesseract.js-data/eng@1.0.0` (MIT model package),
  then `createWorker('eng', 1, {langPath: eng.langPath, gzip: eng.gzip, cacheMethod: 'none'})` with
  `import eng from '@tesseract.js-data/eng'`. Without `cacheMethod: 'none'` Node writes `eng.traineddata`
  into the current directory. In a browser, serve the worker, core and `.traineddata.gz` files yourself
  (`workerPath`, `corePath`, `langPath`).
- Word boxes: since v6, pass `{blocks: true}` as the third argument of `recognize` and walk
  `data.blocks[].paragraphs[].lines[].words[]` (`text`, `confidence` 0-100, `bbox {x0,y0,x1,y1}`).
  A word's box spans the whole line height, not just its ink.
- Measured in Node (`examples/ocr/run_ocr.sh`, 1200x820 poster, ~300 ms per pass on CPU): dark text in 24-64 px
  reads 20/20 with box IoU >= 0.98, and the same image twice gives identical output. Light ink on light
  paper fails: ink 160+ on paper ~235 is dropped. Dividing by a blurred copy of the image and thresholding
  at 0.96 (`examples/ocr/flatten.py`) recovers every word up to ink 215, at the cost of one misread
  (`field` -> `fleld`). Tesseract's own `thresholding_method: 1` (adaptive Otsu) also reads them but turns
  the paper texture into ~140 junk words. A word set at 90 degrees comes out as symbols; OCR the image
  rotated 270 degrees and map boxes back with x = v, y = H - u.

## Performance notes
- First inference compiles shaders (1-3 s stall): warm up with a dummy input before the show.
- Keep models small (tens of KB for CPPN/MLP mappings) - they run per frame on phones.
- Persist trained models (ml5 `save()` downloads model.json + weights; `load()` restores them) so a restart doesn't need retraining.
