"""
Admin CRUD API - Quản lý dữ liệu (Users, News, Activities, Birds, AI Models, Reports)
"""
from flask import Blueprint, jsonify, request, session
from models import db, User, News, Activity, Bird, AIModel, MisidentificationReport
from werkzeug.security import generate_password_hash
from datetime import datetime
from services.model_metadata import get_top50_dataset_info

crud_bp = Blueprint('crud_bp', __name__, url_prefix='/api/admin')

# ==========================================
# HELPER: Check Admin Permission
# ==========================================
def check_admin():
    """Check if current user is admin"""
    role = session.get('role')
    return role == 'admin'

# ==========================================
# USER MANAGEMENT
# ==========================================
@crud_bp.route('/users', methods=['GET'])
def get_users():
    """Get all users (Admin only)"""
    if not check_admin():
        return jsonify({'success': False, 'message': 'Không có quyền truy cập'}), 403
    
    try:
        users = User.query.all()
        return jsonify({
            'success': True,
            'users': [user.to_dict() for user in users]
        }), 200
    except Exception as e:
        print(f"[ERROR] Get users failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Lấy danh sách thất bại'}), 500


@crud_bp.route('/users', methods=['POST'])
def create_user():
    """Create new user (Admin only)"""
    if not check_admin():
        return jsonify({'success': False, 'message': 'Không có quyền truy cập'}), 403
    
    try:
        data = request.get_json()
        username = data.get('username', '').strip()
        email = data.get('email', '').strip()
        password = data.get('password', '')
        role = (data.get('role') or 'user').strip().lower()

        # Validation
        if role not in ['user', 'admin']:
            return jsonify({'success': False, 'message': 'Vai trò không hợp lệ'}), 400

        if not username or not email or not password:
            return jsonify({'success': False, 'message': 'Thiếu thông tin hợp lệ'}), 400

        # Check duplicates
        email = email.lower()
        if User.query.filter_by(email=email).first():
            return jsonify({'success': False, 'message': 'Email đã tồn tại'}), 400
        if User.query.filter_by(username=username).first():
            return jsonify({'success': False, 'message': 'Tên đăng nhập đã tồn tại'}), 400

        # Create user
        user = User(
            username=username,
            email=email,
            password=generate_password_hash(password),
            role=role,
            is_verified=True
        )
        db.session.add(user)
        db.session.commit()

        return jsonify({'success': True, 'message': 'Tạo người dùng thành công', 'user': user.to_dict()}), 201
    except Exception as e:
        db.session.rollback()
        print(f"[ERROR] Create user failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Tạo người dùng thất bại'}), 500


@crud_bp.route('/users/<int:user_id>', methods=['PUT'])
def update_user(user_id):
    """Update user (Admin only)"""
    if not check_admin():
        return jsonify({'success': False, 'message': 'Không có quyền truy cập'}), 403
    
    try:
        user = User.query.get(user_id)
        if not user:
            return jsonify({'success': False, 'message': 'Người dùng không tồn tại'}), 404

        data = request.get_json() or {}

        new_username = data.get('username', None)
        new_email = data.get('email', None)
        new_role = data.get('role', None)
        new_password = data.get('password', None)

        if new_username is not None:
            new_username = str(new_username).strip()
            if not new_username:
                return jsonify({'success': False, 'message': 'Tên đăng nhập không hợp lệ'}), 400
            existing = User.query.filter(User.username == new_username, User.id != user.id).first()
            if existing:
                return jsonify({'success': False, 'message': 'Tên đăng nhập đã tồn tại'}), 400
            user.username = new_username

        if new_email is not None:
            new_email = str(new_email).strip().lower()
            if not new_email:
                return jsonify({'success': False, 'message': 'Email không hợp lệ'}), 400
            existing = User.query.filter(User.email == new_email, User.id != user.id).first()
            if existing:
                return jsonify({'success': False, 'message': 'Email đã tồn tại'}), 400
            user.email = new_email

        if new_role is not None:
            new_role = str(new_role).strip().lower()
            if new_role not in ['user', 'admin']:
                return jsonify({'success': False, 'message': 'Vai trò không hợp lệ'}), 400
            # Prevent demoting the last admin
            if user.role == 'admin' and new_role != 'admin':
                admin_count = User.query.filter_by(role='admin').count()
                if admin_count <= 1:
                    return jsonify({'success': False, 'message': 'Không thể hạ quyền admin cuối cùng'}), 400
            user.role = new_role

        if new_password:
            user.password = generate_password_hash(str(new_password))

        db.session.commit()
        return jsonify({'success': True, 'message': 'Cập nhật thành công', 'user': user.to_dict()}), 200
    except Exception as e:
        db.session.rollback()
        print(f"[ERROR] Update user failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Cập nhật thất bại'}), 500


@crud_bp.route('/users/<int:user_id>', methods=['DELETE'])
def delete_user(user_id):
    """Delete user (Admin only)"""
    if not check_admin():
        return jsonify({'success': False, 'message': 'Không có quyền truy cập'}), 403
    
    try:
        current_user_id = session.get('user_id')
        if current_user_id and int(current_user_id) == int(user_id):
            return jsonify({'success': False, 'message': 'Không thể xóa tài khoản đang đăng nhập'}), 400

        user = User.query.get(user_id)
        if not user:
            return jsonify({'success': False, 'message': 'Người dùng không tồn tại'}), 404

        if user.role == 'admin':
            admin_count = User.query.filter_by(role='admin').count()
            if admin_count <= 1:
                return jsonify({'success': False, 'message': 'Không thể xóa admin cuối cùng'}), 400

        db.session.delete(user)
        db.session.commit()
        return jsonify({'success': True, 'message': 'Xóa người dùng thành công'}), 200
    except Exception as e:
        db.session.rollback()
        print(f"[ERROR] Delete user failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Không thể xóa người dùng'}), 500


# ==========================================
# NEWS MANAGEMENT
# ==========================================
@crud_bp.route('/news', methods=['GET'])
def get_news():
    """Get all news"""
    if not check_admin():
        return jsonify({'success': False, 'message': 'Không có quyền truy cập'}), 403

    try:
        news_list = News.query.order_by(News.created_at.desc()).all()
        return jsonify({'success': True, 'news': [news.to_dict() for news in news_list]}), 200
    except Exception as e:
        print(f"[ERROR] Get news failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Lấy tin tức thất bại'}), 500


@crud_bp.route('/news', methods=['POST'])
def create_news():
    """Create news (Admin only)"""
    if not check_admin():
        return jsonify({'success': False, 'message': 'Không có quyền truy cập'}), 403
    
    try:
        data = request.get_json()
        title = data.get('title', '').strip()
        content = data.get('content', '').strip()
        image = data.get('image', '').strip()

        if not title or not content:
            return jsonify({'success': False, 'message': 'Thiếu tiêu đề hoặc nội dung'}), 400

        news = News(
            title=title,
            content=content,
            image=image,
            author_id=session.get('user_id')
        )
        db.session.add(news)
        db.session.commit()

        return jsonify({'success': True, 'message': 'Tạo tin tức thành công', 'news': news.to_dict()}), 201
    except Exception as e:
        db.session.rollback()
        print(f"[ERROR] Create news failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Tạo tin tức thất bại'}), 500


@crud_bp.route('/news/<int:news_id>', methods=['PUT'])
def update_news(news_id):
    """Update news (Admin only)"""
    if not check_admin():
        return jsonify({'success': False, 'message': 'Không có quyền truy cập'}), 403
    
    try:
        news = News.query.get(news_id)
        if not news:
            return jsonify({'success': False, 'message': 'Tin tức không tồn tại'}), 404

        data = request.get_json()
        if 'title' in data:
            news.title = data['title'].strip()
        if 'content' in data:
            news.content = data['content'].strip()
        if 'image' in data:
            news.image = data['image'].strip()

        db.session.commit()
        return jsonify({'success': True, 'message': 'Cập nhật tin tức thành công', 'news': news.to_dict()}), 200
    except Exception as e:
        db.session.rollback()
        print(f"[ERROR] Update news failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Cập nhật thất bại'}), 500


@crud_bp.route('/news/<int:news_id>', methods=['DELETE'])
def delete_news(news_id):
    """Delete news (Admin only)"""
    if not check_admin():
        return jsonify({'success': False, 'message': 'Không có quyền truy cập'}), 403
    
    try:
        news = News.query.get(news_id)
        if not news:
            return jsonify({'success': False, 'message': 'Tin tức không tồn tại'}), 404

        db.session.delete(news)
        db.session.commit()
        return jsonify({'success': True, 'message': 'Xóa tin tức thành công'}), 200
    except Exception as e:
        db.session.rollback()
        print(f"[ERROR] Delete news failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Xóa thất bại'}), 500


# ==========================================
# ACTIVITY MANAGEMENT
# ==========================================
@crud_bp.route('/activities', methods=['GET'])
def get_activities():
    """Get all activities"""
    if not check_admin():
        return jsonify({'success': False, 'message': 'Không có quyền truy cập'}), 403

    try:
        activities = Activity.query.order_by(Activity.created_at.desc()).all()
        return jsonify({'success': True, 'activities': [act.to_dict() for act in activities]}), 200
    except Exception as e:
        print(f"[ERROR] Get activities failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Lấy hoạt động thất bại'}), 500


@crud_bp.route('/activities', methods=['POST'])
def create_activity():
    """Create activity (Admin only)"""
    if not check_admin():
        return jsonify({'success': False, 'message': 'Không có quyền truy cập'}), 403
    
    try:
        data = request.get_json()
        title = (data.get('title') or '').strip()
        category = (data.get('category') or '').strip()
        description = (data.get('description') or '').strip()
        image = (data.get('image') or '').strip()
        icon = (data.get('icon') or '').strip()

        if not title or not category or not description:
            return jsonify({'success': False, 'message': 'Thiếu tiêu đề / danh mục / mô tả'}), 400

        activity = Activity(
            title=title,
            category=category,
            description=description,
            image=image,
            icon=icon or None
        )
        db.session.add(activity)
        db.session.commit()

        return jsonify({'success': True, 'message': 'Tạo hoạt động thành công', 'activity': activity.to_dict()}), 201
    except Exception as e:
        db.session.rollback()
        print(f"[ERROR] Create activity failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Tạo hoạt động thất bại'}), 500


@crud_bp.route('/activities/<int:activity_id>', methods=['PUT'])
def update_activity(activity_id):
    """Update activity (Admin only)"""
    if not check_admin():
        return jsonify({'success': False, 'message': 'Không có quyền truy cập'}), 403
    
    try:
        activity = Activity.query.get(activity_id)
        if not activity:
            return jsonify({'success': False, 'message': 'Hoạt động không tồn tại'}), 404

        data = request.get_json() or {}
        if 'title' in data:
            activity.title = (data['title'] or '').strip()
        if 'category' in data:
            activity.category = (data['category'] or '').strip()
        if 'description' in data:
            activity.description = (data['description'] or '').strip()
        if 'image' in data:
            activity.image = (data['image'] or '').strip()
        if 'icon' in data:
            icon = (data['icon'] or '').strip()
            activity.icon = icon or None

        db.session.commit()
        return jsonify({'success': True, 'message': 'Cập nhật hoạt động thành công', 'activity': activity.to_dict()}), 200
    except Exception as e:
        db.session.rollback()
        print(f"[ERROR] Update activity failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Cập nhật thất bại'}), 500


@crud_bp.route('/activities/<int:activity_id>', methods=['DELETE'])
def delete_activity(activity_id):
    """Delete activity (Admin only)"""
    if not check_admin():
        return jsonify({'success': False, 'message': 'Không có quyền truy cập'}), 403
    
    try:
        activity = Activity.query.get(activity_id)
        if not activity:
            return jsonify({'success': False, 'message': 'Hoạt động không tồn tại'}), 404

        db.session.delete(activity)
        db.session.commit()
        return jsonify({'success': True, 'message': 'Xóa hoạt động thành công'}), 200
    except Exception as e:
        db.session.rollback()
        print(f"[ERROR] Delete activity failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Xóa thất bại'}), 500


# ==========================================
# BIRD MANAGEMENT
# ==========================================
@crud_bp.route('/birds', methods=['GET'])
def get_birds():
    """Get all birds"""
    if not check_admin():
        return jsonify({'success': False, 'message': 'Không có quyền truy cập'}), 403

    try:
        birds = Bird.query.all()
        return jsonify({'success': True, 'birds': [bird.to_dict() for bird in birds]}), 200
    except Exception as e:
        print(f"[ERROR] Get birds failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Lấy danh sách thất bại'}), 500


@crud_bp.route('/birds', methods=['POST'])
def create_bird():
    """Create bird (Admin only)"""
    if not check_admin():
        return jsonify({'success': False, 'message': 'Không có quyền truy cập'}), 403
    
    try:
        data = request.get_json()
        name_vi = data.get('name_vi', '').strip()
        name_en = data.get('name_en', '').strip()
        name_sci = data.get('name_sci', '').strip()

        if not name_vi or not name_en or not name_sci:
            return jsonify({'success': False, 'message': 'Thiếu thông tin hợp lệ'}), 400

        # Check duplicate scientific name
        if Bird.query.filter_by(name_sci=name_sci).first():
            return jsonify({'success': False, 'message': 'Tên khoa học đã tồn tại'}), 400

        ready_for_recognition = data.get('ready_for_recognition', None)
        training_images_count = data.get('training_images_count', None)

        bird = Bird(
            name_vi=name_vi,
            name_en=name_en,
            name_sci=name_sci,
            description=data.get('description', '').strip(),
            characteristics=data.get('characteristics', '').strip(),
            region=data.get('region', '').strip(),
            season=data.get('season', '').strip(),
            rarity_level=data.get('rarity_level', '').strip(),
            conservation_status=data.get('conservation_status', '').strip(),
            image=data.get('image', '').strip()
        )

        if ready_for_recognition is not None:
            bird.ready_for_recognition = bool(ready_for_recognition)
        if training_images_count is not None and str(training_images_count).strip() != '':
            try:
                bird.training_images_count = int(training_images_count)
            except Exception:
                return jsonify({'success': False, 'message': 'training_images_count không hợp lệ'}), 400

        db.session.add(bird)
        db.session.commit()

        return jsonify({'success': True, 'message': 'Tạo loài chim thành công', 'bird': bird.to_dict()}), 201
    except Exception as e:
        db.session.rollback()
        print(f"[ERROR] Create bird failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Tạo loài chim thất bại'}), 500


@crud_bp.route('/birds/<int:bird_id>', methods=['PUT'])
def update_bird(bird_id):
    """Update bird (Admin only)"""
    if not check_admin():
        return jsonify({'success': False, 'message': 'Không có quyền truy cập'}), 403
    
    try:
        bird = Bird.query.get(bird_id)
        if not bird:
            return jsonify({'success': False, 'message': 'Loài chim không tồn tại'}), 404

        data = request.get_json() or {}

        if 'name_sci' in data:
            new_name_sci = (data.get('name_sci') or '').strip()
            if not new_name_sci:
                return jsonify({'success': False, 'message': 'Tên khoa học không hợp lệ'}), 400
            existing = Bird.query.filter(Bird.name_sci == new_name_sci, Bird.id != bird.id).first()
            if existing:
                return jsonify({'success': False, 'message': 'Tên khoa học đã tồn tại'}), 400
            bird.name_sci = new_name_sci

        for field in ['name_vi', 'name_en', 'description', 'characteristics', 
                      'region', 'season', 'rarity_level', 'conservation_status', 'image']:
            if field in data:
                value = data.get(field)
                setattr(bird, field, value.strip() if isinstance(value, str) else value)

        if 'ready_for_recognition' in data:
            bird.ready_for_recognition = bool(data.get('ready_for_recognition'))
        if 'training_images_count' in data:
            tic = data.get('training_images_count')
            if tic is None or str(tic).strip() == '':
                pass
            else:
                try:
                    bird.training_images_count = int(tic)
                except Exception:
                    return jsonify({'success': False, 'message': 'training_images_count không hợp lệ'}), 400

        db.session.commit()
        return jsonify({'success': True, 'message': 'Cập nhật loài chim thành công', 'bird': bird.to_dict()}), 200
    except Exception as e:
        db.session.rollback()
        print(f"[ERROR] Update bird failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Cập nhật thất bại'}), 500


@crud_bp.route('/birds/<int:bird_id>', methods=['DELETE'])
def delete_bird(bird_id):
    """Delete bird (Admin only)"""
    if not check_admin():
        return jsonify({'success': False, 'message': 'Không có quyền truy cập'}), 403
    
    try:
        bird = Bird.query.get(bird_id)
        if not bird:
            return jsonify({'success': False, 'message': 'Loài chim không tồn tại'}), 404

        db.session.delete(bird)
        db.session.commit()
        return jsonify({'success': True, 'message': 'Xóa loài chim thành công'}), 200
    except Exception as e:
        db.session.rollback()
        print(f"[ERROR] Delete bird failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Không thể xóa loài chim (đang được sử dụng)'}), 500


# ==========================================
# AI MODEL MANAGEMENT
# ==========================================
@crud_bp.route('/ai-models', methods=['GET'])
def get_ai_models():
    """Get all AI models (Admin only)"""
    if not check_admin():
        return jsonify({'success': False, 'message': 'Không có quyền truy cập'}), 403
    
    try:
        models = AIModel.query.all()
        dataset_info = get_top50_dataset_info()
        result = []
        for model in models:
            d = model.to_dict()
            # Attach dataset stats for admin viewing.
            if dataset_info:
                d['dataset_info'] = dataset_info
            result.append(d)
        return jsonify({'success': True, 'models': result}), 200
    except Exception as e:
        print(f"[ERROR] Get AI models failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Lấy danh sách thất bại'}), 500


@crud_bp.route('/ai-models', methods=['POST'])
def create_ai_model():
    """Create new AI model (Admin only)"""
    if not check_admin():
        return jsonify({'success': False, 'message': 'Không có quyền truy cập'}), 403

    try:
        data = request.get_json() or {}
        name = (data.get('name') or '').strip()
        version = (data.get('version') or '').strip()
        description = (data.get('description') or '').strip() or None
        file_path = (data.get('file_path') or '').strip()
        is_active = bool(data.get('is_active', False))

        accuracy = data.get('accuracy', None)
        if accuracy in ('', None):
            accuracy = None
        else:
            try:
                accuracy = float(accuracy)
            except Exception:
                return jsonify({'success': False, 'message': 'Accuracy không hợp lệ'}), 400

        if not name or not version or not file_path:
            return jsonify({'success': False, 'message': 'Thiếu thông tin hợp lệ'}), 400

        if is_active:
            AIModel.query.update({AIModel.is_active: False})

        model = AIModel(
            name=name,
            version=version,
            accuracy=accuracy,
            description=description,
            file_path=file_path,
            is_active=is_active,
        )
        db.session.add(model)
        db.session.commit()

        d = model.to_dict()
        dataset_info = get_top50_dataset_info()
        if dataset_info:
            d['dataset_info'] = dataset_info
        return jsonify({'success': True, 'message': 'Tạo mô hình thành công', 'model': d}), 201
    except Exception as e:
        db.session.rollback()
        print(f"[ERROR] Create AI model failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Tạo mô hình thất bại'}), 500


@crud_bp.route('/ai-models/<int:model_id>', methods=['PUT'])
def update_ai_model(model_id):
    """Update AI model (Admin only)"""
    if not check_admin():
        return jsonify({'success': False, 'message': 'Không có quyền truy cập'}), 403

    try:
        model = AIModel.query.get(model_id)
        if not model:
            return jsonify({'success': False, 'message': 'Mô hình không tồn tại'}), 404

        data = request.get_json() or {}

        if 'name' in data:
            model.name = (data.get('name') or '').strip() or model.name
        if 'version' in data:
            model.version = (data.get('version') or '').strip() or model.version
        if 'description' in data:
            model.description = (data.get('description') or '').strip() or None
        if 'file_path' in data:
            file_path = (data.get('file_path') or '').strip()
            if file_path:
                model.file_path = file_path
        if 'accuracy' in data:
            accuracy = data.get('accuracy', None)
            if accuracy in ('', None):
                model.accuracy = None
            else:
                try:
                    model.accuracy = float(accuracy)
                except Exception:
                    return jsonify({'success': False, 'message': 'Accuracy không hợp lệ'}), 400

        if 'is_active' in data:
            is_active = bool(data.get('is_active'))
            if is_active:
                AIModel.query.update({AIModel.is_active: False})
            model.is_active = is_active

        if not model.name or not model.version or not model.file_path:
            return jsonify({'success': False, 'message': 'Thiếu thông tin hợp lệ'}), 400

        db.session.commit()

        d = model.to_dict()
        dataset_info = get_top50_dataset_info()
        if dataset_info:
            d['dataset_info'] = dataset_info
        return jsonify({'success': True, 'message': 'Cập nhật mô hình thành công', 'model': d}), 200
    except Exception as e:
        db.session.rollback()
        print(f"[ERROR] Update AI model failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Cập nhật thất bại'}), 500


@crud_bp.route('/ai-models/<int:model_id>', methods=['DELETE'])
def delete_ai_model(model_id):
    """Delete AI model (Admin only)"""
    if not check_admin():
        return jsonify({'success': False, 'message': 'Không có quyền truy cập'}), 403

    try:
        model = AIModel.query.get(model_id)
        if not model:
            return jsonify({'success': False, 'message': 'Mô hình không tồn tại'}), 404

        db.session.delete(model)
        db.session.commit()
        return jsonify({'success': True, 'message': 'Xóa mô hình thành công'}), 200
    except Exception as e:
        db.session.rollback()
        print(f"[ERROR] Delete AI model failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Không thể xóa mô hình (đang được sử dụng)'}), 500


# ==========================================
# MISIDENTIFICATION REPORT MANAGEMENT
# ==========================================
@crud_bp.route('/reports', methods=['GET'])
def get_reports():
    """Get all misidentification reports (Admin only)"""
    if not check_admin():
        return jsonify({'success': False, 'message': 'Không có quyền truy cập'}), 403
    
    try:
        reports = MisidentificationReport.query.order_by(MisidentificationReport.created_at.desc()).all()
        return jsonify({'success': True, 'reports': [report.to_dict() for report in reports]}), 200
    except Exception as e:
        print(f"[ERROR] Get reports failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Lấy báo cáo thất bại'}), 500


@crud_bp.route('/reports/<int:report_id>', methods=['PUT'])
def update_report(report_id):
    """Update report status (Admin only)"""
    if not check_admin():
        return jsonify({'success': False, 'message': 'Không có quyền truy cập'}), 403
    
    try:
        report = MisidentificationReport.query.get(report_id)
        if not report:
            return jsonify({'success': False, 'message': 'Báo cáo không tồn tại'}), 404

        data = request.get_json()
        if 'status' in data:
            report.status = data['status']
        if 'admin_note' in data:
            report.admin_note = data['admin_note'].strip()

        db.session.commit()
        return jsonify({'success': True, 'message': 'Cập nhật báo cáo thành công', 'report': report.to_dict()}), 200
    except Exception as e:
        db.session.rollback()
        print(f"[ERROR] Update report failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Cập nhật thất bại'}), 500


@crud_bp.route('/reports/<int:report_id>', methods=['DELETE'])
def delete_report(report_id):
    """Delete report (Admin only)"""
    if not check_admin():
        return jsonify({'success': False, 'message': 'Không có quyền truy cập'}), 403
    
    try:
        report = MisidentificationReport.query.get(report_id)
        if not report:
            return jsonify({'success': False, 'message': 'Báo cáo không tồn tại'}), 404

        db.session.delete(report)
        db.session.commit()
        return jsonify({'success': True, 'message': 'Xóa báo cáo thành công'}), 200
    except Exception as e:
        db.session.rollback()
        print(f"[ERROR] Delete report failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Xóa thất bại'}), 500
