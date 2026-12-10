"""Train the fruit & vegetable classifier used by the "Photograph Food" page.

Approach: TRANSFER LEARNING.
  1. Take ResNet-18 pretrained on ImageNet (it already "sees" edges, textures,
     shapes) and freeze it - it becomes a fixed feature extractor that turns
     each photo into a 512-number vector.
  2. Train only a small linear layer ("head") on top that maps those 512
     numbers to our 36 food classes.  Cheap enough to train on a laptop CPU.

Honest evaluation:
  * train split  -> 85% used to fit the head, 15% held out as VALIDATION to
    choose when to stop (so we don't overfit).
  * test split   -> never touched until the very end; its accuracy is the
    number we report (written to ml/metrics.json and shown in the app).

Run:   python ml/train.py            (needs torch, torchvision, pyarrow, pandas)
Data:  ml/data/*.parquet  (columns: image bytes, label id) - a Hugging Face
       fruits-and-vegetables dataset with 36 classes.
"""
import glob
import io
import json
import os
import time

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import torch
from PIL import Image
from torchvision import models, transforms

HERE = os.path.dirname(os.path.abspath(__file__))
SEED = 42
torch.manual_seed(SEED)
np.random.seed(SEED)

# The preprocessing must match vision.py exactly, or accuracy in the app
# would differ from accuracy measured here.
PREPROCESS = transforms.Compose([
    transforms.Resize(256), transforms.CenterCrop(224), transforms.ToTensor(),
    transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
])


def load_split(pattern):
    """Read parquet file(s) -> (list of raw image bytes, label ids)."""
    frames = [pd.read_parquet(f) for f in sorted(glob.glob(os.path.join(HERE, "data", pattern)))]
    df = pd.concat(frames, ignore_index=True)
    return [d["bytes"] for d in df["image"]], df["label"].to_numpy()


def class_names():
    f = sorted(glob.glob(os.path.join(HERE, "data", "test-*.parquet")))[0]
    meta = json.loads(pq.ParquetFile(f).schema_arrow.metadata[b"huggingface"])
    return meta["info"]["features"]["label"]["names"]


@torch.no_grad()
def extract(backbone, images, flip=False, batch=32):
    """Run photos through the frozen backbone -> (N, 512) feature matrix."""
    feats = []
    for i in range(0, len(images), batch):
        xs = []
        for raw in images[i:i + batch]:
            img = Image.open(io.BytesIO(raw)).convert("RGB")
            if flip:
                img = img.transpose(Image.FLIP_LEFT_RIGHT)  # cheap augmentation
            xs.append(PREPROCESS(img))
        feats.append(backbone(torch.stack(xs)))
        print(f"\r  {min(i + batch, len(images))}/{len(images)}", end="", flush=True)
    print()
    return torch.cat(feats)


def accuracy(head, x, y, k=1):
    with torch.no_grad():
        top = head(x).topk(k, dim=1).indices
    return float((top == y.unsqueeze(1)).any(dim=1).float().mean())


def main():
    t0 = time.time()
    classes = class_names()
    print(f"{len(classes)} classes")

    backbone = models.resnet18(weights=models.ResNet18_Weights.IMAGENET1K_V1)
    backbone.fc = torch.nn.Identity()  # drop ImageNet's 1000-way classifier -> 512-d features
    backbone.eval()
    torch.set_num_threads(os.cpu_count() or 4)

    print("Loading data...")
    tr_imgs, tr_y = load_split("train-*.parquet")
    te_imgs, te_y = load_split("test-*.parquet")

    print("Extracting train features (+ horizontally flipped copies)...")
    x_tr = extract(backbone, tr_imgs)
    x_tr_flip = extract(backbone, tr_imgs, flip=True)
    print("Extracting test features...")
    x_te = extract(backbone, te_imgs)

    # 85/15 stratified split of the TRAIN data into fit / validation.
    y_tr = torch.tensor(tr_y)
    rng = np.random.default_rng(SEED)
    val_idx = []
    for c in range(len(classes)):
        idx = np.where(tr_y == c)[0]
        rng.shuffle(idx)
        val_idx += list(idx[: max(1, int(0.15 * len(idx)))])
    mask = np.ones(len(tr_y), bool)
    mask[val_idx] = False
    fit_idx = np.where(mask)[0]
    x_fit = torch.cat([x_tr[fit_idx], x_tr_flip[fit_idx]])
    y_fit = torch.cat([y_tr[fit_idx], y_tr[fit_idx]])
    x_val, y_val = x_tr[val_idx], y_tr[val_idx]

    head = torch.nn.Linear(512, len(classes))
    opt = torch.optim.AdamW(head.parameters(), lr=1e-3, weight_decay=1e-2)
    loss_fn = torch.nn.CrossEntropyLoss(label_smoothing=0.05)
    best_val, best_state = -1, None
    for epoch in range(200):
        head.train()
        perm = torch.randperm(len(x_fit))
        for i in range(0, len(perm), 64):
            b = perm[i:i + 64]
            opt.zero_grad()
            loss_fn(head(x_fit[b]), y_fit[b]).backward()
            opt.step()
        head.eval()
        v = accuracy(head, x_val, y_val)
        if v > best_val:  # keep the best-on-validation weights
            best_val, best_state = v, {k: t.clone() for k, t in head.state_dict().items()}
        if epoch % 20 == 0:
            print(f"epoch {epoch:3d}  val acc {v:.3f}")
    head.load_state_dict(best_state)

    # Single, final look at the test set.
    t1, t5 = accuracy(head, x_te, torch.tensor(te_y), 1), accuracy(head, x_te, torch.tensor(te_y), 5)
    print(f"\nVALIDATION top-1: {best_val:.3f}\nTEST top-1: {t1:.3f}   top-5: {t5:.3f}  ({len(te_y)} images)")

    torch.save({"head": head.state_dict(), "classes": classes, "arch": "resnet18", "feature_dim": 512},
               os.path.join(HERE, "head.pt"))
    with open(os.path.join(HERE, "metrics.json"), "w") as f:
        json.dump({
            "model": "ResNet-18 (ImageNet pretrained, frozen) + trained linear head",
            "num_classes": len(classes), "train_images": int(len(fit_idx)), "val_images": len(val_idx),
            "test_images": int(len(te_y)), "val_accuracy": round(best_val, 4),
            "test_accuracy": round(t1, 4), "test_top5_accuracy": round(t5, 4),
            "seed": SEED, "train_seconds": round(time.time() - t0),
        }, f, indent=2)
    print("saved ml/head.pt and ml/metrics.json")


if __name__ == "__main__":
    main()
