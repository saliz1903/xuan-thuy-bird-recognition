# 🐦 Bird Species Recognition & Conservation System — Xuan Thuy National Park

A full-stack web application powered by **PyTorch (EfficientNet-B4)** for automated wild bird species identification, biodiversity lookup across **234 native species** at Xuan Thuy National Park (Vietnam), interactive analytics, and a human-in-the-loop misidentification feedback workflow.

---

## 🌟 Key Engineering & AI Highlights

### 1. End-to-End Deep Learning & Data Pipeline ([AI Module Details](m%C3%B4%20h%C3%ACnh%20nh%E1%BA%ADn%20di%E1%BB%87n/README.md))
- **Real-World + Curated Dataset:** Combined real-world bird observations and field data collected directly at Xuan Thuy National Park with supplementary species metadata and images gathered via Python scripts from the official park portal and the **iNaturalist API** (`research` grade within a 200 km radius of the park).
- **Automated Data Curation & Quality Filtering:**
  - Standardized binomial scientific names (*Genus species*) via Wikipedia API and **Wikidata SPARQL** ([crawl_birds.py](back%20end/scripts/data_pipeline/crawl_birds.py), [fix_bird_scientific_names.py](back%20end/tools/fix_bird_scientific_names.py)).
  - Filtered blurry or low-resolution images automatically using **OpenCV** sharpness/size checks ([crawl_bird_images.py](back%20end/scripts/data_pipeline/crawl_bird_images.py)), yielding **12,504 valid images** across 234 species (**178 species** meeting the `>= 50` images readiness threshold).
- **Model Training & Iteration ([bird_classification_resnet50.ipynb](m%C3%B4%20h%C3%ACnh%20nh%E1%BA%ADn%20di%E1%BB%87n/bird_classification_resnet50.ipynb)):**
  - Iterated from ResNet-50 baselines (CUB-200 & 178-species) to an **EfficientNet-B4** classifier focused on the **Top-50 most well-represented species** (`70` images/class = `3,500` images) using a **2-stage transfer learning** strategy (classifier head warm-up followed by partial backbone fine-tuning with data augmentation and class-balanced sampling).
  - **Test Set Evaluation (526 held-out images, 50 classes):** `50.00%` Top-1 Accuracy (**25×** higher than the `2.0%` random baseline), `0.4892` Macro F1, `0.4917` Weighted F1, with per-class classification reports and a normalized confusion matrix for error analysis.
- **Production Inference Integration ([recognition_service.py](back%20end/services/recognition_service.py)):**
  - **Offline-ready PyTorch inference** (`weights=None`), `mtime`-based in-memory model caching, and automatic CPU/CUDA device selection.
  - **3-Tier Confidence Thresholding:** `< 30%` (`unrecognized`), `30% – < 50%` (`low_confidence`, returning Top-5 candidates), and `>= 50%` (`recognized`, linking full species profile).
  - **Deterministic Label-to-Species Mapping:** Resolved naming mismatches between dataset folders and database records across all 50 classes via [label_overrides_top50.json](back%20end/services/label_overrides_top50.json) ([generate_top50_label_overrides.py](back%20end/scripts/data_pipeline/generate_top50_label_overrides.py)).
  - **Human-in-the-Loop Feedback:** Users can flag incorrect predictions with the original uploaded image for admin review and future dataset refinement.

### 2. Full-Stack Web Architecture & Analytics
- **Backend (Flask + SQLAlchemy + SQLite):** Modular Blueprint architecture (`auth`, `crud`, `bird_service`, `recognition_service`, `statistics_service`, `feedback_service`) backed by a 10-table relational schema ([DATABASE_ERD.md](DATABASE_ERD.md)).
- **Frontend (HTML / CSS / Vanilla JS / Chart.js 4.4.1):**
  - Drag-and-drop AI recognition UI with a side-by-side **uploaded image vs. reference species comparison modal**, result bookmarking, and real-time admin resolution notifications.
  - Interactive analytics dashboard with 5 charts (confidence distribution, top recognized species, seasonal trends, **IUCN Red List VU/EN/CR** breakdown, 30-day activity) plus personalized per-user stats.
  - Unicode-aware Vietnamese species search (`debounced`, grid/list toggle, keyboard shortcuts) and a full Admin CRUD dashboard.

---

## 🏗️ Project Structure

```text
xuan-thuy-bird-recognition/
├── back end/
│   ├── app.py                              # Flask entrypoint & page routes
│   ├── models.py                           # SQLAlchemy ORM models (10 tables)
│   ├── init_db.py                          # Database initialization script
│   ├── requirements.txt                    # Web & AI inference dependencies
│   ├── auth/                               # Session auth & role-based access control
│   ├── crud/                               # Admin CRUD API (Users, Birds, AI Models, News, Activities, Reports)
│   ├── services/
│   │   ├── recognition_service.py          # PyTorch inference, Top-5, confidence thresholds & label mapping
│   │   ├── model_metadata.py               # Dataset & split statistics helper for Admin UI
│   │   ├── label_overrides_top50.json      # 50-class AI label -> bird_id mapping
│   │   ├── bird_service.py                 # Search & multi-criteria species filter API
│   │   ├── statistics_service.py           # System-wide, Red List & per-user analytics API
│   │   └── feedback_service.py             # Contact feedback & misidentification report workflow
│   ├── scripts/
│   │   ├── data_pipeline/                  # Web/iNaturalist crawlers, OpenCV quality checks & label sync
│   │   └── seed/                           # Schema migration & demo data seeding scripts
│   ├── tools/                              # Wikidata scientific name normalizer & doc helpers
│   ├── tests/                              # API smoke tests & DB inspection utility
│   └── instance/database.db                # Pre-populated SQLite demo database (234 species)
├── front end/
│   ├── templates/                          # Jinja2 HTML pages (index, nhandien, tracuu, thongke, admin, ...)
│   └── static/                             # CSS & JS modules (recognition_ui.js, thongke_charts.js, tracuu.js, ...)
├── mô hình nhận diện/
│   ├── README.md                           # AI training pipeline, model evolution & error analysis
│   ├── bird_classification_resnet50.ipynb  # 2-stage EfficientNet-B4 training notebook (run_v3)
│   ├── predict.py                          # Standalone CLI inference script
│   ├── requirements-training.txt           # Training & data-curation dependencies
│   └── run_v3/
│       ├── reports/                        # Cleaning summary, class counts & selected 50 classes
│       └── train_20251218_175056/          # model_final.pt (68MB), final_report.json, confusion_matrix_test.png
├── docs/                                   # Use Case, Sequence UML diagrams & documentation assets
├── dtbase mysql/                           # MySQL Workbench schema (.mwb)
├── DATABASE_ERD.md                         # Entity-Relationship Diagram documentation
├── run_backend_ai.ps1                      # One-click Windows setup (Python 3.11 + PyTorch CPU) & launch
└── .env.example                            # Sample environment variables
```

---

## 🚀 Quick Start

### Option 1: One-Click Setup on Windows (Python 3.11 + PyTorch CPU)
Run from the repository root:
```powershell
.\run_backend_ai.ps1
```

### Option 2: Manual Setup
Run from the repository root (`xuan-thuy-bird-recognition/`):
```bash
# 1. Create and activate a virtual environment (Python 3.10 or 3.11 recommended)
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate

# 2. Install web & inference dependencies
pip install -r "back end/requirements.txt"

# 3. (Optional) Configure environment variables
cp .env.example .env

# 4. Start the Flask server
python "back end/app.py"
```

Open **http://localhost:5000** in your browser.

### Demo Accounts
- **Regular User (for AI Recognition & Personal Stats):** `user001@example.com` / `123456` (or register a new account on the site)
- **Admin (for `/admin` Management Dashboard):** `admin@gmail.com` / `123456`

### Standalone CLI Inference (No Web Server Required)
```bash
python "mô hình nhận diện/predict.py" "front end/static/images/birds/amur_falcon.jpg" --top-k 5
```

---

## 🧪 Running Tests
```bash
python "back end/tests/comprehensive_test.py"
```

---

## 📌 Roadmap & Future Improvements
1. Merge the duplicate label pair (`012.Black_faced` and `017.Black-faced_bunting`) discovered during confusion matrix analysis and add a bird detector/cropper (e.g., YOLO) before classification to reduce background noise.
2. Expand model coverage from Top-50 to all **178 recognition-ready species** using user-contributed images and additional field/iNaturalist observations.
3. Complete live OAuth2 token verification (Google/Facebook) and SMTP email verification in `auth.py`.
