# 🐦 Hệ Thống Nhận Diện & Tra Cứu Loài Chim — Vườn Quốc Gia Xuân Thủy

Ứng dụng Web Full-stack tích hợp **Deep Learning (PyTorch / EfficientNet-B4)** hỗ trợ nhận diện tự động loài chim từ hình ảnh tự nhiên, tra cứu thông tin sinh học – bảo tồn (**234 loài chim** tại VQG Xuân Thủy), thống kê đa chiều và quy trình phản hồi cải thiện mô hình (*Human-in-the-loop*).

---

## 🌟 Điểm nhấn kỹ thuật (Đặc biệt phần AI / DL)

### 1. Pipeline Deep Learning & Dữ liệu tự xây dựng ([chi tiết tại đây](mô%20hình%20nhận%20diện/README.md))
- **Data Engineering tự động:**
  - Crawl danh mục **234 loài chim** từ website VQG Xuân Thủy và chuẩn hóa tên khoa học qua Wikipedia API / **Wikidata SPARQL** ([crawl_birds.py](back%20end/scripts/data_pipeline/crawl_birds.py), [fix_bird_scientific_names.py](back%20end/tools/fix_bird_scientific_names.py)).
  - Crawl ảnh huấn luyện từ **iNaturalist API** (`research grade`, bán kính 200 km quanh VQG Xuân Thủy) kết hợp **OpenCV Laplacian Variance (`> 100`)** để lọc ảnh mờ tự động ([crawl_bird_images.py](back%20end/scripts/data_pipeline/crawl_bird_images.py)).
  - Thu được **12,504 ảnh hợp lệ** (`178/234` loài đạt ngưỡng `>= 50` ảnh sẵn sàng nhận diện).
- **Huấn luyện & Tinh chỉnh mô hình ([bird_classification_resnet50.ipynb](mô%20hình%20nhận%20diện/bird_classification_resnet50.ipynb)):**
  - Trải qua nhiều vòng thử nghiệm: ResNet-50 (CUB-200 & 178 loài) → EfficientNet-B4 (178 loài) → **EfficientNet-B4 Top-50 (`run_v3`)**.
  - **Chiến lược `run_v3`:** Stratified Split (`70/15/15`), `WeightedRandomSampler`, Augmentation (`RandomResizedCrop`, `Rotation`, `ColorJitter`, `RandomErasing`), **Mixup (`alpha=0.3`)**, **Label Smoothing (`0.05`)**, **2-Stage Transfer Learning** (Stage 1 đóng băng backbone train head với `AdamW + CosineAnnealingLR`; Stage 2 mở băng 3 feature blocks cuối để fine-tune).
  - **Kết quả Test (526 ảnh, 50 lớp):** `Test Accuracy = 50.00%` (gấp 25× baseline ngẫu nhiên `2%`), `Macro F1 = 0.4892`, `Weighted F1 = 0.4917`, kèm ma trận nhầm lẫn và báo cáo chi tiết từng lớp.
- **Triển khai suy luận thực tế ([recognition_service.py](back%20end/services/recognition_service.py)):**
  - Suy luận PyTorch hoàn toàn **offline** (`weights=None`), cache model theo `mtime`, hỗ trợ GPU/CPU.
  - **Phân tầng độ tin cậy 3 mức:** `< 30%` (`unrecognized`), `30% – < 50%` (`low_confidence` trả Top-5 ứng viên), `>= 50%` (`recognized` gắn chi tiết loài).
  - **Ánh xạ nhãn xác định 50/50 lớp** sang CSDL qua [label_overrides_top50.json](back%20end/services/label_overrides_top50.json) (sinh từ [generate_top50_label_overrides.py](back%20end/scripts/data_pipeline/generate_top50_label_overrides.py) với exact + prefix + fuzzy `SequenceMatcher`).
  - **Human-in-the-loop:** Cho phép người dùng báo cáo nhận diện sai kèm ảnh gốc để Admin thẩm định và thu thập dữ liệu cải thiện mô hình.

### 2. Kiến trúc Web Full-stack & Phân tích dữ liệu
- **Backend (Flask + SQLAlchemy + SQLite):** Tổ chức theo Blueprint (`auth`, `crud`, `bird_service`, `recognition_service`, `statistics_service`, `feedback_service`), thiết kế 10 bảng nghiệp vụ ([DATABASE_ERD.md](DATABASE_ERD.md)).
- **Frontend (HTML / CSS / Vanilla JS / Chart.js 4.4.1):**
  - Giao diện nhận diện kéo-thả ảnh, modal **so sánh trực quan ảnh upload với ảnh chuẩn của loài**, lưu bookmark kết quả, nhận thông báo xử lý báo cáo sai.
  - Dashboard thống kê 5 biểu đồ trực quan (phân bố độ tin cậy, Top loài, theo mùa, **Sách đỏ VU/EN/CR**, xu hướng 30 ngày) và thống kê cá nhân hóa theo tài khoản.
  - Trang tra cứu loài hỗ trợ tìm kiếm tiếng Việt (debounce, Grid/List, phím tắt) và trang Admin CRUD toàn diện.

---

## 🏗️ Cấu trúc thư mục dự án

```text
đồ án 2/
├── back end/
│   ├── app.py                              # Flask entrypoint & page routes
│   ├── models.py                           # SQLAlchemy ORM models (10 tables)
│   ├── init_db.py                          # Khởi tạo database mẫu
│   ├── requirements.txt                    # Dependencies cho Web & AI Inference
│   ├── auth/                               # Đăng ký, đăng nhập, phân quyền session
│   ├── crud/                               # Admin CRUD API (Users, Birds, AI Models, News, Activities, Reports)
│   ├── services/
│   │   ├── recognition_service.py          # PyTorch inference, Top-5, confidence threshold & label mapping
│   │   ├── model_metadata.py               # Thống kê dataset & split metrics cho Admin
│   │   ├── label_overrides_top50.json      # Ánh xạ 50 lớp AI -> bird_id
│   │   ├── bird_service.py                 # Tra cứu & lọc loài chim (hỗ trợ Unicode tiếng Việt)
│   │   ├── statistics_service.py           # API thống kê hệ thống, Sách đỏ & cá nhân hóa
│   │   └── feedback_service.py             # Phản hồi liên hệ & thông báo báo cáo sai
│   ├── scripts/
│   │   ├── data_pipeline/                  # Crawl loài/ảnh iNaturalist, lọc chất lượng, đồng bộ trạng thái AI
│   │   └── seed/                           # Migrate & seed dữ liệu demo
│   ├── tools/                              # Chuẩn hóa tên khoa học qua Wikidata, sinh ảnh tài liệu
│   ├── tests/                              # Kiểm thử API & xem dữ liệu DB
│   └── instance/database.db                # SQLite database demo (234 loài chim)
├── front end/
│   ├── templates/                          # Jinja2 HTML pages (index, nhandien, tracuu, thongke, admin, ...)
│   └── static/                             # CSS & JS modules (recognition_ui.js, thongke_charts.js, tracuu.js, ...)
├── mô hình nhận diện/
│   ├── README.md                           # Tài liệu chi tiết quá trình huấn luyện & đánh giá mô hình
│   ├── bird_classification_resnet50.ipynb  # Notebook huấn luyện 2-stage EfficientNet-B4 (run_v3)
│   ├── predict.py                          # Script suy luận CLI độc lập
│   ├── requirements-training.txt           # Dependencies cho training & data crawling
│   └── run_v3/
│       ├── reports/                        # Cleaning summary, class counts, selected 50 classes
│       └── train_20251218_175056/          # model_final.pt (68MB), final_report.json, confusion_matrix_test.png
├── docs/                                   # Sơ đồ Use Case, Sequence UML & tài liệu minh họa
├── dtbase mysql/                           # Thiết kế CSDL MySQL Workbench (.mwb)
├── DATABASE_ERD.md                         # Sơ đồ ERD chi tiết
├── run_backend_ai.ps1                      # Script tự động cài đặt Python 3.11 + PyTorch CPU & chạy server (Windows)
└── .env.example                            # Biến môi trường mẫu
```

---

## 🚀 Hướng dẫn cài đặt & chạy nhanh

### Cách 1: Chạy nhanh trên Windows (Tự động cài venv + PyTorch CPU)
```powershell
.\run_backend_ai.ps1
```

### Cách 2: Cài đặt thủ công
```bash
# 1. Tạo và kích hoạt môi trường ảo (khuyến nghị Python 3.10 / 3.11)
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate

# 2. Cài đặt thư viện
pip install -r "back end/requirements.txt"

# 3. (Tùy chọn) Tạo file .env từ .env.example
cp .env.example .env

# 4. Chạy server Flask
python "back end/app.py"
```

Truy cập ứng dụng tại: **http://localhost:5000**

- **Tài khoản Admin demo:** `admin@gmail.com` / `123456`
- **Thử suy luận AI nhanh qua CLI:**
  ```bash
  python "mô hình nhận diện/predict.py" path/to/bird.jpg --top-k 5
  ```

---

## 🧪 Kiểm thử
```bash
python "back end/tests/comprehensive_test.py"
```

---

## 📌 Hướng phát triển tiếp theo
1. Gộp 2 nhãn trùng `012.Black_faced` và `017.Black-faced_bunting` trong tập Top-50 và áp dụng Bird Detection/Crop (YOLO/Faster R-CNN) trước bước phân loại để giảm nhiễu nền.
2. Mở rộng mô hình lên toàn bộ **178 loài** đạt chuẩn dữ liệu bằng cách bổ sung thêm ảnh qua nguồn phản hồi người dùng và eBird/iNaturalist.
3. Hoàn thiện xác thực OAuth2 (Google/Facebook) và gửi email SMTP thật trong `auth.py`.
