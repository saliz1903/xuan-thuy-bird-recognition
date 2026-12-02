"""
Script to seed sample AI models for demonstration
"""
import sys
from pathlib import Path
_BACKEND_DIR = str(Path(__file__).resolve().parents[2])
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)

from app import app
from models import db, AIModel
from datetime import datetime, timedelta

def seed_models():
    """Seed sample AI models"""
    with app.app_context():
        # Check if models already exist
        existing_count = AIModel.query.count()
        if existing_count > 0:
            print(f"[INFO] Found {existing_count} existing models. Deleting them first...")
            AIModel.query.delete()
            db.session.commit()
            print(f"[INFO] Deleted all existing models.")
        
        # Sample models data
        models_data = [
            {
                'name': 'Bird Recognition Model v1.0',
                'version': 'v1.0',
                'accuracy': 0.60,
                'description': 'Mô hình ban đầu với kiến trúc MobileNetV2, huấn luyện trên 50 loài chim. Độ chính xác khá tốt nhưng còn hạn chế về số lượng loài.',
                'file_path': 'models/bird_recognition_v1.0.pth',
                'is_active': False,
                'created_at': datetime.utcnow() - timedelta(days=180)
            },
            {
                'name': 'Bird Recognition Model v1.1',
                'version': 'v1.1',
                'accuracy': 0.64,
                'description': 'Cải tiến từ v1.0, tăng số lượng ảnh huấn luyện và thêm data augmentation. Độ chính xác được cải thiện đáng kể.',
                'file_path': 'models/bird_recognition_v1.1.pth',
                'is_active': False,
                'created_at': datetime.utcnow() - timedelta(days=150)
            },
            {
                'name': 'Bird Recognition Model v2.0',
                'version': 'v2.0',
                'accuracy': 0.68,
                'description': 'Phiên bản nâng cấp lớn với kiến trúc EfficientNet-B3, mở rộng lên 75 loài chim. Tối ưu hóa inference speed.',
                'file_path': 'models/bird_recognition_v2.0.pth',
                'is_active': False,
                'created_at': datetime.utcnow() - timedelta(days=120)
            },
            {
                'name': 'Bird Recognition Model v2.1',
                'version': 'v2.1',
                'accuracy': 0.71,
                'description': 'Fine-tuning v2.0 với thêm 10,000 ảnh chất lượng cao. Cải thiện khả năng nhận diện trong điều kiện ánh sáng kém.',
                'file_path': 'models/bird_recognition_v2.1.pth',
                'is_active': False,
                'created_at': datetime.utcnow() - timedelta(days=90)
            },
            {
                'name': 'Bird Recognition Model v3.0-beta',
                'version': 'v3.0-beta',
                'accuracy': 0.74,
                'description': 'Phiên bản beta với kiến trúc Vision Transformer (ViT). Độ chính xác cao nhất hiện tại nhưng vẫn đang trong giai đoạn testing.',
                'file_path': 'models/bird_recognition_v3.0_beta.pth',
                'is_active': False,
                'created_at': datetime.utcnow() - timedelta(days=60)
            },
            {
                'name': 'Bird Recognition Model v3.1-rc',
                'version': 'v3.1-rc',
                'accuracy': 0.75,
                'description': 'Release Candidate cho v3.1. Tích hợp attention mechanism và multi-scale features. Hỗ trợ 100+ loài chim.',
                'file_path': 'models/bird_recognition_v3.1_rc.pth',
                'is_active': False,
                'created_at': datetime.utcnow() - timedelta(days=30)
            },
            {
                'name': 'Bird Recognition Model v3.1-stable',
                'version': 'v3.1',
                'accuracy': 0.76,
                'description': 'Phiên bản stable hiện tại đang được sử dụng. Kiến trúc EfficientNetV2 với custom head. Hỗ trợ 110 loài chim với độ chính xác cao.',
                'file_path': 'models/bird_recognition_v3.1_stable.pth',
                'is_active': True,
                'created_at': datetime.utcnow() - timedelta(days=15)
            },
            {
                'name': 'Bird Recognition Model v3.2-dev',
                'version': 'v3.2-dev',
                'accuracy': 0.72,
                'description': 'Phiên bản đang phát triển với focal loss và weighted sampling. Chưa hoàn thiện, không khuyến nghị sử dụng trong production.',
                'file_path': 'models/bird_recognition_v3.2_dev.pth',
                'is_active': False,
                'created_at': datetime.utcnow() - timedelta(days=5)
            },
            {
                'name': 'Bird Recognition Model v4.0-experimental',
                'version': 'v4.0-exp',
                'accuracy': 0.69,
                'description': 'Mô hình thử nghiệm với ensemble learning (kết hợp 3 models). Tốc độ chậm hơn nhưng có khả năng cải thiện độ chính xác trong tương lai.',
                'file_path': 'models/bird_recognition_v4.0_exp.pth',
                'is_active': False,
                'created_at': datetime.utcnow() - timedelta(days=2)
            },
            {
                'name': 'Bird Recognition Lite v1.0',
                'version': 'v1.0-lite',
                'accuracy': 0.63,
                'description': 'Phiên bản tối ưu cho mobile và edge devices. Model size nhỏ (< 10MB), tốc độ inference nhanh nhưng độ chính xác thấp hơn.',
                'file_path': 'models/bird_recognition_lite_v1.0.pth',
                'is_active': False,
                'created_at': datetime.utcnow() - timedelta(days=45)
            }
        ]
        
        # Insert models
        for model_data in models_data:
            model = AIModel(**model_data)
            db.session.add(model)
        
        db.session.commit()
        print(f"[SUCCESS] Seeded {len(models_data)} AI models successfully!")
        
        # Print summary
        print("\n=== Models Summary ===")
        all_models = AIModel.query.order_by(AIModel.created_at.desc()).all()
        for m in all_models:
            status = "🟢 ACTIVE" if m.is_active else "⚫ INACTIVE"
            print(f"{status} | {m.name} | Accuracy: {m.accuracy*100:.1f}% | Created: {m.created_at.strftime('%Y-%m-%d')}")

if __name__ == '__main__':
    seed_models()
