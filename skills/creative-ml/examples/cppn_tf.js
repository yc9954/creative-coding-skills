// CPPN forward pass with the TensorFlow.js core API (shared by cppn-tfjs.html and test_cppn_tfjs.mjs).
// Mirrors cppn.py exactly: inputs (x, y, r) * 2 + latent z, layers alternate tanh / sin, sigmoid RGB out.
// W: array of [in][out] matrices, b: array of bias vectors, z: latent array (length 8).
export function cppnTF(tf, W, b, z, width, height, { center = [0, 0], zoom = 1 } = {}) {
  return tf.tidy(() => {
    const s = 2 / Math.min(width, height) / zoom;
    const xs = tf.range(0, width).add(0.5 - width / 2).mul(s).add(center[0]);
    const ys = tf.range(0, height).add(0.5 - height / 2).mul(s).add(center[1]);
    const [x, y] = tf.meshgrid(xs, ys);                       // [h, w] each, like numpy.meshgrid
    const r = tf.sqrt(x.square().add(y.square()));
    const feats = tf.stack([x, y, r], -1).reshape([-1, 3]).mul(2.0);
    const n = width * height;
    let h = tf.concat([feats, tf.tensor2d([z]).tile([n, 1])], 1);
    for (let i = 0; i < W.length; i++) {
      h = tf.matMul(h, tf.tensor2d(W[i])).add(tf.tensor1d(b[i]));
      if (i < W.length - 1) h = i % 2 === 0 ? tf.tanh(h) : tf.sin(h);
    }
    return tf.sigmoid(h).reshape([height, width, 3]);        // caller must dispose()
  });
}
