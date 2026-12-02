"""
Feedback Service - Liên hệ và phản hồi
"""
from flask import Blueprint, jsonify, request, session
from models import db, UserFeedback, MisidentificationReport, User, RecognitionResult, Bird
from datetime import datetime

feedback_service = Blueprint('feedback_service', __name__, url_prefix='/api/feedback')


def _to_public_upload_url(image_path: str | None) -> str | None:
    if not image_path:
        return None

    normalized = str(image_path).replace('\\', '/')

    # Common case: stored as workspace-relative like "uploads/recognition/xxx.jpg"
    if normalized.startswith('uploads/'):
        return '/' + normalized

    # If it's an absolute path that contains /uploads/, map to that subpath.
    marker = '/uploads/'
    idx = normalized.lower().rfind(marker)
    if idx != -1:
        return normalized[idx:]

    # Fallback: treat as relative path.
    return '/' + normalized.lstrip('/')


def _build_result_dict(result: RecognitionResult | None) -> dict | None:
    if not result:
        return None

    result_dict = {
        'id': result.id,
        'image_path': result.image_path,
        'image_url': _to_public_upload_url(result.image_path),
        'confidence': result.confidence,
        'created_at': result.created_at.isoformat() if result.created_at else None,
    }

    if result.bird_id:
        bird = Bird.query.get(result.bird_id)
        if bird:
            result_dict['bird'] = {
                'id': bird.id,
                'name_vi': bird.name_vi,
                'name_en': bird.name_en,
                'name_sci': bird.name_sci,
            }

    return result_dict


@feedback_service.route('/my-reports/updates', methods=['GET'])
def get_my_report_updates():
    """Get unseen resolved/rejected reports for the logged-in user."""
    try:
        user_id = session.get('user_id')
        role = session.get('role')
        if not user_id or role != 'user':
            return jsonify({'success': False, 'message': 'Không có quyền truy cập'}), 403

        reports = MisidentificationReport.query\
            .filter(MisidentificationReport.user_id == int(user_id))\
            .filter(MisidentificationReport.status.in_(['resolved', 'rejected']))\
            .filter((MisidentificationReport.user_seen.is_(False)) | (MisidentificationReport.user_seen.is_(None)))\
            .order_by(MisidentificationReport.created_at.desc())\
            .all()

        reports_data = []
        for report in reports:
            d = report.to_dict()
            d['result'] = _build_result_dict(RecognitionResult.query.get(report.result_id))
            reports_data.append(d)

        return jsonify({'success': True, 'reports': reports_data}), 200
    except Exception as e:
        print(f"[ERROR] Get my report updates failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Không thể tải thông báo'}), 500


@feedback_service.route('/my-reports/<int:report_id>', methods=['GET'])
def get_my_report_detail(report_id: int):
    """Get report detail for the logged-in user."""
    try:
        user_id = session.get('user_id')
        role = session.get('role')
        if not user_id or role != 'user':
            return jsonify({'success': False, 'message': 'Không có quyền truy cập'}), 403

        report = MisidentificationReport.query.get(report_id)
        if not report or report.user_id != int(user_id):
            return jsonify({'success': False, 'message': 'Báo cáo không tồn tại'}), 404

        d = report.to_dict()
        d['result'] = _build_result_dict(RecognitionResult.query.get(report.result_id))

        return jsonify({'success': True, 'report': d}), 200
    except Exception as e:
        print(f"[ERROR] Get my report detail failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Không thể tải chi tiết'}), 500


@feedback_service.route('/my-reports/<int:report_id>/seen', methods=['POST'])
def mark_my_report_seen(report_id: int):
    """Mark a report as seen by the logged-in user."""
    try:
        user_id = session.get('user_id')
        role = session.get('role')
        if not user_id or role != 'user':
            return jsonify({'success': False, 'message': 'Không có quyền truy cập'}), 403

        report = MisidentificationReport.query.get(report_id)
        if not report or report.user_id != int(user_id):
            return jsonify({'success': False, 'message': 'Báo cáo không tồn tại'}), 404

        report.user_seen = True
        report.user_seen_at = datetime.utcnow()
        db.session.commit()
        return jsonify({'success': True}), 200
    except Exception as e:
        db.session.rollback()
        print(f"[ERROR] Mark my report seen failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Không thể cập nhật trạng thái đã xem'}), 500

# ==========================================
# SUBMIT FEEDBACK
# ==========================================
@feedback_service.route('/submit', methods=['POST'])
def submit_feedback():
    """
    Submit user feedback/contact
    Request body: {
        "name": "...",
        "email": "...",
        "message": "..."
    }
    """
    try:
        data = request.get_json()
        name = data.get('name', '').strip()
        email = data.get('email', '').strip()
        message = data.get('message', '').strip()

        # Validation
        if not name or not email or not message:
            return jsonify({'success': False, 'message': 'Vui lòng nhập đầy đủ thông tin'}), 400

        if len(name) < 2:
            return jsonify({'success': False, 'message': 'Tên quá ngắn'}), 400

        # Basic email validation
        import re
        if not re.match(r'^[\w\.-]+@[\w\.-]+\.\w+$', email):
            return jsonify({'success': False, 'message': 'Email không hợp lệ'}), 400

        if len(message) < 10:
            return jsonify({'success': False, 'message': 'Nội dung phản hồi quá ngắn'}), 400

        # Create feedback
        feedback = UserFeedback(
            name=name,
            email=email,
            message=message,
            status='pending'
        )

        db.session.add(feedback)
        db.session.commit()

        return jsonify({
            'success': True,
            'message': 'Gửi phản hồi thành công! Chúng tôi sẽ phản hồi sớm nhất.',
            'feedback': feedback.to_dict()
        }), 201

    except Exception as e:
        db.session.rollback()
        print(f"[ERROR] Submit feedback failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Gửi phản hồi thất bại. Vui lòng thử lại'}), 500


# ==========================================
# GET ALL FEEDBACK (Admin only)
# ==========================================
@feedback_service.route('/all', methods=['GET'])
def get_all_feedback():
    """Get all feedback submissions (Admin only)"""
    try:
        # Check if admin
        role = session.get('role')
        if role != 'admin':
            return jsonify({'success': False, 'message': 'Không có quyền truy cập'}), 403

        # Get filter parameters
        status = request.args.get('status')  # pending, resolved
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)

        # Build query
        query = UserFeedback.query

        if status:
            query = query.filter_by(status=status)

        # Pagination
        pagination = query.order_by(UserFeedback.created_at.desc())\
            .paginate(page=page, per_page=per_page, error_out=False)

        feedbacks = pagination.items

        return jsonify({
            'success': True,
            'feedbacks': [feedback.to_dict() for feedback in feedbacks],
            'total': pagination.total,
            'page': page,
            'pages': pagination.pages
        }), 200

    except Exception as e:
        print(f"[ERROR] Get feedbacks failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Lấy danh sách phản hồi thất bại'}), 500


# ==========================================
# GET FEEDBACK BY ID
# ==========================================
@feedback_service.route('/<int:feedback_id>', methods=['GET'])
def get_feedback(feedback_id):
    """Get specific feedback details (Admin only)"""
    try:
        # Check if admin
        role = session.get('role')
        if role != 'admin':
            return jsonify({'success': False, 'message': 'Không có quyền truy cập'}), 403

        feedback = UserFeedback.query.get(feedback_id)
        if not feedback:
            return jsonify({'success': False, 'message': 'Phản hồi không tồn tại'}), 404

        return jsonify({
            'success': True,
            'feedback': feedback.to_dict()
        }), 200

    except Exception as e:
        print(f"[ERROR] Get feedback failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Lấy thông tin thất bại'}), 500


# ==========================================
# UPDATE FEEDBACK STATUS
# ==========================================
@feedback_service.route('/<int:feedback_id>', methods=['PUT'])
def update_feedback(feedback_id):
    """
    Update feedback status/note (Admin only)
    Request body: {
        "status": "pending|resolved",
        "admin_note": "..."
    }
    """
    try:
        # Check if admin
        role = session.get('role')
        if role != 'admin':
            return jsonify({'success': False, 'message': 'Không có quyền truy cập'}), 403

        feedback = UserFeedback.query.get(feedback_id)
        if not feedback:
            return jsonify({'success': False, 'message': 'Phản hồi không tồn tại'}), 404

        data = request.get_json()
        
        # Update status
        if 'status' in data:
            status = data['status']
            if status not in ['pending', 'resolved']:
                return jsonify({'success': False, 'message': 'Trạng thái không hợp lệ'}), 400
            feedback.status = status

        # Update admin note
        if 'admin_note' in data:
            feedback.admin_note = data['admin_note'].strip()

        db.session.commit()

        return jsonify({
            'success': True,
            'message': 'Cập nhật phản hồi thành công',
            'feedback': feedback.to_dict()
        }), 200

    except Exception as e:
        db.session.rollback()
        print(f"[ERROR] Update feedback failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Cập nhật thất bại'}), 500


# ==========================================
# DELETE FEEDBACK
# ==========================================
@feedback_service.route('/<int:feedback_id>', methods=['DELETE'])
def delete_feedback(feedback_id):
    """Delete feedback (Admin only)"""
    try:
        # Check if admin
        role = session.get('role')
        if role != 'admin':
            return jsonify({'success': False, 'message': 'Không có quyền truy cập'}), 403

        feedback = UserFeedback.query.get(feedback_id)
        if not feedback:
            return jsonify({'success': False, 'message': 'Phản hồi không tồn tại'}), 404

        db.session.delete(feedback)
        db.session.commit()

        return jsonify({
            'success': True,
            'message': 'Xóa phản hồi thành công'
        }), 200

    except Exception as e:
        db.session.rollback()
        print(f"[ERROR] Delete feedback failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Xóa thất bại'}), 500


# ==========================================
# GET FEEDBACK LIST (Admin only)
# ==========================================
@feedback_service.route('/list', methods=['GET'])
def get_feedback_list():
    """Get all feedback (Admin only) - simplified endpoint"""
    try:
        # Check if admin
        role = session.get('role')
        if role != 'admin':
            return jsonify({'success': False, 'message': 'Không có quyền truy cập'}), 403

        # Get all feedback ordered by created_at desc
        feedbacks = UserFeedback.query.order_by(UserFeedback.created_at.desc()).all()

        return jsonify({
            'success': True,
            'feedback': [fb.to_dict() for fb in feedbacks]
        }), 200

    except Exception as e:
        print(f"[ERROR] Get feedback list failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Lấy danh sách phản hồi thất bại'}), 500


# ==========================================
# GET ALL MISIDENTIFICATION REPORTS (Admin only)
# ==========================================
@feedback_service.route('/reports', methods=['GET'])
def get_all_reports():
    """Get all misidentification reports (Admin only)"""
    try:
        # Check if admin
        role = session.get('role')
        if role != 'admin':
            return jsonify({'success': False, 'message': 'Không có quyền truy cập'}), 403

        # Get all reports with user and recognition result data
        reports = MisidentificationReport.query\
            .order_by(MisidentificationReport.created_at.desc())\
            .all()

        reports_data = []
        for report in reports:
            report_dict = report.to_dict()
            
            # Add user info
            user = User.query.get(report.user_id)
            if user:
                report_dict['user'] = {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email
                }
            
            # Add recognition result and bird info
            result = RecognitionResult.query.get(report.result_id)
            if result:
                result_dict = {
                    'id': result.id,
                    'image_path': result.image_path,
                    'image_url': _to_public_upload_url(result.image_path),
                    'confidence': result.confidence,
                    'created_at': result.created_at.isoformat() if result.created_at else None
                }
                
                # Add bird info
                if result.bird_id:
                    bird = Bird.query.get(result.bird_id)
                    if bird:
                        result_dict['bird'] = {
                            'id': bird.id,
                            'name_vi': bird.name_vi,
                            'name_en': bird.name_en,
                            'name_sci': bird.name_sci
                        }
                
                report_dict['result'] = result_dict

            reports_data.append(report_dict)

        return jsonify({
            'success': True,
            'reports': reports_data
        }), 200

    except Exception as e:
        print(f"[ERROR] Get reports failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Lấy danh sách báo cáo thất bại'}), 500


# ==========================================
# GET REPORT BY ID (Admin only)
# ==========================================
@feedback_service.route('/reports/<int:report_id>', methods=['GET'])
def get_report(report_id):
    """Get specific report details (Admin only)"""
    try:
        # Check if admin
        role = session.get('role')
        if role != 'admin':
            return jsonify({'success': False, 'message': 'Không có quyền truy cập'}), 403

        report = MisidentificationReport.query.get(report_id)
        if not report:
            return jsonify({'success': False, 'message': 'Báo cáo không tồn tại'}), 404

        report_dict = report.to_dict()
        
        # Add user info
        user = User.query.get(report.user_id)
        if user:
            report_dict['user'] = {
                'id': user.id,
                'username': user.username,
                'email': user.email
            }
        
        # Add recognition result and bird info
        result = RecognitionResult.query.get(report.result_id)
        if result:
            result_dict = {
                'id': result.id,
                'image_path': result.image_path,
                'image_url': _to_public_upload_url(result.image_path),
                'confidence': result.confidence,
                'created_at': result.created_at.isoformat() if result.created_at else None
            }
            
            # Add bird info
            if result.bird_id:
                bird = Bird.query.get(result.bird_id)
                if bird:
                    result_dict['bird'] = {
                        'id': bird.id,
                        'name_vi': bird.name_vi,
                        'name_en': bird.name_en,
                        'name_sci': bird.name_sci
                    }
            
            report_dict['result'] = result_dict

        return jsonify({
            'success': True,
            'report': report_dict
        }), 200

    except Exception as e:
        print(f"[ERROR] Get report failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Lấy thông tin báo cáo thất bại'}), 500


# ==========================================
# UPDATE REPORT STATUS (Admin only)
# ==========================================
@feedback_service.route('/reports/<int:report_id>', methods=['PUT'])
def update_report(report_id):
    """
    Update report status/note (Admin only)
    Request body: {
        "status": "pending|resolved|rejected",
        "admin_note": "..."
    }
    """
    try:
        # Check if admin
        role = session.get('role')
        if role != 'admin':
            return jsonify({'success': False, 'message': 'Không có quyền truy cập'}), 403

        report = MisidentificationReport.query.get(report_id)
        if not report:
            return jsonify({'success': False, 'message': 'Báo cáo không tồn tại'}), 404

        data = request.get_json()
        
        # Update status
        if 'status' in data:
            status = data['status']
            if status not in ['pending', 'resolved', 'rejected']:
                return jsonify({'success': False, 'message': 'Trạng thái không hợp lệ'}), 400
            old_status = report.status
            report.status = status

            # If admin changes status to resolved/rejected, mark as unseen for the user
            if old_status != status and status in ['resolved', 'rejected']:
                try:
                    report.user_seen = False
                    report.user_seen_at = None
                except Exception:
                    # In case DB hasn't been migrated yet; startup migration should handle it.
                    pass

        # Update admin note
        if 'admin_note' in data:
            report.admin_note = data['admin_note'].strip() if data['admin_note'] else None

        db.session.commit()

        return jsonify({
            'success': True,
            'message': 'Cập nhật báo cáo thành công',
            'report': report.to_dict()
        }), 200

    except Exception as e:
        db.session.rollback()
        print(f"[ERROR] Update report failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Cập nhật thất bại'}), 500


# ==========================================
# DELETE REPORT (Admin only)
# ==========================================
@feedback_service.route('/reports/<int:report_id>', methods=['DELETE'])
def delete_report(report_id):
    """Delete report (Admin only)"""
    try:
        # Check if admin
        role = session.get('role')
        if role != 'admin':
            return jsonify({'success': False, 'message': 'Không có quyền truy cập'}), 403

        report = MisidentificationReport.query.get(report_id)
        if not report:
            return jsonify({'success': False, 'message': 'Báo cáo không tồn tại'}), 404

        db.session.delete(report)
        db.session.commit()

        return jsonify({
            'success': True,
            'message': 'Xóa báo cáo thành công'
        }), 200

    except Exception as e:
        db.session.rollback()
        print(f"[ERROR] Delete report failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Xóa thất bại'}), 500
