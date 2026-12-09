"""Experimental CNN for the Kim & Brunner SDSS five-band demo cutouts."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
from sklearn.metrics import balanced_accuracy_score, confusion_matrix
from sklearn.model_selection import train_test_split

# Preserve upstream numeric labels. Physical names must be verified in source.
CLASSES = ("galaxy", "star")
SEED = 2026
THRESHOLD = .80


def prepare(images):
    raw = np.asarray(images, dtype=np.float32)
    if raw.ndim != 4 or raw.shape[1:] != (5, 48, 48) or not np.isfinite(raw).all():
        raise ValueError("Expected finite N×5×48×48 arrays in the upstream SDSS demo format.")
    # Upstream cutouts are in magnitude-like units (brighter = smaller).
    edges = np.concatenate((raw[...,0,:], raw[...,-1,:], raw[...,:,0], raw[...,:,-1]), axis=-1)
    contrast = np.median(edges, axis=-1)[..., None, None] - raw
    center = contrast[:, :, 8:40, 8:40]
    scale = np.maximum(np.quantile(np.abs(center), .99, axis=(2,3), keepdims=True), .05)
    return np.ascontiguousarray(np.clip(center / scale, -2, 2), dtype=np.float32)


class CNN:
    """One strided 5×5 convolution, ReLU, mean pooling, and a dense head."""
    shapes = ((125, 12), (12,), (7*7*12, 2), (2,))

    def __init__(self, rng=None):
        rng = rng or np.random.default_rng(SEED)
        self.params = [
            rng.normal(0, np.sqrt(2/125), self.shapes[0]).astype("f4"),
            np.zeros(self.shapes[1], dtype="f4"),
            rng.normal(0, np.sqrt(2/(7*7*12)), self.shapes[2]).astype("f4"),
            np.zeros(self.shapes[3], dtype="f4"),
        ]
        self.m = [np.zeros_like(v) for v in self.params]
        self.v = [np.zeros_like(v) for v in self.params]
        self.steps = 0

    def forward(self, x):
        w, b, h, hb = self.params
        n = len(x)
        win = np.lib.stride_tricks.sliding_window_view(x, (5,5), axis=(-2,-1))
        patches = win[:, :, ::2, ::2].transpose(0,2,3,1,4,5).reshape(n*14*14, 125)
        pre = patches @ w + b
        hidden = np.maximum(pre, 0).reshape(n,7,2,7,2,12)
        pooled = hidden.mean(axis=(2,4)).reshape(n,-1)
        z = pooled @ h + hb
        e = np.exp(z-z.max(axis=1,keepdims=True))
        return e/e.sum(axis=1,keepdims=True), (patches, pre, pooled)

    def loss_gradients(self, x, y):
        pr, (patches, pre, pooled) = self.forward(x)
        n = len(x)
        loss = -np.log(np.clip(pr[np.arange(n),y],1e-8,1)).mean()
        d = pr.copy()
        d[np.arange(n), y] -= 1
        d /= n
        dpool = (d @ self.params[2].T).reshape(n,7,7,12)
        dup = dpool.repeat(2,axis=1).repeat(2,axis=2).reshape(n*14*14,12) / 4
        dpre = dup * (pre > 0)
        return float(loss), [patches.T @ dpre, dpre.sum(0), pooled.T @ d, d.sum(0)]

    def learn(self, x, y):
        _, grads = self.loss_gradients(x, y)
        self.steps += 1
        for w, g, m, v in zip(self.params, grads, self.m, self.v):
            m *= .9
            m += .1*g
            v *= .999
            v += .001*g*g
            w -= .003 * (m/(1-.9**self.steps))/(np.sqrt(v/(1-.999**self.steps))+1e-8)


def probs(model, x):
    return model.forward(x)[0]


def evaluate(y, pr):
    pred = pr.argmax(1)
    accept = pr.max(1) >= THRESHOLD
    return {
        "n": int(len(y)), "per_class": [int(np.sum(y == i)) for i in range(len(CLASSES))],
        "correct": int(np.sum(pred == y)), "accuracy": float(np.mean(pred == y)),
        "balanced_accuracy": float(balanced_accuracy_score(y, pred)),
        "confusion_actual_rows_predicted_cols": confusion_matrix(y, pred, labels=[0,1]).tolist(),
        "review_threshold": THRESHOLD, "accepted": int(accept.sum()),
        "accepted_correct": int(np.sum((pred == y) & accept))
    }


def digests(arrays):
    return {hashlib.sha256(frame.tobytes()).digest() for frame in arrays}


def data(root, split):
    x = np.load(root / f"sdss_{split}_images.npy", allow_pickle=False)
    y = np.load(root / f"sdss_{split}_labels.npy", allow_pickle=False)
    if y.shape != (len(x),) or not np.isin(y, [-1, 1]).all():
        raise ValueError("Unexpected labels")
    return x, (y == 1).astype(np.int32)


def save(model, path):
    np.savez_compressed(path, *model.params)


def restore(path):
    model = CNN()
    with np.load(path, allow_pickle=False) as values:
        params = [values[f"arr_{i}"] for i in range(4)]
    if tuple(p.shape for p in params) != CNN.shapes or not all(np.isfinite(p).all() for p in params):
        raise ValueError("Unexpected model weight layout")
    model.params = params
    return model


def train(root, out, epochs):
    out.mkdir(parents=True, exist_ok=True)
    raw, y = data(root, "training")
    test_raw, yt = data(root, "test")
    if len(digests(raw)) != len(raw) or len(digests(test_raw)) != len(test_raw) or digests(raw) & digests(test_raw):
        raise ValueError("Exact repeated images would make evaluation unreliable.")
    x, xt = prepare(raw), prepare(test_raw)
    train_idx, val_idx = train_test_split(np.arange(len(y)), test_size=.20, stratify=y, random_state=SEED)
    rng = np.random.default_rng(SEED)
    model = CNN(np.random.default_rng(SEED))
    best = float("inf")
    for epoch in range(epochs):
        sampled = np.concatenate([rng.choice(train_idx[y[train_idx] == c], 32, replace=True) for c in range(2)])
        rng.shuffle(sampled)
        for ids in sampled.reshape(-1, 16):
            batch = np.stack([np.rot90(im, int(rng.integers(4)), axes=(-2,-1)) for im in x[ids]])
            model.learn(batch, y[ids])
        valp = probs(model, x[val_idx])
        val_loss = float(-np.log(np.clip(valp[np.arange(len(val_idx)),y[val_idx]], 1e-8, 1)).mean())
        if val_loss < best:
            best = val_loss
            best_epoch = epoch + 1
            save(model, out / "weights.npz")
        if epoch == 0 or (epoch+1) % 10 == 0:
            print(f"Epoch {epoch+1}: validation loss {val_loss:.4f}", flush=True)
    model = restore(out / "weights.npz")
    pred = probs(model, xt)
    stats = dict(classes=list(CLASSES), train=len(train_idx), validation=len(val_idx), selected_epoch=best_epoch,
                 exact_duplicate_check="No repeated byte-identical images within or across the upstream splits.",
                 model="One learned convolution, pooled spatial features and a linear head",
                 test=evaluate(yt, pred), majority_baseline_accuracy=float(np.mean(yt==np.bincount(y[train_idx]).argmax())))
    (out/"metrics.json").write_text(json.dumps(stats, indent=2)+"\n")
    with (out/"predictions.csv").open("w", newline="") as f:
        writer=csv.writer(f)
        writer.writerow(["test_sample_zero_based","reference","top_guess","display_label","model_score"])
        for i, p in enumerate(pred):
            c=int(p.argmax())
            writer.writerow([i, CLASSES[yt[i]],CLASSES[c], CLASSES[c] if p[c]>=THRESHOLD else "unsure",f"{p[c]:.5f}"])
    print(json.dumps(stats, indent=2), flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="cmd",required=True)
    t=sub.add_parser("train")
    t.add_argument("--data",type=Path,default=Path("data"))
    t.add_argument("--out",type=Path,default=Path("results"))
    t.add_argument("--epochs",type=int,default=35)
    test=sub.add_parser("predict")
    test.add_argument("images",type=Path)
    test.add_argument("--weights",type=Path,default=Path("results/weights.npz"))
    args=p.parse_args()
    if args.cmd=="train":
        if args.epochs<1: p.error("epochs must be positive")
        train(args.data,args.out,args.epochs)
    else:
        frame=np.load(args.images,allow_pickle=False)
        x=prepare(frame if frame.ndim==4 else frame[None,...])
        for i, pr in enumerate(probs(restore(args.weights), x)):
            j=int(pr.argmax())
            print(json.dumps({"sample":i,"class":CLASSES[j] if pr[j]>=THRESHOLD else "unsure","score":float(pr[j])}))


if __name__=="__main__":
    main()
