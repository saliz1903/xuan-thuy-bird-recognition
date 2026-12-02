"""
Statistics Service - Thống kê dữ liệu
"""
from flask import Blueprint, jsonify, request, session
from typing import Optional
from models import (
    db,
    Bird,
    User,
    RecognitionResult,
    StatisticsReport,
    RecognitionBookmark,
    MisidentificationReport,
)
from sqlalchemy import func, extract
from datetime import datetime, timedelta
import json

statistics_service = Blueprint('statistics_service', __name__, url_prefix='/api/statistics')


def _require_user_login():
    user_id = session.get('user_id')
    role = session.get('role')
    if not user_id or role != 'user':
        return None, (jsonify({'success': False, 'message': 'Vui lòng đăng nhập tài khoản user'}), 401)
    return int(user_id), None


def _clamp_int(value: int, *, min_value: int, max_value: int) -> int:
    return max(min_value, min(int(value), max_value))


def _get_min_conf(default: Optional[float] = None) -> Optional[float]:
    min_conf = request.args.get('min_conf', default, type=float)
    if min_conf is None:
        return None
    try:
        min_conf = float(min_conf)
    except Exception:
        return default
    if min_conf < 0.0:
        return 0.0
    if min_conf > 1.0:
        return 1.0
    return min_conf

# ==========================================
# GET OVERVIEW STATISTICS
# ==========================================
@statistics_service.route('/overview', methods=['GET'])
def get_overview():
    """Get overview statistics"""
    try:
        # Total species count
        total_species = Bird.query.count()
        
        # Total recognition count
        total_recognitions = RecognitionResult.query.count()
        
        # Total users count
        total_users = User.query.filter(User.role == 'user').count()
        
        # Endangered species count (conservation status)
        endangered_species = Bird.query.filter(
            Bird.conservation_status.in_(['VU', 'EN', 'CR'])
        ).count()
        
        # Recent recognitions (last 7 days)
        seven_days_ago = datetime.utcnow() - timedelta(days=7)
        recent_recognitions = RecognitionResult.query.filter(
            RecognitionResult.created_at >= seven_days_ago
        ).count()

        return jsonify({
            'success': True,
            'statistics': {
                'total_species': total_species,
                'total_recognitions': total_recognitions,
                'total_users': total_users,
                'endangered_species': endangered_species,
                'recent_recognitions': recent_recognitions
            }
        }), 200

    except Exception as e:
        print(f"[ERROR] Get overview failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Lấy thống kê thất bại'}), 500


# ==========================================
# SPECIES COUNT STATISTICS
# ==========================================
@statistics_service.route('/species-count', methods=['GET'])
def get_species_count():
    """Get species count by various categories"""
    try:
        # Count by rarity level
        by_rarity = db.session.query(
            Bird.rarity_level,
            func.count(Bird.id)
        ).group_by(Bird.rarity_level).all()

        # Count by conservation status
        by_conservation = db.session.query(
            Bird.conservation_status,
            func.count(Bird.id)
        ).group_by(Bird.conservation_status).all()

        # Count by region
        by_region = db.session.query(
            Bird.region,
            func.count(Bird.id)
        ).group_by(Bird.region).all()

        return jsonify({
            'success': True,
            'data': {
                'by_rarity': [{'level': r[0], 'count': r[1]} for r in by_rarity if r[0]],
                'by_conservation': [{'status': c[0], 'count': c[1]} for c in by_conservation if c[0]],
                'by_region': [{'region': r[0], 'count': r[1]} for r in by_region if r[0]]
            }
        }), 200

    except Exception as e:
        print(f"[ERROR] Get species count failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Lấy thống kê thất bại'}), 500


# ==========================================
# RECOGNITION STATISTICS BY SPECIES
# ==========================================
@statistics_service.route('/recognition-by-species', methods=['GET'])
def get_recognition_by_species():
    """Get recognition count for each species"""
    try:
        # Get top recognized species
        limit = request.args.get('limit', 10, type=int)
        limit = _clamp_int(limit, min_value=1, max_value=50)

        min_conf = _get_min_conf(None)

        query = db.session.query(
            Bird.id,
            Bird.name_vi,
            Bird.name_en,
            func.count(RecognitionResult.id).label('count')
        ).join(RecognitionResult, Bird.id == RecognitionResult.bird_id)\
         .group_by(Bird.id)\
         .order_by(func.count(RecognitionResult.id).desc())

        if min_conf is not None:
            query = query.filter(RecognitionResult.confidence.isnot(None), RecognitionResult.confidence >= min_conf)

        results = query.limit(limit).all()

        return jsonify({
            'success': True,
            'data': [{
                'bird_id': r.id,
                'name_vi': r.name_vi,
                'name_en': r.name_en,
                'recognition_count': r.count
            } for r in results]
        }), 200

    except Exception as e:
        print(f"[ERROR] Get recognition by species failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Lấy thống kê thất bại'}), 500


# ==========================================
# RECOGNITION STATISTICS BY SEASON
# ==========================================
@statistics_service.route('/recognition-by-season', methods=['GET'])
def get_recognition_by_season():
    """Get recognition count grouped by bird season"""
    try:
        min_conf = _get_min_conf(None)

        season_expr = func.coalesce(func.nullif(func.trim(Bird.season), ''), 'Unknown')

        query = db.session.query(
            season_expr.label('season'),
            func.count(RecognitionResult.id).label('count'),
        ).join(RecognitionResult, Bird.id == RecognitionResult.bird_id)

        if min_conf is not None:
            query = query.filter(RecognitionResult.confidence.isnot(None), RecognitionResult.confidence >= min_conf)

        results = query.group_by(season_expr).order_by(func.count(RecognitionResult.id).desc()).all()

        return jsonify({
            'success': True,
            'data': [{
                'season': r.season,
                'recognition_count': r.count,
            } for r in results]
        }), 200
    except Exception as e:
        print(f"[ERROR] Get recognition by season failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Lấy thống kê thất bại'}), 500


# ==========================================
# SYSTEM-WIDE RECOGNITION SUMMARY
# ==========================================
@statistics_service.route('/recognition-summary', methods=['GET'])
def get_recognition_summary():
    """Get system-wide recognition summary with confidence buckets"""
    try:
        min_conf_recognized = _get_min_conf(0.50)
        min_conf_low = request.args.get('min_conf_low', 0.30, type=float)

        # Defensive bounds
        if min_conf_low is None:
            min_conf_low = 0.30
        min_conf_low = max(0.0, min(1.0, float(min_conf_low)))
        if min_conf_recognized is None:
            min_conf_recognized = 0.50
        min_conf_recognized = max(0.0, min(1.0, float(min_conf_recognized)))

        total_uploads = RecognitionResult.query.count()

        recognized_count = RecognitionResult.query.filter(
            RecognitionResult.bird_id.isnot(None),
            RecognitionResult.confidence.isnot(None),
            RecognitionResult.confidence >= min_conf_recognized,
        ).count()

        low_confidence_count = RecognitionResult.query.filter(
            RecognitionResult.confidence.isnot(None),
            RecognitionResult.confidence >= min_conf_low,
            RecognitionResult.confidence < min_conf_recognized,
        ).count()

        unrecognized_count = RecognitionResult.query.filter(
            (RecognitionResult.confidence.is_(None)) | (RecognitionResult.confidence < min_conf_low)
        ).count()

        return jsonify({
            'success': True,
            'statistics': {
                'total_uploads': total_uploads,
                'recognized_count': recognized_count,
                'low_confidence_count': low_confidence_count,
                'unrecognized_count': unrecognized_count,
                'min_conf_recognized': min_conf_recognized,
                'min_conf_low': min_conf_low,
            }
        }), 200
    except Exception as e:
        print(f"[ERROR] Get recognition summary failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Lấy thống kê thất bại'}), 500


# ==========================================
# RED BOOK (ENDANGERED) SUMMARY (LIGHTWEIGHT)
# ==========================================
@statistics_service.route('/redbook-summary', methods=['GET'])
def get_redbook_summary():
    """Get lightweight summary for redbook/endangered species and recognitions"""
    try:
        statuses = ['VU', 'EN', 'CR']
        min_conf = _get_min_conf(0.50)

        total_redbook_species = Bird.query.filter(Bird.conservation_status.in_(statuses)).count()

        species_by_status = db.session.query(
            Bird.conservation_status,
            func.count(Bird.id).label('count'),
        ).filter(Bird.conservation_status.in_(statuses))\
         .group_by(Bird.conservation_status)\
         .order_by(func.count(Bird.id).desc())\
         .all()

        recog_query = db.session.query(
            Bird.conservation_status,
            func.count(RecognitionResult.id).label('count'),
        ).join(RecognitionResult, Bird.id == RecognitionResult.bird_id)\
         .filter(Bird.conservation_status.in_(statuses))\
         .group_by(Bird.conservation_status)\
         .order_by(func.count(RecognitionResult.id).desc())

        if min_conf is not None:
            recog_query = recog_query.filter(RecognitionResult.confidence.isnot(None), RecognitionResult.confidence >= min_conf)

        recognitions_by_status = recog_query.all()

        total_redbook_recognitions = db.session.query(func.count(RecognitionResult.id))\
            .join(Bird, Bird.id == RecognitionResult.bird_id)\
            .filter(Bird.conservation_status.in_(statuses))

        if min_conf is not None:
            total_redbook_recognitions = total_redbook_recognitions.filter(
                RecognitionResult.confidence.isnot(None),
                RecognitionResult.confidence >= min_conf,
            )

        total_redbook_recognitions_value = total_redbook_recognitions.scalar() or 0

        return jsonify({
            'success': True,
            'statistics': {
                'statuses': statuses,
                'total_redbook_species': total_redbook_species,
                'total_redbook_recognitions': int(total_redbook_recognitions_value),
                'min_conf': min_conf,
                'species_by_status': [{
                    'status': s[0],
                    'count': s[1],
                } for s in species_by_status],
                'recognitions_by_status': [{
                    'status': r[0],
                    'count': r[1],
                } for r in recognitions_by_status],
            }
        }), 200
    except Exception as e:
        print(f"[ERROR] Get redbook summary failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Lấy thống kê thất bại'}), 500


# ==========================================
# RECOGNITION STATISTICS BY TIME
# ==========================================
@statistics_service.route('/recognition-by-time', methods=['GET'])
def get_recognition_by_time():
    """Get recognition count over time"""
    try:
        # Get time range
        days = request.args.get('days', 30, type=int)
        start_date = datetime.utcnow() - timedelta(days=days)

        # Group by date
        results = db.session.query(
            func.date(RecognitionResult.created_at).label('date'),
            func.count(RecognitionResult.id).label('count')
        ).filter(RecognitionResult.created_at >= start_date)\
         .group_by(func.date(RecognitionResult.created_at))\
         .order_by('date')\
         .all()

        return jsonify({
            'success': True,
            'data': [{
                'date': (r.date.isoformat() if hasattr(r.date, 'isoformat') else (str(r.date) if r.date else None)),
                'count': r.count
            } for r in results]
        }), 200

    except Exception as e:
        print(f"[ERROR] Get recognition by time failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Lấy thống kê thất bại'}), 500


# ==========================================
# USER STATISTICS
# ==========================================
@statistics_service.route('/users', methods=['GET'])
def get_user_statistics():
    """Get user activity statistics"""
    try:
        # Total users
        total_users = User.query.filter(User.role == 'user').count()
        
        # Active users (users with recognitions)
        active_users = db.session.query(func.count(func.distinct(RecognitionResult.user_id))).scalar()
        
        # New users (last 30 days)
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        new_users = User.query.filter(
            User.role == 'user',
            User.created_at >= thirty_days_ago
        ).count()

        # Top users by recognition count
        top_users = db.session.query(
            User.id,
            User.username,
            func.count(RecognitionResult.id).label('count')
        ).join(RecognitionResult, User.id == RecognitionResult.user_id)\
         .group_by(User.id)\
         .order_by(func.count(RecognitionResult.id).desc())\
         .limit(10)\
         .all()

        return jsonify({
            'success': True,
            'data': {
                'total_users': total_users,
                'active_users': active_users or 0,
                'new_users': new_users,
                'top_users': [{
                    'user_id': u.id,
                    'username': u.username,
                    'recognition_count': u.count
                } for u in top_users]
            }
        }), 200

    except Exception as e:
        print(f"[ERROR] Get user statistics failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Lấy thống kê thất bại'}), 500


# ==========================================
# PER-USER OVERVIEW STATISTICS
# ==========================================
@statistics_service.route('/user/overview', methods=['GET'])
def get_user_overview():
    """Get overview statistics for the current logged-in user"""
    try:
        user_id, err = _require_user_login()
        if err:
            return err

        total_uploads = RecognitionResult.query.filter(
            RecognitionResult.user_id == user_id
        ).count()

        recognized_count = RecognitionResult.query.filter(
            RecognitionResult.user_id == user_id,
            RecognitionResult.bird_id.isnot(None),
            RecognitionResult.confidence.isnot(None),
            RecognitionResult.confidence >= 0.50,
        ).count()

        low_confidence_count = RecognitionResult.query.filter(
            RecognitionResult.user_id == user_id,
            RecognitionResult.confidence >= 0.30,
            RecognitionResult.confidence < 0.50,
        ).count()

        unrecognized_count = RecognitionResult.query.filter(
            RecognitionResult.user_id == user_id,
            (RecognitionResult.confidence.is_(None)) | (RecognitionResult.confidence < 0.30),
        ).count()

        distinct_species_recognized = db.session.query(
            func.count(func.distinct(RecognitionResult.bird_id))
        ).filter(
            RecognitionResult.user_id == user_id,
            RecognitionResult.bird_id.isnot(None),
            RecognitionResult.confidence.isnot(None),
            RecognitionResult.confidence >= 0.50,
        ).scalar() or 0

        saved_count = RecognitionBookmark.query.filter(
            RecognitionBookmark.user_id == user_id
        ).count()

        reports_count = MisidentificationReport.query.filter(
            MisidentificationReport.user_id == user_id
        ).count()

        seven_days_ago = datetime.utcnow() - timedelta(days=7)
        last_7_days_uploads = RecognitionResult.query.filter(
            RecognitionResult.user_id == user_id,
            RecognitionResult.created_at >= seven_days_ago,
        ).count()

        recognized_rate_percent = 0.0
        if total_uploads:
            recognized_rate_percent = round((recognized_count / total_uploads) * 100.0, 1)

        return jsonify({
            'success': True,
            'statistics': {
                'total_uploads': total_uploads,
                'recognized_count': recognized_count,
                'low_confidence_count': low_confidence_count,
                'unrecognized_count': unrecognized_count,
                'distinct_species_recognized': int(distinct_species_recognized),
                'saved_count': saved_count,
                'reports_count': reports_count,
                'last_7_days_uploads': last_7_days_uploads,
                'recognized_rate_percent': recognized_rate_percent,
            }
        }), 200

    except Exception as e:
        print(f"[ERROR] Get user overview failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Lấy thống kê thất bại'}), 500


# ==========================================
# PER-USER TOP SPECIES
# ==========================================
@statistics_service.route('/user/top-species', methods=['GET'])
def get_user_top_species():
    """Get top recognized species for the current logged-in user"""
    try:
        user_id, err = _require_user_login()
        if err:
            return err

        limit = request.args.get('limit', 5, type=int)
        limit = max(1, min(limit, 20))

        results = db.session.query(
            Bird.id,
            Bird.name_vi,
            Bird.name_en,
            Bird.name_sci,
            func.count(RecognitionResult.id).label('count'),
        ).join(RecognitionResult, Bird.id == RecognitionResult.bird_id)\
         .filter(RecognitionResult.user_id == user_id)\
         .filter(RecognitionResult.confidence.isnot(None), RecognitionResult.confidence >= 0.50)\
         .group_by(Bird.id)\
         .order_by(func.count(RecognitionResult.id).desc())\
         .limit(limit)\
         .all()

        return jsonify({
            'success': True,
            'data': [{
                'bird_id': r.id,
                'name_vi': r.name_vi,
                'name_en': r.name_en,
                'name_sci': r.name_sci,
                'recognition_count': r.count,
            } for r in results]
        }), 200

    except Exception as e:
        print(f"[ERROR] Get user top species failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Lấy thống kê thất bại'}), 500


# ==========================================
# ENDANGERED SPECIES STATISTICS
# ==========================================
@statistics_service.route('/endangered-species', methods=['GET'])
def get_endangered_species():
    """Get statistics for endangered species"""
    try:
        # Get endangered species (VU, EN, CR)
        endangered = Bird.query.filter(
            Bird.conservation_status.in_(['VU', 'EN', 'CR'])
        ).all()

        # Count by conservation status
        by_status = db.session.query(
            Bird.conservation_status,
            func.count(Bird.id)
        ).filter(Bird.conservation_status.in_(['VU', 'EN', 'CR']))\
         .group_by(Bird.conservation_status)\
         .all()

        return jsonify({
            'success': True,
            'data': {
                'total_endangered': len(endangered),
                'by_status': [{
                    'status': s[0],
                    'count': s[1],
                    'description': {
                        'VU': 'Sắp bị đe dọa',
                        'EN': 'Nguy cấp',
                        'CR': 'Cực kỳ nguy cấp'
                    }.get(s[0], s[0])
                } for s in by_status],
                'species': [bird.to_dict() for bird in endangered]
            }
        }), 200

    except Exception as e:
        print(f"[ERROR] Get endangered species failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Lấy thống kê thất bại'}), 500


# ==========================================
# CREATE STATISTICS REPORT
# ==========================================
@statistics_service.route('/reports', methods=['POST'])
def create_report():
    """
    Create a statistics report
    Request body: {
        "report_type": "species_count|recognition_count|user_activity|endangered",
        "parameters": {...}
    }
    """
    try:
        # Check if admin
        user_id = session.get('user_id')
        role = session.get('role')
        if role != 'admin':
            return jsonify({'success': False, 'message': 'Không có quyền truy cập'}), 403

        data = request.get_json()
        report_type = data.get('report_type')
        parameters = data.get('parameters', {})

        if not report_type:
            return jsonify({'success': False, 'message': 'Thiếu loại báo cáo'}), 400

        # Generate report data based on type
        report_data = {}
        
        if report_type == 'species_count':
            # Get species count data
            response = get_species_count()
            report_data = response.get_json()
            
        elif report_type == 'recognition_count':
            # Get recognition statistics
            response = get_recognition_by_species()
            report_data = response.get_json()
            
        elif report_type == 'user_activity':
            # Get user statistics
            response = get_user_statistics()
            report_data = response.get_json()
            
        elif report_type == 'endangered':
            # Get endangered species data
            response = get_endangered_species()
            report_data = response.get_json()

        # Save report
        report = StatisticsReport(
            report_type=report_type,
            data=json.dumps(report_data, ensure_ascii=False),
            created_by=user_id
        )
        db.session.add(report)
        db.session.commit()

        return jsonify({
            'success': True,
            'message': 'Tạo báo cáo thành công',
            'report': report.to_dict()
        }), 201

    except Exception as e:
        db.session.rollback()
        print(f"[ERROR] Create report failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Tạo báo cáo thất bại'}), 500


# ==========================================
# GET ALL REPORTS
# ==========================================
@statistics_service.route('/reports', methods=['GET'])
def get_all_reports():
    """Get all statistics reports (Admin only)"""
    try:
        # Check if admin
        role = session.get('role')
        if role != 'admin':
            return jsonify({'success': False, 'message': 'Không có quyền truy cập'}), 403

        reports = StatisticsReport.query.order_by(StatisticsReport.created_at.desc()).all()

        return jsonify({
            'success': True,
            'reports': [report.to_dict() for report in reports]
        }), 200

    except Exception as e:
        print(f"[ERROR] Get reports failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Lấy báo cáo thất bại'}), 500


# ==========================================
# DELETE REPORT
# ==========================================
@statistics_service.route('/reports/<int:report_id>', methods=['DELETE'])
def delete_report(report_id):
    """Delete a statistics report (Admin only)"""
    try:
        # Check if admin
        role = session.get('role')
        if role != 'admin':
            return jsonify({'success': False, 'message': 'Không có quyền truy cập'}), 403

        report = StatisticsReport.query.get(report_id)
        if not report:
            return jsonify({'success': False, 'message': 'Báo cáo không tồn tại'}), 404

        db.session.delete(report)
        db.session.commit()

        return jsonify({'success': True, 'message': 'Xóa báo cáo thành công'}), 200

    except Exception as e:
        db.session.rollback()
        print(f"[ERROR] Delete report failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Xóa báo cáo thất bại'}), 500
