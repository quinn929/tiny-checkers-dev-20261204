import json
import struct
import sys

import numpy as np


DARK = []
IDX = [-1] * 64
for r in range(8):
    for q in range(4):
        f = 2 * q + (r & 1)
        s = r * 8 + f
        IDX[s] = len(DARK)
        DARK.append(s)


def features(b, w, k):
    x = np.zeros(64, dtype=np.float32)
    for i, s in enumerate(DARK):
        bit = 1 << s
        if b & bit:
            x[i + (32 if k & bit else 0)] += 1.0
        if w & bit:
            x[i + (32 if k & bit else 0)] -= 1.0
    return x


def load(path):
    xs = []
    ys = []
    with open(path, "rb") as f:
        while True:
            rec = f.read(struct.calcsize("<QQQbhi"))
            if not rec:
                break
            b, w, k, side, quiet, score = struct.unpack("<QQQbhi", rec)
            xs.append(features(b, w, k))
            ys.append(max(-1200.0, min(1200.0, score / 100.0)))
    return np.stack(xs), np.array(ys, dtype=np.float32)


def main():
    path = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else "nnue/net.json"
    hidden = int(sys.argv[3]) if len(sys.argv) > 3 else 16
    X, y = load(path)
    n = len(X)
    rng = np.random.default_rng(1)
    order = rng.permutation(n)
    cut = int(n * 0.9)
    tr, va = order[:cut], order[cut:]
    W1 = rng.normal(0, 1 / np.sqrt(64), (hidden, 64)).astype(np.float32)
    b1 = np.zeros(hidden, dtype=np.float32)
    W2 = rng.normal(0, 1 / np.sqrt(hidden), hidden).astype(np.float32)
    b2 = np.float32(0)
    params = [W1, b1, W2, np.array([b2], dtype=np.float32)]
    m = [np.zeros_like(p) for p in params]
    v = [np.zeros_like(p) for p in params]
    lr = 0.01
    bs = 1024
    for epoch in range(300):
        rng.shuffle(tr)
        for i in range(0, len(tr), bs):
            idx = tr[i:i + bs]
            xb = X[idx]
            yb = y[idx]
            a = xb @ W1.T + b1
            h = np.maximum(a, 0)
            pred = h @ W2 + b2
            d = (pred - yb) / len(idx)
            gW2 = h.T @ d
            gb2 = d.sum()
            dh = np.outer(d, W2) * (a > 0)
            gW1 = dh.T @ xb
            gb1 = dh.sum(0)
            grads = [gW1, gb1, gW2, np.array([gb2], dtype=np.float32)]
            for j, g in enumerate(grads):
                m[j] = 0.9 * m[j] + 0.1 * g
                v[j] = 0.999 * v[j] + 0.001 * g * g
                mh = m[j] / (1 - 0.9 ** (epoch + 1))
                vh = v[j] / (1 - 0.999 ** (epoch + 1))
                params[j] -= lr * mh / (np.sqrt(vh) + 1e-8)
        if epoch % 20 == 0 or epoch == 299:
            pv = np.maximum(X[va] @ W1.T + b1, 0) @ W2 + b2
            print(epoch, float(np.mean((pv - y[va]) ** 2)), float(np.corrcoef(pv, y[va])[0, 1]))
    net = {
        "hidden": hidden,
        "W1": np.round(W1 * 64).astype(int).tolist(),
        "b1": np.round(b1 * 64).astype(int).tolist(),
        "W2": np.round(W2 * 64).astype(int).tolist(),
        "b2": int(round(float(b2) * 64 * 64)),
    }
    with open(out, "w") as f:
        json.dump(net, f, separators=(",", ":"))
    print("saved", out)


if __name__ == "__main__":
    main()
