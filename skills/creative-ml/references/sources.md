# Sources actually read (2026-12)

## Techniques
- https://distill.pub/2020/growing-ca - Growing Neural Cellular Automata: channels, Sobel perception, 48->128->16, zero init, fire rate 0.5, alive masking, pool/damage training, per-variable grad normalisation, ~8K params.
- https://blog.otoro.net/2016/03/25/generating-abstract-patterns-with-tensorflow/ - CPPN inputs (x, y, r, z), tanh layers of 32, unit-gaussian init, sigmoid / sin outputs, very high resolution and zooming.
- https://arxiv.org/abs/1609.04468v3 - White, Sampling Generative Networks: slerp keeps samples near the prior and sharper.
- https://arxiv.org/abs/1508.06576v1 - Gatys et al., A Neural Algorithm of Artistic Style (abstract): separate and recombine content and style.
- https://docubase.mit.edu/tools/wekinator - Wekinator: Fiebrink, 2009, regression/classification, OSC "switchboard".
- https://publicityreform.github.io/findbyimage/day-5-notes.html - Wekinator modes (classification, continuous, DTW), `/wek/inputs` on 6448 example.
- https://chuck.stanford.edu/doc/examples/ai/wekinator/outputs/wek-outputs.ck - Wekinator output OSC: port 12000, `/wek/outputs`.
- https://www.nime.org/proceedings/2011/nime2011_337.pdf - Gillian, Knapp, O'Modhrain 2011, ND-DTW: Euclidean step cost / path length, template by min mean distance, tau = mu + gamma sigma, Sakoe-Chiba band, downsample 5, min-max / z-norm, sliding window, accuracies.
- https://github.com/nickgillian/grt/wiki/dtw - GRT DTW wiki: one template per gesture, automatic rejection thresholds, TimeSeriesClassificationData.
- https://ml4a.github.io - ml4a: free ML-for-artists guides by Gene Kogan (site deprecated, moved to ml4a.net).
- https://arxiv.org/abs/1803.09010v7 - Datasheets for Datasets (abstract): motivation, composition, collection, recommended uses.

## Browser ML
- https://www.tensorflow.org/js/guide/models_and_layers - tf.sequential / tf.layers.dense / tf.model, inputShape rule, tf.variable.
- npm package `@tensorflow/tfjs@4.22.0` (installed in scripts/, run in Node) - core ops, cpu backend, tf.memory().
- https://unpkg.com/ml5-save@1.0.0/docs/reference/neural-network.md - ml5 neuralNetwork options and methods (older doc; inconsistent).
- https://ml5js.github.io/Intro-ML-Arts-IMA-F24/05-neural-networks - points to the 1.x reference; warns older videos differ.
- npm package `ml5@1.5.1` (`dist/ml5.js`, fetched with `npm pack`) - neuralNetwork signature, addData, normalizeData, train, predict, `callback(result)`, `{value, label}` results.
- https://npmjs.com/package/@teachablemachine/image - tmImage.load, model.predict, getTotalClasses, tfjs script tag.
- https://unpkg.com/tesseract.js@6.0.1/README.md - createWorker('eng'), recognize, terminate, Apache-2.0.
- tesseract.js@7.0.0 npm package, read locally: docs/api.md (langPath, gzip, cacheMethod, recognize output
  options), docs/local-installation.md, src/ (blocks output); @tesseract.js-data/eng@1.0.0 index.js and
  README (langPath into the package, MIT).

## Generative pipelines
- https://huggingface.co/docs/diffusers/v0.30.3/quicktour - DiffusionPipeline.from_pretrained, use_safetensors, GPU, licence note, manual_seed.
- https://huggingface.co/docs/diffusers/v0.39.0/using-diffusers/img2img.md - AutoPipelineForImage2Image, strength semantics, ControlNet, chaining.
- https://docs.comfy.org/development/comfyui-server/api-examples.md - /prompt, /ws, /history, /view, API-format export.
- https://docs.dev.runwayml.com/guides/setup/ - RUNWAYML_API_SECRET env var, do not hard-code keys.
