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
  await worker.terminate();` Downloads language data on first use (cache it for installations; offline shows
  need the files served locally). Apache-2.0. Creative uses: read handwritten cards from visitors, turn found
  text into generative typography, poetry from street signs. Not tested here (needs language-data download).

## Performance notes
- First inference compiles shaders (1-3 s stall): warm up with a dummy input before the show.
- Keep models small (tens of KB for CPPN/MLP mappings) - they run per frame on phones.
- Persist trained models (ml5 `save()` downloads model.json + weights; `load()` restores them) so a restart doesn't need retraining.
