"""
Script to create and populate activities for Xuan Thuy National Park
"""
import os
import sys
from pathlib import Path
_BACKEND_DIR = str(Path(__file__).resolve().parents[2])
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)

from models import db, Activity
from app import app

def create_activities():
    """Create realistic activities for Xuan Thuy National Park"""
    
    activities_data = [
        {
            'title': 'Nghiên cứu đa dạng sinh học chim',
            'category': 'research',
            'description': 'Tiến hành các hoạt động khảo sát, nghiên cứu về đa dạng sinh học chim tại Vườn Quốc gia Xuân Thủy. Ghi nhận các loài chim di cư, chim lưu trú và đánh giá tình trạng quần thể. Công tác này giúp cung cấp dữ liệu khoa học quan trọng cho việc bảo tồn các loài chim và môi trường sống của chúng.',
            'icon': '🔬',
            'image': None
        },
        {
            'title': 'Quan trắc môi trường và sinh thái đất ngập nước',
            'category': 'research',
            'description': 'Thực hiện giám sát chất lượng nước, đất và không khí tại các khu vực đất ngập nước. Thu thập và phân tích mẫu để đánh giá tình trạng sức khỏe của hệ sinh thái. Nghiên cứu tác động của biến đổi khí hậu và các hoạt động nhân văn đến môi trường tự nhiên.',
            'icon': '🔍',
            'image': None
        },
        {
            'title': 'Bảo tồn loài chim quý hiếm',
            'category': 'conservation',
            'description': 'Thực hiện các biện pháp bảo vệ và bảo tồn các loài chim quý hiếm, đặc biệt là các loài có nguy cơ tuyệt chủng. Thiết lập các khu vực bảo vệ nghiêm ngặt, theo dõi quần thể và hỗ trợ sinh sản tự nhiên. Phối hợp với các tổ chức quốc tế trong các chương trình bảo tồn loài.',
            'icon': '🦅',
            'image': None
        },
        {
            'title': 'Phục hồi và tái tạo môi trường sống',
            'category': 'conservation',
            'description': 'Triển khai các dự án phục hồi rừng ngập mặn, tái tạo các bãi bồi và khu vực đất ngập nước. Trồng cây bản địa, cải thiện chất lượng nước và tạo môi trường thuận lợi cho các loài chim sinh sống. Đây là hoạt động quan trọng để duy trì đa dạng sinh học của khu vực.',
            'icon': '🌱',
            'image': None
        },
        {
            'title': 'Tuần tra kiểm soát bảo vệ rừng',
            'category': 'environment',
            'description': 'Tổ chức các đội tuần tra thường xuyên để ngăn chặn hoạt động săn bắt trái phép, phá rừng và ô nhiễm môi trường. Giám sát và xử lý các vi phạm về bảo vệ động vật hoang dã. Phối hợp với chính quyền địa phương và lực lượng chức năng để đảm bảo an ninh cho khu bảo tồn.',
            'icon': '🛡️',
            'image': None
        },
        {
            'title': 'Giáo dục môi trường và nâng cao nhận thức',
            'category': 'environment',
            'description': 'Tổ chức các chương trình giáo dục môi trường cho học sinh, sinh viên và cộng đồng địa phương. Tuyên truyền về tầm quan trọng của bảo vệ môi trường và đa dạng sinh học. Xây dựng các tài liệu, triển lãm và hoạt động trải nghiệm để nâng cao nhận thức về bảo tồn thiên nhiên.',
            'icon': '📚',
            'image': None
        },
        {
            'title': 'Du lịch sinh thái quan sát chim',
            'category': 'tourism',
            'description': 'Phát triển các tour du lịch sinh thái chuyên về quan sát chim với sự hướng dẫn của các chuyên gia. Du khách được trang bị kiến thức về các loài chim, môi trường sống và kỹ thuật quan sát. Đây là hoạt động kết hợp giữa giáo dục môi trường và phát triển kinh tế bền vững.',
            'icon': '🦜',
            'image': None
        },
        {
            'title': 'Trải nghiệm hệ sinh thái đất ngập nước',
            'category': 'tourism',
            'description': 'Tổ chức các hoạt động trải nghiệm tại các khu vực đất ngập nước như đi thuyền khám phá, tham quan rừng ngập mặn và tìm hiểu về hệ sinh thái ven biển. Du khách được tìm hiểu về vai trò quan trọng của đất ngập nước trong việc bảo vệ môi trường và chống biến đổi khí hậu.',
            'icon': '🚣',
            'image': None
        },
        {
            'title': 'Chương trình tình nguyện bảo vệ môi trường',
            'category': 'environment',
            'description': 'Tổ chức các hoạt động tình nguyện cho sinh viên và những người yêu thiên nhiên tham gia vào công tác bảo vệ môi trường. Các hoạt động bao gồm làm sạch bãi biển, trồng cây, giám sát chim và hỗ trợ công tác nghiên cứu. Đây là cơ hội tuyệt vời để cộng đồng tham gia trực tiếp vào việc bảo vệ thiên nhiên.',
            'icon': '🤝',
            'image': None
        },
        {
            'title': 'Hợp tác quốc tế về bảo tồn chim di cư',
            'category': 'research',
            'description': 'Tham gia các chương trình hợp tác quốc tế về bảo vệ chim di cư theo tuyến bay Đông Á - Úc. Trao đổi kinh nghiệm, chia sẻ dữ liệu nghiên cứu và phối hợp các hoạt động bảo tồn với các quốc gia trong khu vực. Xuân Thủy là điểm dừng chân quan trọng trên tuyến di cư của nhiều loài chim nước.',
            'icon': '🌍',
            'image': None
        }
    ]
    
    import sqlite3
    
    conn = sqlite3.connect(os.path.join(_BACKEND_DIR, 'instance', 'database.db'))
    cursor = conn.cursor()
    
    # Check existing
    cursor.execute('SELECT COUNT(*) FROM activities')
    existing_count = cursor.fetchone()[0]
    
    if existing_count > 0:
        print(f"[INFO] {existing_count} activities already exist")
        cursor.execute('DELETE FROM activities')
        conn.commit()
        print("[INFO] Deleted all existing activities")
    
    # Insert new activities
    added_count = 0
    for data in activities_data:
        cursor.execute('''
            INSERT INTO activities (title, category, description, icon, image, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, datetime('now'), datetime('now'))
        ''', (data['title'], data['category'], data['description'], data['icon'], data['image']))
        added_count += 1
        print(f"[+] Added: {data['title']}")
    
    conn.commit()
    conn.close()
    print(f"\n[SUCCESS] Added {added_count} activities to database")
    
    # Show summary by category
    print("\n[INFO] Activities by category:")
    categories = {
        'research': 'Nghiên cứu khoa học',
        'conservation': 'Bảo tồn',
        'environment': 'Bảo vệ môi trường',
        'tourism': 'Tham quan trải nghiệm'
    }
    
    conn = sqlite3.connect(os.path.join(_BACKEND_DIR, 'instance', 'database.db'))
    cursor = conn.cursor()
    for cat_key, cat_name in categories.items():
        cursor.execute('SELECT COUNT(*) FROM activities WHERE category = ?', (cat_key,))
        count = cursor.fetchone()[0]
        print(f"  - {cat_name}: {count} hoạt động")
    conn.close()

if __name__ == '__main__':
    create_activities()
