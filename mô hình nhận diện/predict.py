"""Standalone CLI inference for the Xuan Thuy Bird Classifier (EfficientNet-B4).

Usage:
    python "mô hình nhận diện/predict.py" path/to/bird.jpg --top-k 5
"""

from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path

import torch
import torch.nn as nn
import torch.nn.functional as F
import torchvision
from PIL import Image
from torchvision import transforms


WORKSPACE_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MODEL_PATH = Path(__file__).resolve().parent / "run_v3" / "train_20251218_175056" / "model_final.pt"
LABEL_OVERRIDES_PATH = WORKSPACE_ROOT / "back end" / "services" / "label_overrides_top50.json"
DB_PATH = WORKSPACE_ROOT / "back end" / "instance" / "database.db"


def build_efficientnet_b4(num_classes: int) -> nn.Module:
    """Rebuild the exact EfficientNet-B4 architecture used during run_v3 training."""
    model = torchvision.models.efficientnet_b4(weights=None)
    in_features = model.classifier[1].in_features
    model.classifier[1] = nn.Sequential(
        nn.Dropout(p=0.3),
        nn.Linear(in_features, num_classes),
    )
    return model


def load_checkpoint(model_path: Path, device: torch.device):
    ckpt = torch.load(model_path, map_location="cpu", weights_only=False)
    class_names = ckpt["class_names"]
    img_size = int(ckpt.get("img_size", 224))

    model = build_efficientnet_b4(len(class_names))
    model.load_state_dict(ckpt["model"], strict=True)
    model.to(device)
    model.eval()

    transform = transforms.Compose([
        transforms.Resize((img_size, img_size)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])
    return model, transform, class_names


def load_bird_lookup() -> dict[str, dict]:
    """Optionally resolve class labels to Vietnamese/scientific names via overrides + SQLite."""
    if not LABEL_OVERRIDES_PATH.exists() or not DB_PATH.exists():
        return {}

    overrides = json.loads(LABEL_OVERRIDES_PATH.read_text(encoding="utf-8"))
    conn = sqlite3.connect(str(DB_PATH))
    try:
        rows = conn.execute("SELECT id, name_vi, name_en, name_sci FROM birds").fetchall()
    finally:
        conn.close()

    by_id = {
        int(r[0]): {"id": r[0], "name_vi": r[1], "name_en": r[2], "name_sci": r[3]}
        for r in rows
    }
    return {lbl: by_id[int(bid)] for lbl, bid in overrides.items() if isinstance(bid, int) and bid in by_id}


@torch.no_grad()
def predict(image_path: Path, model_path: Path, top_k: int = 5) -> list[dict]:
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model, transform, class_names = load_checkpoint(model_path, device)
    bird_lookup = load_bird_lookup()

    image = Image.open(image_path).convert("RGB")
    tensor = transform(image).unsqueeze(0).to(device)
    probs = F.softmax(model(tensor), dim=1).squeeze(0)

    k = min(top_k, probs.numel())
    scores, indices = torch.topk(probs, k=k)

    results = []
    for score, idx in zip(scores.tolist(), indices.tolist()):
        label = class_names[int(idx)]
        results.append({
            "label": label,
            "confidence": round(score * 100.0, 2),
            "bird": bird_lookup.get(label),
        })
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Run inference with the Xuan Thuy EfficientNet-B4 bird classifier.")
    parser.add_argument("image", type=Path, help="Path to input bird image")
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL_PATH, help="Path to model_final.pt")
    parser.add_argument("--top-k", type=int, default=5, help="Number of top predictions to show")
    args = parser.parse_args()

    if not args.image.exists():
        raise FileNotFoundError(f"Image not found: {args.image}")
    if not args.model.exists():
        raise FileNotFoundError(f"Model checkpoint not found: {args.model}")

    preds = predict(args.image, args.model, top_k=args.top_k)
    top1 = preds[0]["confidence"]
    status = "recognized (>=50%)" if top1 >= 50 else ("low_confidence (30-50%)" if top1 >= 30 else "unrecognized (<30%)")

    print(f"Status: {status}")
    for rank, item in enumerate(preds, start=1):
        bird = item["bird"]
        extra = f" -> {bird['name_vi']} ({bird['name_sci']})" if bird else ""
        print(f"  {rank}. {item['label']}: {item['confidence']:.2f}%{extra}")


if __name__ == "__main__":
    main()
