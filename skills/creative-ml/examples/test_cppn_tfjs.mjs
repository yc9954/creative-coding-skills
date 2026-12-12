// Node check: run the CPPN in TensorFlow.js (pure-JS CPU backend) with the weights exported by cppn.py
// and write the 64x64 result so verify.sh can compare it with the numpy render.
// Usage: node test_cppn_tfjs.mjs <cppn_weights.json> <out.json>   (needs @tensorflow/tfjs on NODE_PATH)
import { readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { cppnTF } from './cppn_tf.js';

const require = createRequire(process.env.TFJS_FROM || import.meta.url);
const tf = require('@tensorflow/tfjs');
await tf.setBackend('cpu');
const [wFile, outFile] = process.argv.slice(2);
const { W, b, z } = JSON.parse(readFileSync(wFile, 'utf8'));
const img = cppnTF(tf, W, b, z, 64, 64);
const data = Array.from(await img.data());
img.dispose();
writeFileSync(outFile, JSON.stringify({ backend: tf.getBackend(), version: tf.version.tfjs, shape: [64, 64, 3], data }));
console.log(`tfjs ${tf.version.tfjs} backend=${tf.getBackend()} tensors alive=${tf.memory().numTensors}`);
