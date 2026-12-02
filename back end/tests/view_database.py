"""View all database content"""
import sys
from pathlib import Path
_BACKEND_DIR = str(Path(__file__).resolve().parents[2])
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)

from app import app, db
from models import User, Bird, News, Activity, AIModel, RecognitionResult, UserFeedback
from sqlalchemy import inspect

def print_table(title, data):
    print("\n" + "=" * 80)
    print(f"  {title}")
    print("=" * 80)
    if not data:
        print("  (Empty)")
    return data

with app.app_context():
    print("\n" + "🗄️  DATABASE CONTENTS" + "\n" + "=" * 80)
    
    # 1. USERS
    users = print_table("1. USERS", User.query.all())
    for user in users:
        print(f"\n  ID: {user.id}")
        print(f"  Username: {user.username}")
        print(f"  Email: {user.email}")
        print(f"  Role: {user.role}")
        print(f"  OAuth Provider: {user.oauth_provider or 'Email/Password'}")
        print(f"  Verified: {user.is_verified}")
        print(f"  Created: {user.created_at}")
    
    # 2. BIRDS
    birds = print_table("2. BIRDS (Các loài chim)", Bird.query.all())
    for bird in birds:
        print(f"\n  ID: {bird.id}")
        print(f"  Tên Việt: {bird.name_vi}")
        print(f"  Tên Anh: {bird.name_en}")
        print(f"  Tên khoa học: {bird.name_sci}")
        print(f"  Vùng: {bird.region}")
        print(f"  Mùa: {bird.season}")
        print(f"  Độ hiếm: {bird.rarity_level}")
        print(f"  Bảo tồn: {bird.conservation_status}")
        print(f"  Đặc điểm: {bird.characteristics[:100]}...")
    
    # 3. NEWS
    news = print_table("3. NEWS (Tin tức)", News.query.all())
    for n in news:
        print(f"\n  ID: {n.id}")
        print(f"  Tiêu đề: {n.title}")
        print(f"  Nội dung: {n.content[:150]}...")
        print(f"  Image: {n.image}")
        print(f"  Author ID: {n.author_id}")
        print(f"  Created: {n.created_at}")
    
    # 4. ACTIVITIES
    activities = print_table("4. ACTIVITIES (Hoạt động)", Activity.query.all())
    for act in activities:
        print(f"\n  ID: {act.id}")
        print(f"  Tên: {act.name}")
        print(f"  Mô tả: {act.description[:100] if act.description else 'N/A'}...")
        print(f"  Thời gian: {act.event_time}")
        print(f"  Image: {act.image}")
    
    # 5. AI MODELS
    models = print_table("5. AI MODELS", AIModel.query.all())
    for model in models:
        print(f"\n  ID: {model.id}")
        print(f"  Name: {model.name}")
        print(f"  Version: {model.version}")
        print(f"  File path: {model.file_path}")
        print(f"  Accuracy: {model.accuracy}%")
        print(f"  Active: {model.is_active}")
        print(f"  Description: {model.description[:100] if model.description else 'N/A'}...")
    
    # 6. RECOGNITION RESULTS
    results = print_table("6. RECOGNITION RESULTS (Kết quả nhận diện)", RecognitionResult.query.all())
    for result in results:
        bird = Bird.query.get(result.bird_id) if result.bird_id else None
        user = User.query.get(result.user_id) if result.user_id else None
        print(f"\n  ID: {result.id}")
        print(f"  User: {user.email if user else 'Anonymous'}")
        print(f"  Predicted Bird: {bird.name_vi if bird else 'Unknown'} ({bird.name_sci if bird else 'N/A'})")
        print(f"  Confidence: {result.confidence * 100 if result.confidence else 0}%")
        print(f"  Image: {result.image_path}")
        print(f"  Model ID: {result.model_id}")
        print(f"  Created: {result.created_at}")
    
    # 7. FEEDBACK
    feedback = print_table("7. USER FEEDBACK (Phản hồi)", UserFeedback.query.all())
    for fb in feedback:
        print(f"\n  ID: {fb.id}")
        print(f"  Name: {fb.name}")
        print(f"  Email: {fb.email}")
        print(f"  Message: {fb.message[:100]}...")
        print(f"  Status: {fb.status}")
        print(f"  Created: {fb.created_at}")
    
    # SUMMARY
    print("\n" + "=" * 80)
    print("📊 DATABASE SUMMARY")
    print("=" * 80)
    print(f"  👥 Users: {User.query.count()}")
    print(f"  🐦 Birds: {Bird.query.count()}")
    print(f"  📰 News: {News.query.count()}")
    print(f"  🎯 Activities: {Activity.query.count()}")
    print(f"  🤖 AI Models: {AIModel.query.count()}")
    print(f"  📸 Recognition Results: {RecognitionResult.query.count()}")
    print(f"  💬 Feedback: {UserFeedback.query.count()}")
    print("=" * 80)
    
    # DATABASE FILE INFO
    import os
    db_path = os.path.join(_BACKEND_DIR, 'instance', 'database.db')
    if os.path.exists(db_path):
        size = os.path.getsize(db_path)
        print(f"\n  📁 Database file: {db_path}")
        print(f"  📦 Size: {size:,} bytes ({size/1024:.2f} KB)")
    
    print("\n✅ Database view completed!\n")
