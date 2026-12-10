"""Food photo classifier used by POST /api/vision/classify.

Two models work together:
  * the ITEM FINDER (ml/food_locator.pt) draws a box round each piece of food.  It is
    D-FINE, pretrained on Objects365; we use it as it comes.
  * the FOOD MODEL (ml/food_classifier.pt) names what is in each box.  It is trained in
    Google Colab by ml/train_food_model_colab.ipynb.

Torch is an OPTIONAL dependency (it is ~200 MB), so it is imported lazily: if torch or
the model file is missing, the rest of the API still works and this endpoint
answers 503 with an explanation instead of crashing the whole server.
"""
import io
import json
import os

MODEL_PATH = os.environ.get("EATINEATOUT_MODEL", os.path.join(os.path.dirname(__file__), "ml", "food_classifier.pt"))
FINDER_PATH = os.path.join(os.path.dirname(__file__), "ml", "food_locator.pt")
META_PATH = os.path.join(os.path.dirname(__file__), "ml", "food_classifier_metrics.json")


class VisionUnavailable(Exception):
    """Raised when the ML model can't be used (no torch, or not trained yet)."""


_cache = {}  # loaded model is kept in memory so we only pay the load cost once


def _build(torch):
    """Rebuild the model from ml/food_classifier.pt: ConvNeXt ("eyes") + five small networks that vote."""
    try:
        import timm
    except ImportError as e:
        raise VisionUnavailable("timm is not installed (pip install -r requirements-ml.txt).") from e
    ckpt = torch.load(MODEL_PATH, map_location="cpu", weights_only=True)
    n_classes, hidden = len(ckpt["classes"]), ckpt["hidden"]

    eyes = timm.create_model(ckpt["arch"], pretrained=False, num_classes=0)
    # The file stores half-size numbers to stay small; float() puts them back to normal.
    eyes.load_state_dict({k: v.float() if v.is_floating_point() else v for k, v in ckpt["eyes"].items()})
    eyes.eval()

    networks = []
    for weights in ckpt["networks"]:
        net = torch.nn.Sequential(                        # must match make_network() in the notebook
            torch.nn.BatchNorm1d(768, affine=False), torch.nn.Linear(768, hidden),
            torch.nn.BatchNorm1d(hidden), torch.nn.ReLU(), torch.nn.Dropout(0.5),
            torch.nn.Linear(hidden, n_classes))
        net.load_state_dict(weights)
        net.eval()                                        # eval() turns dropout off
        networks.append(net)
    return eyes, networks, ckpt["classes"]


def _load():
    if "model" in _cache:
        return _cache["model"]
    try:
        import torch
    except ImportError as e:
        raise VisionUnavailable("PyTorch is not installed (pip install -r requirements-ml.txt).") from e
    if not os.path.exists(MODEL_PATH):
        raise VisionUnavailable("No trained model found. Run ml/train_food_model_colab.ipynb in Google Colab.")
    _cache["model"] = (torch, *_build(torch))
    return _cache["model"]


def _prepare(torch, img):
    """PIL image -> the 1x3x224x224 grid of numbers the model expects (same steps as the notebook)."""
    import numpy as np
    w, h = img.size
    s = 256 / min(w, h)
    img = img.resize((max(256, round(w * s)), max(256, round(h * s))))
    w, h = img.size
    left, top = (w - 256) // 2 + 16, (h - 256) // 2 + 16
    x = torch.from_numpy(np.asarray(img.crop((left, top, left + 224, top + 224))).copy())
    x = x.permute(2, 0, 1).float().unsqueeze(0) / 255
    mean = torch.tensor([0.485, 0.456, 0.406]).view(1, 3, 1, 1)
    std = torch.tensor([0.229, 0.224, 0.225]).view(1, 3, 1, 1)
    return (x - mean) / std


def _open(image_bytes):
    from PIL import Image, ImageOps
    try:
        img = Image.open(io.BytesIO(image_bytes))
        # Phones save photos sideways with a "rotate me" note; this applies the note.
        return ImageOps.exif_transpose(img).convert("RGB")
    except Exception as e:
        raise ValueError("Could not read that file as an image.") from e


def _name(imgs):
    """Food-model percentages for a list of PIL images -> tensor (number of images, number of foods)."""
    torch, eyes, networks, _ = _load()
    with torch.no_grad():
        numbers = eyes(torch.cat([_prepare(torch, i) for i in imgs]))  # each photo -> 768 numbers
        return sum(torch.softmax(net(numbers), dim=1) for net in networks) / len(networks)


def classify(image_bytes, k=5):
    """One photo of ONE food: return the top-k [{label, confidence}]."""
    img = _open(image_bytes)
    probs = _name([img])[0]
    classes = _load()[3]
    top = probs.topk(min(k, len(classes)))
    return [{"label": classes[i], "confidence": round(float(p), 4)} for p, i in zip(top.values, top.indices)]


# ── Several foods in one photo ───────────────────────────────────────────────

# The finder knows 365 everyday things.  These are the foods: {its name: our name}.
# None = it's food, but not one of ours, so the food model decides what to call it.
FINDER_FOODS = {
    "Apple": "apple", "Avocado": "avocado", "Banana": "banana", "Bread": "bread", "Broccoli": "broccoli",
    "Cabbage": "cabbage", "Carrot": "carrot", "Cheese": "cheese", "Coconut": "coconut", "Corn": "corn",
    "Cucumber": "cucumber", "Egg": "egg", "Eggplant": "aubergine", "Garlic": "garlic", "Grape": "grapes",
    "Green Onion": "spring onion", "Kiwi fruit": "kiwi", "Lemon": "lemon", "Lettuce": "lettuce",
    "Mango": "mango", "Mushroom": "mushroom", "Onion": "onion", "Orange/Tangerine": "orange",
    "Pasta": "pasta", "Peach": "peach", "Pear": "pear", "Pepper": "bell pepper", "Pineapple": "pineapple",
    "Pomegranate": "pomegranate", "Potato": "potato", "Radish": "radish", "Shrimp": "prawns",
    "Strawberry": "strawberry", "Tomato": "tomato", "Watermelon": "watermelon",
    "Asparagus": None, "Cherry": None, "Durian": None, "Grapefruit": None, "Green Vegetables": None,
    "Green beans": None, "Hamimelon": None, "Nuts": None, "Okra": None, "Papaya": None, "Plum": None,
    "Pumpkin": None, "Red Cabbage": None,
}
MIN_FOUND = 0.5      # how sure the finder must be that something is there
FINDER_SAY = 0.5     # how much the finder's own idea of the name counts
MAX_OVERLAP = 0.55   # two boxes overlapping more than this are the same item
MAX_ITEMS = 40


def _load_finder():
    if "finder" in _cache:
        return _cache["finder"]
    torch = _load()[0]
    try:
        from transformers import DFineConfig, DFineForObjectDetection
    except ImportError as e:
        raise VisionUnavailable("transformers is not installed (pip install -r requirements-ml.txt).") from e
    if not os.path.exists(FINDER_PATH):
        raise VisionUnavailable("ml/food_locator.pt is missing.")
    ckpt = torch.load(FINDER_PATH, map_location="cpu", weights_only=True)
    finder = DFineForObjectDetection(DFineConfig.from_dict(json.loads(ckpt["config"])))
    finder.load_state_dict({k: v.float() if v.is_floating_point() else v for k, v in ckpt["state"].items()})
    finder.eval()
    _cache["finder"] = (finder, ckpt["labels"])
    return _cache["finder"]


def _overlap(a, b):
    """How much two boxes overlap: 0 = not at all, 1 = identical."""
    w = min(a[2], b[2]) - max(a[0], b[0])
    h = min(a[3], b[3]) - max(a[1], b[1])
    if w <= 0 or h <= 0:
        return 0.0
    shared = w * h
    return shared / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - shared)


def _find(img):
    """Boxes round each piece of food: [((left, top, right, bottom) in pixels, sureness, finder's name)]."""
    import numpy as np
    from PIL import Image
    torch = _load()[0]
    finder, labels = _load_finder()
    W, H = img.size
    small = np.asarray(img.resize((640, 640), Image.BILINEAR)).copy()
    x = torch.from_numpy(small).permute(2, 0, 1).float().unsqueeze(0) / 255
    with torch.no_grad():
        out = finder(pixel_values=x)
    sure, kind = out.logits[0].sigmoid().max(dim=1)
    found = []
    for i in sure.argsort(descending=True).tolist():
        if sure[i] < MIN_FOUND or len(found) >= MAX_ITEMS:
            break
        name = labels[int(kind[i])]
        if name not in FINDER_FOODS:
            continue                                      # a plate, a fridge, a hand...
        cx, cy, w, h = out.pred_boxes[0][i].tolist()
        box = (max(0, cx - w / 2) * W, max(0, cy - h / 2) * H, min(1, cx + w / 2) * W, min(1, cy + h / 2) * H)
        if box[2] - box[0] >= 2 and box[3] - box[1] >= 2:
            found.append((box, float(sure[i]), FINDER_FOODS[name]))
    return found


def _square(img, box):
    """Cut out a square round the box with a little space, so the food isn't stretched."""
    W, H = img.size
    side = min(W, H, 1.15 * max(box[2] - box[0], box[3] - box[1]))
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    left, top = min(max(cx - side / 2, 0), W - side), min(max(cy - side / 2, 0), H - side)
    return img.crop((int(left), int(top), int(left + side), int(top + side)))


def scan(image_bytes):
    """One photo of SEVERAL foods.

    Returns [{label, count, confidence, alternatives, boxes}], one entry per kind of food.
    Boxes are fractions of the photo (left, top, width, height) so the page can draw them at any size.
    """
    img = _open(image_bytes)
    classes = _load()[3]
    W, H = img.size
    found = _find(img)
    if not found:                                         # nothing boxed, e.g. a close-up: name the whole photo
        found = [((0, 0, W, H), 0.0, None)]
        probs = _name([img])
    else:
        probs = _name([_square(img, box) for box, _, _ in found])

    # Mix the two opinions: mostly the food model, plus the finder's own guess.
    for row, (_, sure, hint) in zip(probs, found):
        if hint in classes:
            row.mul_(1 - FINDER_SAY * sure)
            row[classes.index(hint)] += FINDER_SAY * sure

    kept, groups = [], {}
    for row, (box, sure, _) in zip(probs, found):         # surest boxes come first
        if any(_overlap(box, other) >= MAX_OVERLAP for other in kept):
            continue
        kept.append(box)
        top = row.topk(min(4, len(classes)))
        label, confidence = classes[top.indices[0]], float(top.values[0])
        g = groups.setdefault(label, {"label": label, "count": 0, "confidence": 0, "alternatives": [], "boxes": []})
        g["count"] += 1
        if confidence > g["confidence"]:
            g["confidence"] = round(confidence, 4)
            g["alternatives"] = [classes[i] for i in top.indices[1:]]
        if sure:
            g["boxes"].append([round(box[0] / W, 4), round(box[1] / H, 4),
                               round((box[2] - box[0]) / W, 4), round((box[3] - box[1]) / H, 4)])
    return sorted(groups.values(), key=lambda g: -g["confidence"])


def model_info():
    """Training metrics (accuracy etc.) if a model has been trained."""
    if os.path.exists(META_PATH):
        with open(META_PATH) as f:
            return json.load(f)
    return None
