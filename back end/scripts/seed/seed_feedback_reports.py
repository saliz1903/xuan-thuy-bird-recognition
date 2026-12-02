"""
Script to seed sample feedback and misidentification reports
"""
import sys
from pathlib import Path
_BACKEND_DIR = str(Path(__file__).resolve().parents[2])
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)

from app import app
from models import db, UserFeedback, MisidentificationReport, User, RecognitionResult, Bird
from datetime import datetime, timedelta
import random

def seed_feedback_and_reports():
    """Seed sample feedback and reports"""
    with app.app_context():
        # Get existing users and results
        users = User.query.filter(User.role == 'user').all()
        results = RecognitionResult.query.all()
        birds = Bird.query.all()
        
        if not users:
            print("[WARN] No users found. Please create some users first.")
            return
        
        # Clear existing feedback and reports
        existing_feedback = UserFeedback.query.count()
        existing_reports = MisidentificationReport.query.count()
        
        if existing_feedback > 0 or existing_reports > 0:
            print(f"[INFO] Found {existing_feedback} feedback and {existing_reports} reports. Deleting them...")
            UserFeedback.query.delete()
            MisidentificationReport.query.delete()
            db.session.commit()
            print("[INFO] Deleted existing data.")
        
        # ==========================================
        # CREATE SAMPLE FEEDBACK (Phản hồi liên hệ)
        # ==========================================
        feedback_data = [
            {
                'name': 'Nguyễn Văn An',
                'email': 'nguyenvanan@gmail.com',
                'message': 'Tôi rất thích trang web này! Giao diện đẹp và dễ sử dụng. Tuy nhiên, tôi nghĩ nên thêm chức năng tìm kiếm theo khu vực địa lý để dễ dàng tìm các loài chim ở vùng mình.',
                'status': 'pending',
                'admin_note': None,
                'created_at': datetime.utcnow() - timedelta(days=5)
            },
            {
                'name': 'Trần Thị Bình',
                'email': 'tranthibinh@yahoo.com',
                'message': 'Cho tôi hỏi làm sao để có thể đóng góp thêm ảnh chim cho hệ thống? Tôi có rất nhiều ảnh chim quý hiếm chụp tại khu bảo tồn.',
                'status': 'resolved',
                'admin_note': 'Đã liên hệ và hướng dẫn cách đóng góp ảnh qua email.',
                'created_at': datetime.utcnow() - timedelta(days=10)
            },
            {
                'name': 'Lê Minh Châu',
                'email': 'leminhchau123@gmail.com',
                'message': 'Website load hơi chậm khi upload ảnh. Mong admin kiểm tra và tối ưu hóa.',
                'status': 'resolved',
                'admin_note': 'Đã tối ưu hóa compression và caching. Cảm ơn góp ý!',
                'created_at': datetime.utcnow() - timedelta(days=15)
            },
            {
                'name': 'Phạm Văn Dũng',
                'email': 'phamvandung@outlook.com',
                'message': 'Tôi muốn biết thêm thông tin về các tour quan sát chim tại Vườn quốc gia Xuân Thủy. Có thông tin liên hệ không?',
                'status': 'pending',
                'admin_note': None,
                'created_at': datetime.utcnow() - timedelta(days=3)
            },
            {
                'name': 'Hoàng Thị Em',
                'email': 'hoangtiem@gmail.com',
                'message': 'Xin chào, tôi là sinh viên khoa Sinh học. Tôi muốn làm đồ án về đa dạng sinh học chim tại Xuân Thủy. Có thể cung cấp dữ liệu không ạ?',
                'status': 'pending',
                'admin_note': None,
                'created_at': datetime.utcnow() - timedelta(days=1)
            },
            {
                'name': 'Đỗ Văn Phúc',
                'email': 'dovanphuc@gmail.com',
                'message': 'Hệ thống nhận diện rất tuyệt vời! Tuy nhiên đôi khi bị nhầm lẫn giữa các loài có màu sắc tương tự. Hy vọng sẽ được cải thiện.',
                'status': 'resolved',
                'admin_note': 'Cảm ơn góp ý. Chúng tôi đang train model mới với độ chính xác cao hơn.',
                'created_at': datetime.utcnow() - timedelta(days=20)
            },
            {
                'name': 'Vũ Thị Giang',
                'email': 'vuthigiang@gmail.com',
                'message': 'Tôi thấy một số ảnh chim trong database không rõ nét. Có thể cập nhật ảnh chất lượng cao hơn không?',
                'status': 'pending',
                'admin_note': None,
                'created_at': datetime.utcnow() - timedelta(days=2)
            },
            {
                'name': 'Ngô Văn Hải',
                'email': 'ngovanhai@yahoo.com',
                'message': 'Rất cảm ơn team đã xây dựng hệ thống này. Nó giúp tôi rất nhiều trong công việc quan sát chim.',
                'status': 'resolved',
                'admin_note': 'Cảm ơn bạn đã sử dụng và ủng hộ!',
                'created_at': datetime.utcnow() - timedelta(days=30)
            }
        ]
        
        print("\n[INFO] Creating sample feedback...")
        for fb_data in feedback_data:
            feedback = UserFeedback(**fb_data)
            db.session.add(feedback)
        
        db.session.commit()
        print(f"[SUCCESS] Created {len(feedback_data)} feedback entries!")
        
        # ==========================================
        # CREATE SAMPLE REPORTS (Báo cáo kết quả sai)
        # ==========================================
        if not results or len(results) < 5:
            print("\n[INFO] Not enough recognition results to create reports.")
            print("[INFO] Creating some sample recognition results first...")
            
            # Create some sample recognition results
            sample_results = []
            for i in range(10):
                if not users or not birds:
                    break
                    
                user = random.choice(users)
                bird = random.choice(birds)
                
                result = RecognitionResult(
                    user_id=user.id,
                    bird_id=bird.id,
                    confidence=random.uniform(0.5, 0.95),
                    image_path=f'uploads/sample_bird_{i}.jpg',
                    created_at=datetime.utcnow() - timedelta(days=random.randint(1, 30))
                )
                db.session.add(result)
                sample_results.append(result)
            
            db.session.commit()
            results = sample_results
            print(f"[INFO] Created {len(sample_results)} sample recognition results.")
        
        # Now create reports
        report_contents = [
            "Hệ thống nhận diện sai loài này. Đây là chim Cò Trắng chứ không phải Cò Ngà như hệ thống đã nhận diện. Tôi chắc chắn vì tôi đã quan sát loài này nhiều lần.",
            "Kết quả nhận diện không chính xác. Trong ảnh là chim Vịt Cỏ nhưng hệ thống lại cho kết quả là Vịt Trời. Có thể do góc chụp hoặc ánh sáng.",
            "Tôi nghĩ hệ thống đã nhầm lẫn. Đây rõ ràng là Diệc Cổ Hung non chứ không phải Diệc Lưng Đen. Màu sắc lông và kích thước khác nhau.",
            "Nhận diện sai hoàn toàn! Ảnh của tôi là Chim Sẻ Đồng nhưng hệ thống lại báo là Chim Cành Cạnh. Rất khác biệt về hình dáng.",
            "Kết quả không đúng. Tôi chụp được Chim Chào Mào nhưng AI nhận diện là Họa Mi. Cần cải thiện model nhận diện.",
            "Báo cáo kết quả sai: Đây là Cắt Nước không phải Nhạn Biển như hệ thống đã nhận. Mỏ và kích thước khác hẳn.",
            "Hệ thống nhầm lẫn giữa các loài họ nhà Nhạn. Ảnh của tôi là Nhạn Bụng Trắng nhưng lại được nhận là Nhạn Bụng Hung.",
            "Độ tin cậy cao nhưng kết quả sai. Đây là Chim Chích Choè chứ không phải Chích Bông. Màu lông khác biệt rõ ràng.",
            "Tôi đã so sánh với sách hướng dẫn, đây chắc chắn là Diều Hâu chứ không phải Cắt Lửa như AI nhận diện.",
            "Nhận diện sai do góc chụp: Đây là Sếu Đầu Đỏ non, không phải Sếu Trắng. Tuy nhiên tôi hiểu là model có thể bị nhầm do chim còn non."
        ]
        
        print("\n[INFO] Creating sample misidentification reports...")
        
        # Select random results to create reports for
        selected_results = random.sample(results, min(10, len(results)))
        
        for i, result in enumerate(selected_results):
            if not result.user_id:
                continue
                
            statuses = ['pending', 'resolved', 'rejected']
            status = random.choice(statuses)
            
            admin_notes = {
                'resolved': [
                    'Đã xác nhận và cập nhật model. Cảm ơn báo cáo!',
                    'Đã kiểm tra lại, báo cáo chính xác. Sẽ retrain model với case này.',
                    'Cảm ơn góp ý. Đã thêm ảnh này vào dataset để cải thiện độ chính xác.',
                ],
                'rejected': [
                    'Sau khi kiểm tra kỹ, kết quả AI là chính xác. Có thể bạn nhầm lẫn.',
                    'Đây là trường hợp đặc biệt của loài, AI đã nhận đúng.',
                ]
            }
            
            admin_note = None
            if status in admin_notes:
                admin_note = random.choice(admin_notes[status])
            
            report = MisidentificationReport(
                user_id=result.user_id,
                result_id=result.id,
                report_content=report_contents[i],
                status=status,
                admin_note=admin_note,
                created_at=result.created_at + timedelta(hours=random.randint(1, 48))
            )
            db.session.add(report)
        
        db.session.commit()
        print(f"[SUCCESS] Created {len(selected_results)} misidentification reports!")
        
        # Print summary
        print("\n=== Summary ===")
        total_feedback = UserFeedback.query.count()
        pending_feedback = UserFeedback.query.filter_by(status='pending').count()
        resolved_feedback = UserFeedback.query.filter_by(status='resolved').count()
        
        total_reports = MisidentificationReport.query.count()
        pending_reports = MisidentificationReport.query.filter_by(status='pending').count()
        resolved_reports = MisidentificationReport.query.filter_by(status='resolved').count()
        rejected_reports = MisidentificationReport.query.filter_by(status='rejected').count()
        
        print(f"\n📧 Feedback (Phản hồi liên hệ): {total_feedback}")
        print(f"  - Chờ xử lý: {pending_feedback}")
        print(f"  - Đã xử lý: {resolved_feedback}")
        
        print(f"\n⚠️ Reports (Báo cáo kết quả sai): {total_reports}")
        print(f"  - Chờ xử lý: {pending_reports}")
        print(f"  - Đã xử lý: {resolved_reports}")
        print(f"  - Từ chối: {rejected_reports}")

if __name__ == '__main__':
    seed_feedback_and_reports()
