# 🧠 AI Bird Classification Module (PyTorch / EfficientNet-B4)

This module handles **custom dataset curation for Xuan Thuy National Park**, **fine-grained multi-class bird classification training**, **quantitative evaluation**, and **production inference**.

---

## 1. Data Collection & Curation Pipeline

The training dataset combines real-world bird observations and photos collected directly at **Xuan Thuy National Park** with supplementary species records and images gathered via Python automation:

1. **Species Catalog & Taxonomic Standardization:**
   - Crawled **234 bird species** from `vuonquocgiaxuanthuy.org.vn/he-chim` ([crawl_birds.py](../back%20end/scripts/data_pipeline/crawl_birds.py)).
   - Normalized binomial scientific names (*Genus species*) using the Wikipedia API and **Wikidata SPARQL** ([fix_bird_scientific_names.py](../back%20end/tools/fix_bird_scientific_names.py)).
2. **Automated Image Collection & OpenCV Quality Filtering ([crawl_bird_images.py](../back%20end/scripts/data_pipeline/crawl_bird_images.py)):**
   - Queried the **iNaturalist API** (`quality_grade="research"`, prioritizing observations within a **200 km** radius of Xuan Thuy National Park `20.2333, 106.5167`, targeting 70 images/species).
   - Validated downloaded images automatically via `ImageQualityChecker`: minimum resolution `400 × 400` px, sharpness check via **OpenCV Laplacian Variance (> 100)** to discard blurry photos, aspect ratio `<= 3.0`, and minimum file size `5 KB`.
3. **Training Set Cleaning & Selection (`run_v3`):**
   - Verified file integrity via `PIL.Image.verify()`, yielding **12,504 valid images** across 234 folders ([cleaning_summary.csv](run_v3/reports/cleaning_summary.csv)).
   - **178/234 species** met the readiness threshold (`>= 50` images).
   - To maintain balanced per-class sample density, `run_v3` selected the **Top-50 species** with `70` images/class = **3,500 images** ([selected_classes.txt](run_v3/reports/selected_classes.txt)).

---

## 2. Experiment Evolution

| Checkpoint | Architecture | Classes | Val Acc | Notes |
|---|---|---:|---:|---|
| `resnet50 ver1 200 loài CUB 200.pth` | ResNet-50 (`2048 -> 200`) | 200 | — | Initial baseline on CUB-200 |
| `best_resnet50_bird_classifier.pth` | ResNet-50 + MLP Head (`2048 -> 512 -> 178`) | 178 | 40.26% | Full 178 Xuan Thuy species |
| `best_efficientnet_b4_bird_classifier.pth` | EfficientNet-B4 + Deep Head (`1792 -> 1024 -> 512 -> 178`) | 178 | 38.38% | High class count vs. 50–70 imgs/class limited convergence |
| `best_efficientnet_b4_top50_bird.pth` / `v2` | EfficientNet-B4 + Deep Head (`1792 -> 1024 -> 512 -> 50`) | 50 | 52.76% / 43.05% | Scoped to Top-50 classes with highest sample density |
| **`run_v3/.../model_final.pt` (Production)** | **EfficientNet-B4 + Lightweight Head (`Dropout(0.3) -> Linear(1792, 50)`)** | **50** | **47.81%** | **Reproducible pipeline, compact 68 MB deployment checkpoint, 50.00% Test Acc** |

> *Note: Large experimental `.pth` checkpoints (>100 MB) and the 26 GB image dataset folders are excluded via `.gitignore`; the production checkpoint `model_final.pt` (68 MB) and all evaluation reports are tracked in the repository.*

---

## 3. Training Pipeline `run_v3` ([bird_classification_resnet50.ipynb](bird_classification_resnet50.ipynb))

- **Stratified Split (`SEED=42`):** `70% Train (2,449)` / `15% Val (525)` / `15% Test (526)`.
- **Sampling & Augmentation:** `WeightedRandomSampler`, `RandomResizedCrop(224)`, `RandomHorizontalFlip`, `RandomRotation(15°)`, `ColorJitter`, `RandomErasing(p=0.15)`.
- **Regularization & Optimization:** Mixup (`alpha=0.3`), Label Smoothing (`0.05`), AdamW (`weight_decay=1e-2`), CosineAnnealingLR, and Early Stopping.
- **2-Stage Transfer Learning:**
  1. **Stage 1 (`stage1_head`):** Freeze EfficientNet-B4 backbone (`IMAGENET1K_V1`) and train the classifier head (`lr=3e-4`, early-stopped at epoch 22, best `val_acc=34.10%`).
  2. **Stage 2 (`stage2_finetune`):** Unfreeze the last 3 feature blocks and fine-tune (`lr=1e-4`, 15 epochs, best `val_acc=47.81%`).

---

## 4. Test Evaluation & Error Analysis

Evaluated on **526 held-out test images** without augmentation ([final_report.json](run_v3/train_20251218_175056/final_report.json), [classification_report_test.txt](run_v3/train_20251218_175056/classification_report_test.txt)):

- **Train Accuracy:** `84.40%` (`loss: 0.8741`)
- **Validation Accuracy:** `47.81%` (`loss: 1.8952`)
- **Test Accuracy:** **`50.00%`** (`loss: 1.8468` — **25×** higher than the `2.0%` random baseline across 50 classes)
- **Macro Avg F1:** `0.4892` | **Weighted Avg F1:** `0.4917`
- **Top-performing species:** `006.Australasian_bushlark` (`0.9524` F1), `024.Blue_whistling` (`0.9167`), `091.Little_grebe` (`0.9091`), `028.Blyth's_leaf` (`0.8182`).

### Insights from [confusion_matrix_test.png](run_v3/train_20251218_175056/confusion_matrix_test.png)
1. **Intra-family visual similarity:** Most misclassifications occur between closely related species within the same family/genus (e.g., `Curlew_sandpiper` ↔ `Broad-billed_sandpiper`, `Common_pochard` ↔ `Baer's_pochard` in *Aythya*, `Black-tailed_godwit` ↔ `Bar-tailed_godwit` in *Limosa*).
2. **Duplicate folder class detected:** `012.Black_faced` and `017.Black-faced_bunting` both map to the same species (`bird_id = 17`), splitting prediction probability across two output nodes (`0.2727` and `0.3000` recall). Merging these classes is a direct win for the next training iteration.

---

## 5. Standalone Inference

Run quick CLI inference on any image without launching the web server:

```bash
python "mô hình nhận diện/predict.py" "front end/static/images/birds/amur_falcon.jpg" --top-k 5
```

In the Flask backend ([recognition_service.py](../back%20end/services/recognition_service.py)), inference runs offline (`weights=None`) with `mtime`-based model caching, 3-tier confidence thresholds (`<30%` unrecognized, `30–50%` Top-5 candidates, `>=50%` recognized), and deterministic label overrides ([label_overrides_top50.json](../back%20end/services/label_overrides_top50.json)).
