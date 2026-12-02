import json
import os
import re
import sqlite3
from difflib import SequenceMatcher

import torch


def normalize(s: str) -> str:
    if not s:
        return ""
    s = s.strip().lower()
    if "." in s:
        s = s.split(".", 1)[1]
    s = s.replace("_", " ").replace("-", " ")
    s = re.sub(r"[^a-z0-9\s']+", " ", s)
    s = " ".join(s.split())
    return s


def main():
    backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    workspace_root = os.path.dirname(backend_dir)
    model_path = os.path.join(
        workspace_root,
        "mô hình nhận diện",
        "run_v3",
        "train_20251218_175056",
        "model_final.pt",
    )
    db_path = os.path.join(workspace_root, "back end", "instance", "database.db")

    if not os.path.exists(model_path):
        raise FileNotFoundError(model_path)
    if not os.path.exists(db_path):
        raise FileNotFoundError(db_path)

    ckpt = torch.load(model_path, map_location="cpu")
    class_names = ckpt.get("class_names", [])
    if not isinstance(class_names, list) or not class_names:
        raise ValueError("Checkpoint missing class_names")

    con = sqlite3.connect(db_path)
    cur = con.cursor()
    cur.execute("SELECT id, name_vi, name_en, name_sci FROM birds")
    birds = cur.fetchall()
    con.close()

    # Build lookup by normalized English name.
    en_lookup = {}
    for bird_id, name_vi, name_en, name_sci in birds:
        key = normalize(name_en)
        if key and key not in en_lookup:
            en_lookup[key] = {
                "id": bird_id,
                "name_vi": name_vi,
                "name_en": name_en,
                "name_sci": name_sci,
            }

    # Also prepare a list for fuzzy matching
    bird_rows = []
    for bird_id, name_vi, name_en, name_sci in birds:
        bird_rows.append({
            "id": bird_id,
            "name_vi": name_vi,
            "name_en": name_en,
            "name_sci": name_sci,
            "norm_en": normalize(name_en),
            "norm_vi": normalize(name_vi),
        })

    overrides = {}  # label -> bird_id
    report_rows = []
    unmapped = []

    for lbl in class_names:
        key = normalize(lbl)
        hit = en_lookup.get(key)
        if hit:
            overrides[lbl] = int(hit["id"])
            report_rows.append({
                "label": lbl,
                "match": "exact_en",
                "score": 1.0,
                "bird": hit,
            })
            continue

        # Prefix match (very common for abbreviated dataset folder names)
        prefix_candidates = []
        if key and len(key) >= 4:
            for b in bird_rows:
                if b["norm_en"] and b["norm_en"].startswith(key):
                    prefix_candidates.append(("en", b))
                elif b["norm_vi"] and b["norm_vi"].startswith(key):
                    prefix_candidates.append(("vi", b))

        if prefix_candidates:
            # Pick the closest by shortest remaining suffix (most specific start).
            best_src, best_bird = sorted(
                prefix_candidates,
                key=lambda t: (len((t[1]["norm_en"] or t[1]["norm_vi"]) or ""), t[1]["id"]),
            )[0]

            overrides[lbl] = int(best_bird["id"])
            report_rows.append({
                "label": lbl,
                "match": f"prefix_{best_src}",
                "score": 1.0,
                "bird": {
                    "id": best_bird["id"],
                    "name_vi": best_bird["name_vi"],
                    "name_en": best_bird["name_en"],
                    "name_sci": best_bird["name_sci"],
                },
            })
            continue

        # Fuzzy match on English/Vietnamese name to reduce manual work.
        best = None
        best_score = 0.0
        for b in bird_rows:
            for cand in (b["norm_en"], b["norm_vi"]):
                if not cand:
                    continue
                s = SequenceMatcher(None, key, cand).ratio()
                if s > best_score:
                    best_score = s
                    best = b

        # Auto-accept only if very confident to avoid wrong detail pages.
        if best and best_score >= 0.87:
            overrides[lbl] = int(best["id"])
            report_rows.append({
                "label": lbl,
                "match": "fuzzy",
                "score": float(best_score),
                "bird": {
                    "id": best["id"],
                    "name_vi": best["name_vi"],
                    "name_en": best["name_en"],
                    "name_sci": best["name_sci"],
                },
            })
        else:
            unmapped.append(lbl)
            report_rows.append({
                "label": lbl,
                "match": "unmapped",
                "score": float(best_score),
                "suggested_bird": {
                    "id": best["id"],
                    "name_vi": best["name_vi"],
                    "name_en": best["name_en"],
                    "name_sci": best["name_sci"],
                } if best else None,
            })

    out_dir = os.path.join(backend_dir, "services")
    out_path = os.path.join(out_dir, "label_overrides_top50.generated.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(overrides, f, ensure_ascii=False, indent=2)

    report_path = os.path.join(out_dir, "label_overrides_top50.generated_report.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump({
            "mapped": len(overrides),
            "total": len(class_names),
            "unmapped": unmapped,
            "rows": report_rows,
        }, f, ensure_ascii=False, indent=2)

    print("Wrote:", out_path)
    print("Wrote:", report_path)
    print("Mapped:", len(overrides), "/", len(class_names))
    if unmapped:
        print("Unmapped labels (fill these manually):")
        for u in unmapped:
            print(" -", u)


if __name__ == "__main__":
    main()
