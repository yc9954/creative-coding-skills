"""Wekinator-style interactive mapping, pure numpy: a few recorded (sensor -> parameter) examples
train (a) a kNN classifier that picks a preset and (b) a small MLP regressor that drives continuous synth /
visual parameters. Sensor data is synthetic (no camera here); swap in hand landmarks, IMU, etc.
Usage: python3 wekinator_mapping.py <outdir>   -> mapping.png, mapping_report.json"""
import json, os, sys
import numpy as np
from PIL import Image

rng = np.random.default_rng(5)
NF = 8                                  # sensor features per frame (e.g. 4 normalised x, y landmark coords)


# ---------- (a) classification: 4 gestures -> preset index, kNN on standardised features
def gesture_frames(n_per, noise=0.18):
    protos = rng.uniform(0, 1, (4, NF))
    X = np.concatenate([p + rng.normal(0, noise, (n_per, NF)) for p in protos])
    return X, np.repeat(np.arange(4), n_per), protos


def knn_predict(Xtr, ytr, X, k=5):
    d = ((X[:, None, :] - Xtr[None]) ** 2).sum(-1)
    nn = np.argsort(d, axis=1)[:, :k]
    return np.array([np.bincount(ytr[r], minlength=4).argmax() for r in nn])


X, y, protos = gesture_frames(40)                  # "record" 40 frames per gesture = ~1.3 s at 30 fps
mu, sd = X.mean(0), X.std(0) + 1e-9
Xt = np.concatenate([p + rng.normal(0, 0.18, (250, NF)) for p in protos]); yt = np.repeat(np.arange(4), 250)
acc_knn = float(np.mean(knn_predict((X - mu) / sd, y, (Xt - mu) / sd) == yt))
acc_1nn = float(np.mean(knn_predict((X - mu) / sd, y, (Xt - mu) / sd, k=1) == yt))


# ---------- (b) regression: 2-D hand position -> 3 params (filter cutoff, grain size, hue) via MLP
def truth(P):                                      # the mapping the performer "has in mind"
    x, yy = P[:, 0], P[:, 1]
    return np.stack([x ** 1.5, 0.5 + 0.4 * np.sin(3 * yy), (x + yy) / 2], 1)


Ptr = rng.uniform(0, 1, (60, 2)); Ytr = truth(Ptr)    # 60 demonstration pairs
Pte = rng.uniform(0, 1, (2000, 2)); Yte = truth(Pte)
W1 = rng.normal(0, 1.0, (2, 32)); b1 = np.zeros(32); W2 = rng.normal(0, 0.3, (32, 3)); b2 = np.zeros(3)
params = [W1, b1, W2, b2]; m = [np.zeros_like(p) for p in params]; v = [np.zeros_like(p) for p in params]
for t in range(1, 4001):                           # full-batch Adam, sigmoid output keeps params in 0..1
    h = np.tanh(Ptr @ W1 + b1); out = 1 / (1 + np.exp(-(h @ W2 + b2)))
    g = 2 * (out - Ytr) * out * (1 - out) / Ytr.size
    gW2, gb2 = h.T @ g, g.sum(0); gh = (g @ W2.T) * (1 - h ** 2); gW1, gb1 = Ptr.T @ gh, gh.sum(0)
    for i, gr in enumerate((gW1, gb1, gW2, gb2)):
        m[i] = 0.9 * m[i] + 0.1 * gr; v[i] = 0.999 * v[i] + 0.001 * gr ** 2
        params[i] -= 0.01 * (m[i] / (1 - 0.9 ** t)) / (np.sqrt(v[i] / (1 - 0.999 ** t)) + 1e-8)
mlp = lambda P: 1 / (1 + np.exp(-(np.tanh(P @ W1 + b1) @ W2 + b2)))
mae_mlp = float(np.abs(mlp(Pte) - Yte).mean())
d = ((Pte[:, None] - Ptr[None]) ** 2).sum(-1); nn = np.argsort(d, 1)[:, :3]          # kNN regression baseline
mae_knn = float(np.abs(Ytr[nn].mean(1) - Yte).mean())
mae_const = float(np.abs(Ytr.mean(0) - Yte).mean())

# picture: the learned parameter field as RGB over the 2-D input plane, truth on the left, demos as dots
g = (np.mgrid[0:256, 0:256][::-1].reshape(2, -1).T + 0.5) / 256
left, right = truth(g).reshape(256, 256, 3), mlp(g).reshape(256, 256, 3)
img = np.concatenate([left, np.ones((256, 8, 3)), right], 1)
for px, py in (Ptr * 256).astype(int):
    img[max(py - 2, 0):py + 3, 264 + max(px - 2, 0):264 + px + 3] = 0
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).save(os.path.join(out, "mapping.png"))
rep = {"knn5_accuracy_heldout": acc_knn, "knn1_accuracy_heldout": acc_1nn, "chance": 0.25,
       "mlp_mae_heldout": mae_mlp, "knn3_regression_mae": mae_knn, "predict_mean_mae": mae_const,
       "osc_out_example": ["/wek/outputs", [round(float(x), 4) for x in mlp(np.array([[0.3, 0.7]]))[0]]]}
json.dump(rep, open(os.path.join(out, "mapping_report.json"), "w"), indent=1)
print(json.dumps(rep))
