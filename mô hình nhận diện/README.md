# 🧠 AI Bird Classification Module (PyTorch / EfficientNet-B4)

Module AI đảm nhận việc **xây dựng tập dữ liệu chim tự nhiên tại Vườn Quốc gia Xuân Thủy**, **huấn luyện mô hình phân loại ảnh đa lớp (Fine-grained Bird Classification)**, **đánh giá định lượng**, và **suy luận (inference) trong hệ thống web**.

---

## 1. Quy trình thu thập & làm sạch dữ liệu (Data Engineering)

Thay vì chỉ dùng tập dữ liệu chuẩn có sẵn, dữ liệu huấn luyện được xây dựng riêng cho hệ chim VQG Xuân Thủy:

1. **Thu thập danh mục & chuẩn hóa tên khoa học:**
   - Crawl danh mục **234 loài chim** từ `vuonquocgiaxuanthuy.org.vn/he-chim` ([crawl_birds.py](../back%20end/scripts/data_pipeline/crawl_birds.py)).
   - Đối chiếu & chuẩn hóa tên khoa học nhị danh (*Genus species*) qua Wikipedia API và **Wikidata SPARQL** ([fix_bird_scientific_names.py](../back%20end/tools/fix_bird_scientific_names.py)).
2. **Crawl ảnh tự động từ iNaturalist & lọc chất lượng bằng OpenCV ([crawl_bird_images.py](../back%20end/scripts/data_pipeline/crawl_bird_images.py)):**
   - Truy vấn ảnh `quality_grade="research"`, ưu tiên bán kính **200 km** quanh VQG Xuân Thủy (`20.2333, 106.5167`), mục tiêu 70 ảnh/loài.
   - Kiểm tra chất lượng tự động (`ImageQualityChecker`):
     - Kích thước tối thiểu `400 × 400` px.
     - Độ sắc nét bằng **Laplacian Variance > 100** (loại ảnh mờ).
     - Tỷ lệ khung hình `<= 3.0`, dung lượng tối thiểu `5 KB`.
3. **Làm sạch & chọn lọc tập huấn luyện (`run_v3`):**
   - Kiểm tra toàn vẹn file bằng `PIL.Image.verify()`, lọc ảnh lỗi/mode không hỗ trợ: thu được **12,504 ảnh hợp lệ** trên 234 lớp ([cleaning_summary.csv](run_v3/reports/cleaning_summary.csv)).
   - **178/234 loài** đạt ngưỡng sẵn sàng nhận diện (`>= 50` ảnh).
   - Để tối ưu mật độ mẫu trên mỗi lớp, pipeline `run_v3` chọn **Top-50 loài** có đủ `70` ảnh/lớp = **3,500 ảnh** ([selected_classes.txt](run_v3/reports/selected_classes.txt)).

---

## 2. Lịch sử thử nghiệm & tiến hóa mô hình

| Phiên bản / Checkpoint | Kiến trúc | Số lớp | Val Acc | Ghi chú kỹ thuật |
|---|---|---:|---:|---|
| `resnet50 ver1 200 loài CUB 200.pth` | ResNet-50 (`2048 -> 200`) | 200 | — | Baseline ban đầu trên bộ CUB-200 |
| `best_resnet50_bird_classifier.pth` | ResNet-50 + MLP Head (`2048 -> 512 -> 178`) | 178 | 40.26% | Thử nghiệm toàn bộ 178 loài Xuân Thủy |
| `best_efficientnet_b4_bird_classifier.pth` | EfficientNet-B4 + Deep Head (`1792 -> 1024 -> 512 -> 178`) | 178 | 38.38% | Số lớp quá lớn so với ~50–70 ảnh/lớp gây khó hội tụ |
| `best_efficientnet_b4_top50_bird.pth` / `v2` | EfficientNet-B4 + Deep Head (`1792 -> 1024 -> 512 -> 50`) | 50 | 52.76% / 43.05% | Thu gọn về Top-50 loài có mật độ ảnh cao nhất |
| **`run_v3/.../model_final.pt` (Production)** | **EfficientNet-B4 + Lightweight Head (`Dropout(0.3) -> Linear(1792, 50)`)** | **50** | **47.81%** | **Pipeline chuẩn hóa, gọn nhẹ (68 MB, bỏ optimizer state), đạt 50.00% Test Acc** |

> *Lưu ý: Các checkpoint thử nghiệm (>100 MB) và bộ ảnh dataset (~26 GB) được đưa vào `.gitignore` để giữ repository gọn nhẹ; checkpoint triển khai chính thức `model_final.pt` (68 MB) và toàn bộ báo cáo đánh giá được giữ lại trong repo.*

---

## 3. Pipeline huấn luyện `run_v3` ([bird_classification_resnet50.ipynb](bird_classification_resnet50.ipynb))

- **Stratified Split (`SEED=42`):** `70% Train (2,449)` / `15% Val (525)` / `15% Test (526)`.
- **Cân bằng lớp & Augmentation:** `WeightedRandomSampler`, `RandomResizedCrop(224)`, `RandomHorizontalFlip`, `RandomRotation(15°)`, `ColorJitter`, `RandomErasing(p=0.15)`.
- **Regularization:** **Mixup** (`alpha=0.3`) + **Label Smoothing (`0.05`)** + **AdamW (`weight_decay=1e-2`)** + **CosineAnnealingLR** + **Early Stopping**.
- **2-Stage Transfer Learning:**
  1. **Stage 1 (`stage1_head`):** Đóng băng backbone EfficientNet-B4 (`IMAGENET1K_V1`), chỉ train classifier head (`lr=3e-4`, dừng ở epoch 22, best `val_acc=34.10%`).
  2. **Stage 2 (`stage2_finetune`):** Mở băng 3 feature blocks cuối, fine-tune với `lr=1e-4` (15 epochs, best `val_acc=47.81%`).

---

## 4. Kết quả đánh giá & Phân tích lỗi (Test Set)

Kết quả đo trên **526 ảnh Test** (không augmentation) từ [final_report.json](run_v3/train_20251218_175056/final_report.json) và [classification_report_test.txt](run_v3/train_20251218_175056/classification_report_test.txt):

- **Train Accuracy:** `84.40%` (`loss: 0.8741`)
- **Validation Accuracy:** `47.81%` (`loss: 1.8952`)
- **Test Accuracy:** **`50.00%`** (`loss: 1.8468` — gấp **25×** mức ngẫu nhiên `2.0%` trên 50 loài)
- **Macro Avg F1:** `0.4892` | **Weighted Avg F1:** `0.4917`
- **Một số loài đạt F1 nổi bật:** `006.Australasian_bushlark` (`0.9524`), `024.Blue_whistling` (`0.9167`), `091.Little_grebe` (`0.9091`), `028.Blyth's_leaf` (`0.8182`).

### Phân tích từ Ma trận nhầm lẫn ([confusion_matrix_test.png](run_v3/train_20251218_175056/confusion_matrix_test.png))
1. **Nhầm lẫn giữa các loài cùng họ/chi hình thái gần nhau:** `Curlew_sandpiper` ↔ `Broad-billed_sandpiper`, `Common_pochard` ↔ `Baer's_pochard` (*Aythya*), `Black-tailed_godwit` ↔ `Bar-tailed_godwit` (*Limosa*).
2. **Phát hiện trùng lớp dữ liệu trong Top-50:** Hai thư mục `012.Black_faced` và `017.Black-faced_bunting` thực chất đều ánh xạ về cùng một loài (`bird_id = 17`), làm chia đôi xác suất dự đoán (recall lần lượt `0.2727` và `0.3000`). Gộp hai lớp này và bổ sung thêm ảnh/crop vùng chim sẽ giúp cải thiện đáng kể độ chính xác ở phiên bản tiếp theo.

---

## 5. Suy luận độc lập (Standalone Inference)

Chạy kiểm thử nhanh trên một ảnh bất kỳ mà không cần khởi động web server:

```bash
python "mô hình nhận diện/predict.py" path/to/bird_image.jpg --top-k 5
```

Trong backend web ([recognition_service.py](../back%20end/services/recognition_service.py)), suy luận được tích hợp với:
- Load offline (`weights=None`), cache model theo `mtime`, tự động chọn CUDA/CPU.
- Phân ngưỡng 3 mức: `< 30%` (`unrecognized`), `30%–<50%` (`low_confidence` kèm Top-5), `>= 50%` (`recognized`).
- Ánh xạ nhãn định danh **50/50 lớp** sang CSDL qua [label_overrides_top50.json](../back%20end/services/label_overrides_top50.json).
