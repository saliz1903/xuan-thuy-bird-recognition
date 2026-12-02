"""AI Recognition Service - Nhận diện loài chim bằng AI"""

from __future__ import annotations
from flask import Blueprint, jsonify, request, session
from models import db, RecognitionResult, Bird, AIModel, MisidentificationReport, RecognitionBookmark, User
from werkzeug.utils import secure_filename
import os
import json
from datetime import datetime
from PIL import Image
from sqlalchemy import func
import re
from difflib import SequenceMatcher

# Optional dependency: allow running the web app without PyTorch installed.
# Recognition endpoints will return a helpful error if torch isn't available.
TORCH_AVAILABLE = False
TORCH_IMPORT_ERROR: Exception | None = None
try:
    import torch  # type: ignore
    import torch.nn as nn  # type: ignore
    import torch.nn.functional as F  # type: ignore
    import torchvision  # type: ignore
    import torchvision.transforms as transforms  # type: ignore

    TORCH_AVAILABLE = True
except Exception as e:  # ImportError and also DLL load issues on Windows
    torch = None  # type: ignore
    nn = None  # type: ignore
    F = None  # type: ignore
    torchvision = None  # type: ignore
    transforms = None  # type: ignore
    TORCH_IMPORT_ERROR = e

recognition_service = Blueprint('recognition_service', __name__, url_prefix='/api/recognition')

# Configuration
UPLOAD_FOLDER = 'uploads/recognition'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB

# Ensure upload folder exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# ==========================================
# MODEL SETTINGS / CACHE
# ==========================================
_MODEL_CACHE = {}
_LABEL_OVERRIDE_CACHE = {}


def _workspace_root() -> str:
    # services/recognition_service.py -> back end -> workspace root
    return os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))


def _resolve_model_path(path_value: str | None) -> str | None:
    if not path_value:
        return None
    path_value = str(path_value).strip()
    if not path_value:
        return None

    # If it's an existing absolute path, use it.
    if os.path.isabs(path_value) and os.path.exists(path_value):
        return path_value

    # If DB stored something like "/models/x.pth" or "models/x.pth",
    # treat it as workspace-relative.
    cleaned = path_value.lstrip('/\\')
    candidate = os.path.join(_workspace_root(), cleaned)
    if os.path.exists(candidate):
        return candidate

    # Also try relative to backend folder.
    backend_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    candidate2 = os.path.join(backend_root, cleaned)
    if os.path.exists(candidate2):
        return candidate2

    # Give up; caller can fallback.
    return None


DEFAULT_MODEL_PATH = os.path.join(
    _workspace_root(),
    'mô hình nhận diện',
    'run_v3',
    'train_20251218_175056',
    'model_final.pt',
)


LABEL_OVERRIDES_PATH = os.path.join(
    os.path.dirname(__file__),
    'label_overrides_top50.json',
)


def _get_device() -> object:
    if not TORCH_AVAILABLE:
        raise RuntimeError(
            "PyTorch is not installed in this Python environment. "
            "Install 'torch' and 'torchvision' (often requires Python 3.10/3.11 on Windows), "
            "or run the app in an environment that already has them. "
            f"Original import error: {TORCH_IMPORT_ERROR}"
        )
    return torch.device('cuda' if torch.cuda.is_available() else 'cpu')  # type: ignore[union-attr]


def _build_model(num_classes: int) -> object:
    if not TORCH_AVAILABLE:
        raise RuntimeError(
            "PyTorch is not installed in this Python environment. "
            "Install 'torch' and 'torchvision' to enable recognition. "
            f"Original import error: {TORCH_IMPORT_ERROR}"
        )
    # Must match training notebook: torchvision EfficientNet-B4 with a nested classifier[1].
    # IMPORTANT: do NOT request pretrained weights at inference time.
    # The checkpoint already contains trained weights; requesting IMAGENET weights
    # may trigger a network download and make recognition fail in offline envs.
    model = torchvision.models.efficientnet_b4(weights=None)
    in_features = model.classifier[1].in_features
    model.classifier[1] = nn.Sequential(
        nn.Dropout(p=0.3),
        nn.Linear(in_features, num_classes),
    )
    return model


def _normalize_label(label: str) -> str:
    if not label:
        return ''
    # ImageFolder labels look like "001.Amur_falcon".
    if '.' in label:
        label = label.split('.', 1)[1]
    label = label.replace('_', ' ').replace('-', ' ')
    label = label.lower()
    label = re.sub(r"[^a-z0-9\s']+", " ", label)
    label = ' '.join(label.split()).strip()
    return label


def _load_label_overrides() -> dict:
    """Load mapping overrides from class-label -> scientific name (or bird_id).

    File format example:
    {
      "001.Amur_falcon": "Falco amurensis",
      "Amur_falcon": "Falco amurensis"
    }
    """
    try:
        if not os.path.exists(LABEL_OVERRIDES_PATH):
            return {}

        mtime = os.path.getmtime(LABEL_OVERRIDES_PATH)
        cached = _LABEL_OVERRIDE_CACHE.get('data')
        if cached is not None and _LABEL_OVERRIDE_CACHE.get('mtime') == mtime:
            return cached

        with open(LABEL_OVERRIDES_PATH, 'r', encoding='utf-8') as f:
            data = json.load(f)

        if not isinstance(data, dict):
            data = {}

        _LABEL_OVERRIDE_CACHE['mtime'] = mtime
        _LABEL_OVERRIDE_CACHE['data'] = data
        return data
    except Exception as e:
        print(f"[WARN] Failed to load label overrides: {str(e)}")
        return {}


def _map_label_to_bird(label: str):
    # 1) Deterministic override mapping (preferred)
    overrides = _load_label_overrides()
    if overrides:
        keys_to_try = [label]
        if '.' in label:
            keys_to_try.append(label.split('.', 1)[1])

        for k in keys_to_try:
            if k in overrides:
                v = overrides.get(k)
                # Allow either bird_id int or scientific-name string.
                if isinstance(v, int):
                    b = Bird.query.get(v)
                    if b:
                        return b
                if isinstance(v, str) and v.strip():
                    sci = v.strip().lower()
                    b = Bird.query.filter(func.lower(Bird.name_sci) == sci).first()
                    if b:
                        return b

    normalized = _normalize_label(label)
    if not normalized:
        return None

    # Prefer name_en match, then name_sci / name_vi.
    bird = Bird.query.filter(func.lower(Bird.name_en) == normalized).first()
    if bird:
        return bird
    bird = Bird.query.filter(func.lower(Bird.name_sci) == normalized).first()
    if bird:
        return bird
    bird = Bird.query.filter(func.lower(Bird.name_vi) == normalized).first()
    if bird:
        return bird

    # Fuzzy fallback: try best match on English name first.
    try:
        birds = Bird.query.all()
        best = None
        best_score = 0.0

        for b in birds:
            candidates = [
                _normalize_label(b.name_en),
                _normalize_label(b.name_vi),
                _normalize_label(b.name_sci),
            ]
            for cand in candidates:
                if not cand:
                    continue
                score = SequenceMatcher(None, normalized, cand).ratio()
                if score > best_score:
                    best_score = score
                    best = b

        # Conservative threshold to avoid wrong details.
        if best and best_score >= 0.74:
            return best
    except Exception:
        pass

    return None

# ==========================================
# HELPER FUNCTIONS
# ==========================================
def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def save_uploaded_file(file):
    """Save uploaded file and return file path"""
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        # Add timestamp to filename to avoid conflicts
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{timestamp}_{filename}"
        filepath = os.path.join(UPLOAD_FOLDER, filename)
        file.save(filepath)
        return filepath
    return None


def load_ai_model(model_id=None):
    """
    Load AI model for bird recognition
    Returns: (used_model_id, model, transform, class_names)
    """
    try:
        if not TORCH_AVAILABLE:
            print(
                "[WARN] PyTorch (torch/torchvision) is not installed; recognition endpoints will be disabled. "
                f"Import error: {TORCH_IMPORT_ERROR}"
            )
            return None, None, None, None
        # Get active model or specific model from DB; fallback to bundled default path.
        ai_model = None
        configured_path = None
        file_path = None

        if model_id:
            ai_model = AIModel.query.get(model_id)
        else:
            ai_model = AIModel.query.filter_by(is_active=True).first()

        used_model_id = ai_model.id if ai_model else None

        if ai_model and ai_model.file_path:
            configured_path = ai_model.file_path

        file_path = _resolve_model_path(configured_path) or _resolve_model_path(DEFAULT_MODEL_PATH)

        if not file_path:
            # Keep log compatible with what you saw, but include fallback info.
            if configured_path:
                print(f"[ERROR] Model file not found: {configured_path}")
            print(f"[ERROR] Model file not found: {DEFAULT_MODEL_PATH}")
            return None, None, None, None

        mtime = os.path.getmtime(file_path)
        cached = _MODEL_CACHE.get(file_path)
        if cached and cached.get('mtime') == mtime:
            return cached.get('model_id'), cached['model'], cached['transform'], cached['class_names']

        ckpt = torch.load(file_path, map_location='cpu')
        class_names = ckpt.get('class_names')
        if not isinstance(class_names, list) or not class_names:
            raise ValueError('Checkpoint missing class_names list')

        img_size = int(ckpt.get('img_size', 224))
        num_classes = len(class_names)

        model = _build_model(num_classes)
        model.load_state_dict(ckpt['model'], strict=True)
        device = _get_device()
        model.to(device)
        model.eval()

        transform = transforms.Compose([
            transforms.Resize((img_size, img_size)),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
        ])

        _MODEL_CACHE[file_path] = {
            'mtime': mtime,
            'model_id': used_model_id,
            'model': model,
            'transform': transform,
            'class_names': class_names,
        }

        return used_model_id, model, transform, class_names

    except Exception as e:
        print(f"[ERROR] Load AI model failed: {str(e)}")
        return None, None, None, None


def predict_bird(image_path, model_id=None):
    """
    Predict bird species from image
    Returns: (top5_predictions, used_model_id)
    top5_predictions: list[dict] each: {"label", "confidence", "bird"}
    """
    try:
        used_model_id, model, transform, class_names = load_ai_model(model_id)
        if not model:
            return [], None

        device = next(model.parameters()).device

        # Load and preprocess image
        image = Image.open(image_path).convert('RGB')

        tensor = transform(image).unsqueeze(0).to(device)
        with torch.no_grad():
            logits = model(tensor)
            probs = F.softmax(logits, dim=1).squeeze(0)

        topk = min(5, probs.numel())
        values, indices = torch.topk(probs, k=topk)

        predictions = []
        for score, idx in zip(values.tolist(), indices.tolist()):
            label = class_names[int(idx)] if int(idx) < len(class_names) else str(idx)
            bird = _map_label_to_bird(label)
            predictions.append({
                'label': label,
                'confidence': float(score),
                'bird': bird.to_dict() if bird else None,
            })

        return predictions, used_model_id

    except Exception as e:
        print(f"[ERROR] Prediction failed: {str(e)}")
        return [], None


# ==========================================
# RECOGNIZE BIRD
# ==========================================
@recognition_service.route('/recognize', methods=['POST'])
def recognize_bird():
    """
    Recognize bird from uploaded image
    Form data:
    - image: image file
    - model_id: (optional) specific model ID
    """
    try:
        # Require login as normal user
        user_id = session.get('user_id')
        role = session.get('role')
        if not user_id or role != 'user':
            return jsonify({'success': False, 'message': 'Vui lòng đăng nhập tài khoản user để sử dụng tính năng nhận diện'}), 401

        # Check if file is present
        if 'image' not in request.files:
            return jsonify({'success': False, 'message': 'Không có ảnh được tải lên'}), 400

        file = request.files['image']
        if file.filename == '':
            return jsonify({'success': False, 'message': 'Không có ảnh được chọn'}), 400

        # Check file size
        file.seek(0, os.SEEK_END)
        file_size = file.tell()
        file.seek(0)
        if file_size > MAX_FILE_SIZE:
            return jsonify({'success': False, 'message': 'Ảnh quá lớn (tối đa 10MB)'}), 400

        # Save file
        image_path = save_uploaded_file(file)
        if not image_path:
            return jsonify({'success': False, 'message': 'Định dạng ảnh không hợp lệ'}), 400

        # Get model_id from form data
        model_id = request.form.get('model_id', type=int)

        # Predict
        predictions, used_model_id = predict_bird(image_path, model_id)
        if not predictions:
            return jsonify({
                'success': False,
                'message': 'Không thể nhận diện loài chim. Vui lòng thử ảnh khác.'
            }), 200

        top1 = predictions[0]
        top1_conf = float(top1['confidence'])

        if top1_conf < 0.30:
            status = 'unrecognized'
            message = 'Không thể nhận diện được (độ tin cậy dưới 30%). Vui lòng thử ảnh khác hoặc chụp rõ hơn.'
        elif top1_conf < 0.50:
            status = 'low_confidence'
            message = 'Độ tin cậy dưới 50% — hiển thị 5 loài có khả năng cao nhất.'
        else:
            status = 'recognized'
            message = 'Nhận diện thành công'

        # Save recognition result (store bird_id only when confidence >= 50% and mapping exists)
        saved_bird_id = None
        if status == 'recognized' and top1.get('bird'):
            saved_bird_id = top1['bird'].get('id')

        result = RecognitionResult(
            user_id=user_id,
            image_path=image_path,
            bird_id=saved_bird_id,
            confidence=top1_conf,
            model_id=used_model_id,
        )
        db.session.add(result)
        db.session.commit()

        def _fmt_pred(p):
            return {
                'label': p['label'],
                'confidence': round(float(p['confidence']) * 100, 2),
                'bird': p['bird'],
            }

        return jsonify({
            'success': True,
            'status': status,
            'message': message,
            'result': {
                'result_id': result.id,
                'image_path': image_path,
                'model_id': used_model_id,
                'top1': _fmt_pred(top1),
                'top5': [_fmt_pred(p) for p in predictions[:5]],
            }
        }), 200

    except Exception as e:
        db.session.rollback()
        print(f"[ERROR] Recognition failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Nhận diện thất bại'}), 500


# ==========================================
# GET RECOGNITION HISTORY
# ==========================================
@recognition_service.route('/history', methods=['GET'])
def get_recognition_history():
    """Get recognition history for current user"""
    try:
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({'success': False, 'message': 'Vui lòng đăng nhập'}), 401

        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)

        pagination = RecognitionResult.query.filter_by(user_id=user_id)\
            .order_by(RecognitionResult.created_at.desc())\
            .paginate(page=page, per_page=per_page, error_out=False)

        results = pagination.items

        return jsonify({
            'success': True,
            'results': [result.to_dict() for result in results],
            'total': pagination.total,
            'page': page,
            'pages': pagination.pages
        }), 200

    except Exception as e:
        print(f"[ERROR] Get history failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Lấy lịch sử thất bại'}), 500


# ==========================================
# SAVE RECOGNITION RESULT
# ==========================================
@recognition_service.route('/save/<int:result_id>', methods=['POST'])
def save_result(result_id):
    """Save/bookmark a recognition result"""
    try:
        user_id = session.get('user_id')
        role = session.get('role')
        if not user_id or role != 'user':
            return jsonify({'success': False, 'message': 'Vui lòng đăng nhập tài khoản user để lưu kết quả'}), 401

        result = RecognitionResult.query.get(result_id)
        if not result:
            return jsonify({'success': False, 'message': 'Kết quả không tồn tại'}), 404

        if result.user_id != user_id:
            return jsonify({'success': False, 'message': 'Không có quyền truy cập'}), 403

        existing = RecognitionBookmark.query.filter_by(user_id=user_id, result_id=result_id).first()
        if existing:
            return jsonify({'success': True, 'message': 'Kết quả đã được lưu trước đó'}), 200

        bookmark = RecognitionBookmark(user_id=user_id, result_id=result_id)
        db.session.add(bookmark)
        db.session.commit()

        return jsonify({'success': True, 'message': 'Đã lưu kết quả vào tài khoản', 'bookmark': bookmark.to_dict()}), 200

    except Exception as e:
        print(f"[ERROR] Save result failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Lưu thất bại'}), 500


# ==========================================
# REPORT MISIDENTIFICATION
# ==========================================
@recognition_service.route('/report', methods=['POST'])
def report_misidentification():
    """
    Report incorrect bird identification
    Request body: {
        "result_id": 123,
        "report_content": "Mô tả lỗi nhận diện..."
    }
    """
    try:
        user_id = session.get('user_id')
        role = session.get('role')
        if not user_id or role != 'user':
            return jsonify({'success': False, 'message': 'Vui lòng đăng nhập tài khoản user để báo cáo sai'}), 401

        data = request.get_json()
        result_id = data.get('result_id')
        report_content = data.get('report_content', '').strip()

        if not result_id or not report_content:
            return jsonify({'success': False, 'message': 'Vui lòng nhập đầy đủ thông tin'}), 400

        # Check if result exists
        result = RecognitionResult.query.get(result_id)
        if not result:
            return jsonify({'success': False, 'message': 'Kết quả không tồn tại'}), 404

        if result.user_id != user_id:
            return jsonify({'success': False, 'message': 'Không có quyền báo cáo kết quả của người khác'}), 403

        # Create report
        report = MisidentificationReport(
            user_id=user_id,
            result_id=result_id,
            report_content=report_content,
            status='pending'
        )
        db.session.add(report)
        db.session.commit()

        return jsonify({
            'success': True,
            'message': 'Đã gửi báo cáo. Cảm ơn bạn đã đóng góp!',
            'report': report.to_dict()
        }), 201

    except Exception as e:
        db.session.rollback()
        print(f"[ERROR] Report failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Gửi báo cáo thất bại'}), 500


# ==========================================
# GET AVAILABLE MODELS
# ==========================================
@recognition_service.route('/models', methods=['GET'])
def get_available_models():
    """Get list of available AI models"""
    try:
        models = AIModel.query.filter_by(is_active=True).all()
        
        return jsonify({
            'success': True,
            'models': [model.to_dict() for model in models]
        }), 200

    except Exception as e:
        print(f"[ERROR] Get models failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Lấy danh sách mô hình thất bại'}), 500
