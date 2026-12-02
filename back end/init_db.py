"""
Initialize Database with Sample Data
Run this script to create tables and populate with initial data
"""
from app import app, db
from models import User, Bird, News, Activity, AIModel
from werkzeug.security import generate_password_hash
from datetime import datetime

def init_database():
    """Initialize database with tables and sample data"""
    with app.app_context():
        print("Creating database tables...")
        db.create_all()
        
        print("Adding sample data...")
        
        # Create admin user
        admin = User.query.filter_by(email='admin@gmail.com').first()
        if not admin:
            admin = User(
                username='admin',
                email='admin@gmail.com',
                password=generate_password_hash('123456'),
                role='admin',
                is_verified=True
            )
            db.session.add(admin)
            print("✓ Admin user created (admin@gmail.com / 123456)")
        
        # Create sample regular user
        user1 = User.query.filter_by(email='user@example.com').first()
        if not user1:
            user1 = User(
                username='testuser',
                email='user@example.com',
                password=generate_password_hash('password123'),
                role='user',
                is_verified=True
            )
            db.session.add(user1)
            print("✓ Sample user created (user@example.com / password123)")
        
        # Create sample birds
        sample_birds = [
            {
                'name_vi': 'Cò lửa',
                'name_en': 'Black-faced Spoonbill',
                'name_sci': 'Platalea minor',
                'description': 'Loài chim thuộc họ Threskiornithidae, có màu trắng với mỏ hình thìa đặc trưng.',
                'characteristics': 'Mỏ dài hình thìa màu đen, chân đen, mặt đen, lông trắng.',
                'region': 'Xuân Thủy, miền Bắc Việt Nam',
                'season': 'Mùa đông (tháng 11 - tháng 3)',
                'rarity_level': 'endangered',
                'conservation_status': 'EN',
                'image': '/static/images/birds/platalea_minor.jpg'
            },
            {
                'name_vi': 'Rẽ mỏ cong',
                'name_en': 'Far Eastern Curlew',
                'name_sci': 'Numenius madagascariensis',
                'description': 'Loài chim lội nước lớn nhất, có mỏ cong dài đặc trưng.',
                'characteristics': 'Mỏ cong dài, lông màu nâu xám, chân dài.',
                'region': 'Xuân Thủy, các vùng ven biển',
                'season': 'Mùa di cư (tháng 9 - tháng 4)',
                'rarity_level': 'endangered',
                'conservation_status': 'EN',
                'image': '/static/images/birds/numenius_madagascariensis.jpg'
            },
            {
                'name_vi': 'Choắt chân đen',
                'name_en': 'Black-tailed Godwit',
                'name_sci': 'Limosa limosa',
                'description': 'Chim lội nước có chân dài, mỏ thẳng dài.',
                'characteristics': 'Mỏ thẳng dài màu hồng đầu đen, chân đen dài, đuôi đen.',
                'region': 'Xuân Thủy, các đầm lầy ven biển',
                'season': 'Mùa đông (tháng 10 - tháng 3)',
                'rarity_level': 'near_threatened',
                'conservation_status': 'NT',
                'image': '/static/images/birds/limosa_limosa.jpg'
            },
            {
                'name_vi': 'Chim bói cá',
                'name_en': 'Common Kingfisher',
                'name_sci': 'Alcedo atthis',
                'description': 'Chim nhỏ, màu sắc rực rỡ, thường bắt cá.',
                'characteristics': 'Lưng xanh kim loại, bụng cam đỏ, mỏ dài đen.',
                'region': 'Xuân Thủy, các vùng nước ngọt',
                'season': 'Quanh năm',
                'rarity_level': 'common',
                'conservation_status': 'LC',
                'image': '/static/images/birds/alcedo_atthis.jpg'
            },
            {
                'name_vi': 'Cò trắng lớn',
                'name_en': 'Great Egret',
                'name_sci': 'Ardea alba',
                'description': 'Cò lớn, lông trắng toàn thân.',
                'characteristics': 'Lông trắng, mỏ vàng, chân đen dài.',
                'region': 'Xuân Thủy, các vùng đầm lầy',
                'season': 'Quanh năm',
                'rarity_level': 'common',
                'conservation_status': 'LC',
                'image': '/static/images/birds/ardea_alba.jpg'
            }
        ]
        
        for bird_data in sample_birds:
            bird = Bird.query.filter_by(name_sci=bird_data['name_sci']).first()
            if not bird:
                bird = Bird(**bird_data)
                db.session.add(bird)
                print(f"✓ Bird added: {bird_data['name_vi']}")
        
        # Create sample news
        sample_news = [
            {
                'title': 'Phát hiện đàn Cò lửa quý hiếm tại Xuân Thủy',
                'content': 'Vườn quốc gia Xuân Thủy ghi nhận sự xuất hiện của hơn 50 cá thể Cò lửa (Platalea minor) - loài chim thuộc danh sách đỏ IUCN. Đây là tín hiệu tích cực cho công tác bảo tồn đa dạng sinh học tại khu vực.',
                'image': '/static/images/news/news1.jpg',
                'author_id': admin.id if admin else None
            },
            {
                'title': 'Ứng dụng AI nhận diện chim tại Xuân Thủy',
                'content': 'Hệ thống AI mới được triển khai tại Vườn quốc gia Xuân Thủy giúp nhận diện tự động các loài chim với độ chính xác lên đến 95%. Công nghệ này sẽ hỗ trợ đắc lực cho công tác nghiên cứu và bảo tồn.',
                'image': '/static/images/news/news2.jpg',
                'author_id': admin.id if admin else None
            }
        ]
        
        for news_data in sample_news:
            news = News(**news_data)
            db.session.add(news)
            print(f"✓ News added: {news_data['title']}")
        
        # Create sample activities
        sample_activities = [
            {
                'name': 'Giám sát chim di cư mùa đông 2024-2025',
                'description': 'Chương trình giám sát và thống kê các loài chim di cư tại Xuân Thủy trong mùa đông.',
                'event_time': datetime(2024, 12, 1, 8, 0),
                'image': '/static/images/activities/activity1.jpg'
            },
            {
                'name': 'Workshop bảo tồn đa dạng sinh học',
                'description': 'Hội thảo về các biện pháp bảo tồn và nâng cao nhận thức cộng đồng về đa dạng sinh học.',
                'event_time': datetime(2025, 1, 15, 9, 0),
                'image': '/static/images/activities/activity2.jpg'
            }
        ]
        
        for activity_data in sample_activities:
            activity = Activity(**activity_data)
            db.session.add(activity)
            print(f"✓ Activity added: {activity_data['name']}")
        
        # Create sample AI model
        ai_model = AIModel.query.first()
        if not ai_model:
            ai_model = AIModel(
                name='ResNet50 - CUB200 Dataset',
                version='1.0',
                accuracy=0.92,
                description='Mô hình ResNet50 được huấn luyện trên tập dữ liệu CUB-200-2011 với 200 loài chim.',
                file_path='/models/resnet50_cub200.pth',
                is_active=True
            )
            db.session.add(ai_model)
            print("✓ AI Model added: ResNet50 v1.0")
        
        # Commit all changes
        db.session.commit()
        print("\n✅ Database initialization completed successfully!")
        print("\nYou can now login with:")
        print("  Admin: admin@gmail.com / 123456")
        print("  User:  user@example.com / password123")


if __name__ == '__main__':
    init_database()
