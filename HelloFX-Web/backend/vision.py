"""Food photo classifier used by POST /api/vision/classify.

The model is trained offline by ml/train.py; the small trained head is saved to
ml/head.pt (the ImageNet backbone is downloaded once by torchvision and cached).  Torch is
an OPTIONAL dependency (it is ~200 MB), so it is imported lazily: if torch or
the model file is missing, the rest of the API still works and this endpoint
answers 503 with an explanation instead of crashing the whole server.
"""
import io
import json
import os

MODEL_PATH = os.environ.get("EATINEATOUT_MODEL", os.path.join(os.path.dirname(__file__), "ml", "head.pt"))
META_PATH = os.path.join(os.path.dirname(__file__), "ml", "metrics.json")


class VisionUnavailable(Exception):
    """Raised when the ML model can't be used (no torch, or not trained yet)."""


_cache = {}  # loaded model is kept in memory so we only pay the load cost once


def _load():
    if "model" in _cache:
        return _cache["model"]
    try:
        import torch
        from torchvision import models, transforms
    except ImportError as e:
        raise VisionUnavailable("PyTorch is not installed (pip install -r requirements-ml.txt).") from e
    if not os.path.exists(MODEL_PATH):
        raise VisionUnavailable("No trained model found. Run: python ml/train.py")

    ckpt = torch.load(MODEL_PATH, map_location="cpu", weights_only=True)
    classes = ckpt["classes"]
    # Same architecture as training: frozen pretrained ResNet-18 + our trained head.
    backbone = models.resnet18(weights=models.ResNet18_Weights.IMAGENET1K_V1)
    backbone.fc = torch.nn.Identity()
    head = torch.nn.Linear(ckpt["feature_dim"], len(classes))
    head.load_state_dict(ckpt["head"])
    backbone.eval(); head.eval()
    tf = transforms.Compose([
        transforms.Resize(256), transforms.CenterCrop(224), transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),  # ImageNet stats
    ])
    _cache["model"] = (torch, backbone, head, tf, classes)
    return _cache["model"]


def classify(image_bytes, k=5):
    """Return the top-k [{label, confidence}] for one image."""
    torch, backbone, head, tf, classes = _load()
    from PIL import Image
    try:
        img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    except Exception as e:
        raise ValueError("Could not read that file as an image.") from e
    with torch.no_grad():
        logits = head(backbone(tf(img).unsqueeze(0)))
        probs = torch.softmax(logits, dim=1)[0]
        top = torch.topk(probs, min(k, len(classes)))
    return [{"label": classes[i], "confidence": round(float(p), 4)} for p, i in zip(top.values, top.indices)]


def model_info():
    """Training metrics (accuracy etc.) if a model has been trained."""
    if os.path.exists(META_PATH):
        with open(META_PATH) as f:
            return json.load(f)
    return None
