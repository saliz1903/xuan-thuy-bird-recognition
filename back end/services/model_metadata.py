"""Lightweight helpers for AI model metadata (no torch imports).

Used by admin CRUD APIs to show model version, weights path, and dataset statistics.
"""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass


_IMG_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif"}


def _workspace_root() -> str:
    # back end/services/model_metadata.py -> back end -> workspace root
    return os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def _count_images_in_dir(path: str) -> int:
    total = 0
    for _, _, files in os.walk(path):
        for fn in files:
            if os.path.splitext(fn)[1].lower() in _IMG_EXTS:
                total += 1
    return total


def _list_class_dirs(root: str) -> list[str]:
    try:
        entries = os.listdir(root)
    except FileNotFoundError:
        return []

    out: list[str] = []
    for name in entries:
        full = os.path.join(root, name)
        if os.path.isdir(full):
            out.append(full)
    return out


@dataclass(frozen=True)
class DatasetStats:
    classes: int
    images_total: int
    images_per_class: int | None
    per_class_min: int | None
    per_class_max: int | None
    per_class_avg: float | None

    def to_dict(self) -> dict:
        return {
            "classes": self.classes,
            "images_total": self.images_total,
            "images_per_class": self.images_per_class,
            "per_class_min": self.per_class_min,
            "per_class_max": self.per_class_max,
            "per_class_avg": self.per_class_avg,
        }


_DATASET_CACHE: dict[str, tuple[float, DatasetStats]] = {}
_CACHE_TTL_SECONDS = 30.0


def compute_dataset_stats(dataset_root: str) -> DatasetStats | None:
    if not dataset_root or not os.path.isdir(dataset_root):
        return None

    now = time.time()
    cached = _DATASET_CACHE.get(dataset_root)
    if cached and (now - cached[0]) < _CACHE_TTL_SECONDS:
        return cached[1]

    class_dirs = _list_class_dirs(dataset_root)
    if not class_dirs:
        return None

    per_class = [_count_images_in_dir(d) for d in class_dirs]
    classes = len(per_class)
    images_total = sum(per_class)

    per_min = min(per_class) if per_class else None
    per_max = max(per_class) if per_class else None
    per_avg = (images_total / classes) if classes else None

    images_per_class = None
    if per_min is not None and per_max is not None and per_min == per_max:
        images_per_class = per_min

    stats = DatasetStats(
        classes=classes,
        images_total=images_total,
        images_per_class=images_per_class,
        per_class_min=per_min,
        per_class_max=per_max,
        per_class_avg=float(per_avg) if per_avg is not None else None,
    )

    _DATASET_CACHE[dataset_root] = (now, stats)
    return stats


def _find_latest_final_report(run_root: str) -> str | None:
    """Return path to newest final_report.json under run_root, if any."""
    if not run_root or not os.path.isdir(run_root):
        return None

    candidates: list[tuple[float, str]] = []
    try:
        for name in os.listdir(run_root):
            if not name.startswith("train_"):
                continue
            report_path = os.path.join(run_root, name, "final_report.json")
            if os.path.isfile(report_path):
                candidates.append((os.path.getmtime(report_path), report_path))
    except FileNotFoundError:
        return None

    if not candidates:
        return None

    candidates.sort(key=lambda x: x[0], reverse=True)
    return candidates[0][1]


def load_split_stats_if_matches_total(workspace_root: str, dataset_total: int | None) -> dict | None:
    """Load train/val/test counts from latest final_report.json, but only if totals match."""
    if dataset_total is None:
        return None

    run_root = os.path.join(workspace_root, "mô hình nhận diện", "run_v3")
    report_path = _find_latest_final_report(run_root)
    if not report_path:
        return None

    try:
        with open(report_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return None

    train = data.get("train_size")
    val = data.get("val_size")
    test = data.get("test_size")

    if not all(isinstance(x, int) for x in [train, val, test]):
        return None

    if (train + val + test) != dataset_total:
        return None

    return {"train": train, "val": val, "test": test}


def get_top50_dataset_info() -> dict | None:
    """Return dataset stats for the crawled Top-50 dataset if present.

    Prefers mô hình nhận diện/top50_dataset, fallback to run_v3/filtered_dataset.
    """
    root = _workspace_root()
    candidates = [
        os.path.join(root, "mô hình nhận diện", "top50_dataset"),
        os.path.join(root, "mô hình nhận diện", "run_v3", "filtered_dataset"),
    ]

    chosen = None
    for c in candidates:
        if os.path.isdir(c):
            chosen = c
            break

    if not chosen:
        return None

    stats = compute_dataset_stats(chosen)
    if not stats:
        return None

    out = stats.to_dict()
    split = load_split_stats_if_matches_total(root, stats.images_total)
    if split:
        out.update(split)

    # For debugging/traceability in admin UI.
    out["dataset_path"] = chosen
    return out
