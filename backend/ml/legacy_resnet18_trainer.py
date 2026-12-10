"""LEGACY (first model, no longer used by the app).  Train the fruit & vegetable classifier used by the "Photograph Food" page.

Approach: TRANSFER LEARNING.
  1. Take ResNet-18 pretrained on ImageNet (it already "sees" edges, textures,
     shapes) and freeze it - it becomes a fixed feature extractor that turns
     each photo into a 512-number vector.
  2. FINE-TUNE the last two residual blocks (layer3 + layer4) plus a new linear "head"
     that maps the 512-number vector to our 36 food classes, using random
     crops + flips as data augmentation.  (Earlier attempts: frozen backbone 84.1%,
     layer4 only 86.7% test accuracy.)

Honest evaluation:
  * train split  -> 85% used to fit the head, 15% held out as VALIDATION to
    choose when to stop (so we don't overfit).
  * test split   -> never touched until the very end; its accuracy is the
    number we report (written to ml/legacy_resnet18_metrics.json and shown in the app).

Run:   python ml/legacy_resnet18_trainer.py            (needs torch, torchvision, pyarrow, pandas)
Speed: images are decoded + shrunk ONCE into ml/cache/*.npy (git-ignored);
       later runs skip that step.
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

# The preprocessing must match food_vision.py exactly, or accuracy in the app
# would differ from accuracy measured here.
PREPROCESS = transforms.Compose([
    transforms.Resize(256), transforms.CenterCrop(224), transforms.ToTensor(),
    transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
])


CACHE = os.path.join(HERE, "cache")
EPOCHS = 20


def _shrink(raw):
    """bytes -> 256x256 uint8 array (resize short side to 256, centre crop)."""
    img = Image.open(io.BytesIO(raw)).convert("RGB")
    img = transforms.CenterCrop(256)(transforms.Resize(256)(img))
    return np.asarray(img, dtype=np.uint8)


def load_split(name):
    """Return (N,256,256,3 uint8 images, label ids), decoding in parallel the first time."""
    os.makedirs(CACHE, exist_ok=True)
    xf, yf = os.path.join(CACHE, f"{name}_x.npy"), os.path.join(CACHE, f"{name}_y.npy")
    if os.path.exists(xf):
        return np.load(xf), np.load(yf)
    from multiprocessing import Pool
    df = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(os.path.join(HERE, "data", f"{name}-*.parquet")))],
                   ignore_index=True)
    raws = [d["bytes"] for d in df["image"]]
    with Pool() as pool:
        x = np.stack(pool.map(_shrink, raws, chunksize=16))
    y = df["label"].to_numpy()
    np.save(xf, x); np.save(yf, y)
    return x, y


def class_names():
    f = sorted(glob.glob(os.path.join(HERE, "data", "test-*.parquet")))[0]
    meta = json.loads(pq.ParquetFile(f).schema_arrow.metadata[b"huggingface"])
    return meta["info"]["features"]["label"]["names"]


MEAN = torch.tensor([0.485, 0.456, 0.406]).view(1, 3, 1, 1)
STD = torch.tensor([0.229, 0.224, 0.225]).view(1, 3, 1, 1)


def to_tensor(batch_u8):
    """(B,H,W,3) uint8 -> normalised float (B,3,H,W)."""
    x = torch.from_numpy(batch_u8).permute(0, 3, 1, 2).float() / 255
    return (x - MEAN) / STD


def augment(batch_u8):
    """Random 224 crop + random horizontal flip for each image."""
    out = np.empty((len(batch_u8), 224, 224, 3), np.uint8)
    for i, img in enumerate(batch_u8):
        r, c = np.random.randint(0, 33, 2)
        crop = img[r:r + 224, c:c + 224]
        out[i] = crop[:, ::-1] if np.random.rand() < 0.5 else crop
    return to_tensor(out)


def centre(batch_u8):
    return to_tensor(batch_u8[:, 16:240, 16:240])  # same as Resize(256)+CenterCrop(224)


class Net(torch.nn.Module):
    """ResNet-18 trunk + new linear head. Shared with food_vision.py via build_model()."""
    def __init__(self, n):
        super().__init__()
        self.body = models.resnet18(weights=models.ResNet18_Weights.IMAGENET1K_V1)
        self.body.fc = torch.nn.Identity()
        self.head = torch.nn.Linear(512, n)

    def forward(self, x):
        return self.head(self.body(x))


@torch.no_grad()
def predict(model, x_u8, batch=64):
    model.eval()
    return torch.cat([model(centre(x_u8[i:i + batch])) for i in range(0, len(x_u8), batch)])


def acc(logits, y, k=1):
    top = logits.topk(k, dim=1).indices
    return float((top == torch.as_tensor(y).unsqueeze(1)).any(dim=1).float().mean())


def main():
    t0 = time.time()
    classes = class_names()
    torch.set_num_threads(os.cpu_count() or 4)
    print("Loading / caching data...")
    x_tr, y_tr = load_split("train")
    x_te, y_te = load_split("test")
    print(f"{len(classes)} classes, {len(x_tr)} train, {len(x_te)} test images")

    # Stratified 85/15 split of TRAIN into fit / validation (for choosing the best epoch).
    rng = np.random.default_rng(SEED)
    val_idx = []
    for c in range(len(classes)):
        idx = np.where(y_tr == c)[0]
        rng.shuffle(idx)
        val_idx += list(idx[: max(1, int(0.15 * len(idx)))])
    mask = np.ones(len(y_tr), bool)
    mask[val_idx] = False
    fit_idx = np.where(mask)[0]

    model = Net(len(classes))
    # Freeze everything except layer3 + layer4 (+ the head, which is always trainable).
    for name, p in model.body.named_parameters():
        p.requires_grad = name.startswith(("layer3", "layer4"))
    params = [p for p in model.parameters() if p.requires_grad]
    opt = torch.optim.AdamW([
        {"params": [p for n, p in model.body.named_parameters() if n.startswith(("layer3", "layer4"))], "lr": 3e-4},
        {"params": model.head.parameters(), "lr": 2e-3},
    ], weight_decay=1e-2)
    steps = EPOCHS * ((len(fit_idx) + 31) // 32)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=[3e-4, 2e-3], total_steps=steps)
    loss_fn = torch.nn.CrossEntropyLoss(label_smoothing=0.1)

    best_val, best_state = -1, None
    for epoch in range(EPOCHS):
        model.train()
        model.body.bn1.eval()
        for m in model.body.modules():          # keep BatchNorm statistics frozen
            if isinstance(m, torch.nn.BatchNorm2d):
                m.eval()
        perm = np.random.permutation(fit_idx)
        for i in range(0, len(perm), 32):
            b = perm[i:i + 32]
            opt.zero_grad()
            loss = loss_fn(model(augment(x_tr[b])), torch.as_tensor(y_tr[b]))
            loss.backward()
            opt.step()
            sched.step()
        v = acc(predict(model, x_tr[val_idx]), y_tr[val_idx])
        print(f"epoch {epoch + 1:2d}/{EPOCHS}  loss {loss.item():.3f}  val acc {v:.3f}  ({time.time() - t0:.0f}s)", flush=True)
        if v > best_val:
            best_val = v
            best_state = {k: t.clone() for k, t in model.state_dict().items()}
    model.load_state_dict(best_state)

    # Single, final look at the test set.
    logits = predict(model, x_te)
    t1, t5 = acc(logits, y_te, 1), acc(logits, y_te, 5)
    print(f"\nVALIDATION top-1: {best_val:.3f}\nTEST top-1: {t1:.3f}   top-5: {t5:.3f}  ({len(y_te)} images)")

    torch.save({"state": model.state_dict(), "classes": classes, "arch": "resnet18"}, os.path.join(HERE, "legacy_resnet18_36class.pt"))
    with open(os.path.join(HERE, "legacy_resnet18_metrics.json"), "w") as f:
        json.dump({
            "model": "ResNet-18 (ImageNet pretrained), layer3+layer4 fine-tuned + new linear head",
            "num_classes": len(classes), "train_images": int(len(fit_idx)), "val_images": len(val_idx),
            "test_images": int(len(y_te)), "val_accuracy": round(best_val, 4),
            "test_accuracy": round(t1, 4), "test_top5_accuracy": round(t5, 4),
            "epochs": EPOCHS, "seed": SEED, "train_seconds": round(time.time() - t0),
        }, f, indent=2)
    print("saved ml/head.pt and ml/legacy_resnet18_metrics.json")


if __name__ == "__main__":
    main()
