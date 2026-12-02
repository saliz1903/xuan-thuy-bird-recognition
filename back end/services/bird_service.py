"""
Bird Service - Tra cứu và tìm kiếm loài chim
"""
from flask import Blueprint, jsonify, request
from models import db, Bird
from sqlalchemy import or_, and_

bird_service = Blueprint('bird_service', __name__, url_prefix='/api/birds')

# ==========================================
# GET ALL BIRDS
# ==========================================
@bird_service.route('/', methods=['GET'])
def get_all_birds():
    """
    Get all birds with optional filters
    Query params: 
    - search: search in name
    - region: filter by region
    - season: filter by season
    - rarity: filter by rarity level
    - conservation: filter by conservation status
    - page: page number
    - per_page: items per page
    """
    try:
        # Get query parameters
        search = request.args.get('search', '').strip()
        region = request.args.get('region', '').strip()
        season = request.args.get('season', '').strip()
        rarity = request.args.get('rarity', '').strip()
        conservation = request.args.get('conservation', '').strip()
        ready = request.args.get('ready', '').strip()
        redbook = request.args.get('redbook', '').strip()
        rare = request.args.get('rare', '').strip()
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)

        # DEBUG: Log request
        print(f"[DEBUG] API called - search:{search}, region:{region}, season:{season}, rarity:{rarity}, conservation:{conservation}, ready:{ready}, redbook:{redbook}, rare:{rare}")
        print(f"[DEBUG] Total birds in DB: {Bird.query.count()}")

        # Build query
        query = Bird.query

        # Apply filters (case-insensitive search for all fields including Vietnamese)
        if search:
            # Get all birds first, then filter in Python for proper Unicode support
            all_birds = query.all()
            search_lower = search.lower()

            def matches_extra_filters(bird: Bird) -> bool:
                if region and region.lower() not in (bird.region or '').lower():
                    return False
                if season and season.lower() not in (bird.season or '').lower():
                    return False
                if rarity and (bird.rarity_level or '') != rarity:
                    return False
                if conservation and (bird.conservation_status or '') != conservation:
                    return False

                if ready:
                    normalized = ready.lower()
                    if normalized in ('1', 'true', 'yes', 'y') and not bool(bird.ready_for_recognition):
                        return False
                    if normalized in ('0', 'false', 'no', 'n') and bool(bird.ready_for_recognition):
                        return False

                if redbook and redbook.lower() in ('1', 'true', 'yes', 'y'):
                    if (bird.conservation_status or '') not in ('VU', 'EN', 'CR'):
                        return False

                if rare and rare.lower() in ('1', 'true', 'yes', 'y'):
                    if (bird.rarity_level or '') not in ('rare', 'endangered', 'near_threatened'):
                        return False

                return True

            filtered_birds = []
            for bird in all_birds:
                name_match = (
                    search_lower in (bird.name_vi or '').lower() or
                    search_lower in (bird.name_en or '').lower() or
                    search_lower in (bird.name_sci or '').lower()
                )
                if name_match and matches_extra_filters(bird):
                    filtered_birds.append(bird)

            # Manually paginate filtered results
            start = (page - 1) * per_page
            end = start + per_page
            birds = filtered_birds[start:end]
            total = len(filtered_birds)
            pages = (total + per_page - 1) // per_page

            return jsonify({
                'success': True,
                'birds': [bird.to_dict() for bird in birds],
                'total': total,
                'page': page,
                'per_page': per_page,
                'pages': pages
            }), 200

        if region:
            query = query.filter(Bird.region.ilike(f'%{region}%'))

        if season:
            query = query.filter(Bird.season.ilike(f'%{season}%'))

        if rarity:
            query = query.filter(Bird.rarity_level == rarity)

        if conservation:
            query = query.filter(Bird.conservation_status == conservation)

        if ready:
            normalized = ready.lower()
            if normalized in ('1', 'true', 'yes', 'y'):
                query = query.filter(Bird.ready_for_recognition.is_(True))
            elif normalized in ('0', 'false', 'no', 'n'):
                query = query.filter(Bird.ready_for_recognition.is_(False))

        if redbook and redbook.lower() in ('1', 'true', 'yes', 'y'):
            query = query.filter(Bird.conservation_status.in_(['VU', 'EN', 'CR']))

        if rare and rare.lower() in ('1', 'true', 'yes', 'y'):
            query = query.filter(Bird.rarity_level.in_(['rare', 'endangered', 'near_threatened']))

        # Pagination
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        birds = pagination.items

        return jsonify({
            'success': True,
            'birds': [bird.to_dict() for bird in birds],
            'total': pagination.total,
            'page': page,
            'per_page': per_page,
            'pages': pagination.pages
        }), 200

    except Exception as e:
        print(f"[ERROR] Get birds failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Lấy dữ liệu thất bại'}), 500


# ==========================================
# GET BIRD BY ID
# ==========================================
@bird_service.route('/<int:bird_id>', methods=['GET'])
def get_bird_detail(bird_id):
    """Get detailed information about a specific bird"""
    try:
        bird = Bird.query.get(bird_id)
        if not bird:
            return jsonify({'success': False, 'message': 'Không tìm thấy loài chim'}), 404

        return jsonify({
            'success': True,
            'bird': bird.to_dict()
        }), 200

    except Exception as e:
        print(f"[ERROR] Get bird detail failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Lấy thông tin thất bại'}), 500


# ==========================================
# SEARCH BIRDS (Advanced)
# ==========================================
@bird_service.route('/search', methods=['POST'])
def search_birds():
    """
    Advanced bird search
    Request body: {
        "keyword": "...",
        "filters": {
            "region": "...",
            "season": "...",
            "rarity": "...",
            "conservation": "..."
        }
    }
    """
    try:
        data = request.get_json()
        keyword = data.get('keyword', '').strip()
        filters = data.get('filters', {})

        # Build query
        query = Bird.query

        # Keyword search
        if keyword:
            search_filter = or_(
                Bird.name_vi.ilike(f'%{keyword}%'),
                Bird.name_en.ilike(f'%{keyword}%'),
                Bird.name_sci.ilike(f'%{keyword}%'),
                Bird.characteristics.ilike(f'%{keyword}%')
            )
            query = query.filter(search_filter)

        # Apply filters
        if filters.get('region'):
            query = query.filter(Bird.region.ilike(f'%{filters["region"]}%'))

        if filters.get('season'):
            query = query.filter(Bird.season.ilike(f'%{filters["season"]}%'))

        if filters.get('rarity'):
            query = query.filter(Bird.rarity_level == filters['rarity'])

        if filters.get('conservation'):
            query = query.filter(Bird.conservation_status == filters['conservation'])

        birds = query.all()

        if not birds:
            return jsonify({
                'success': True,
                'message': 'Không tìm thấy kết quả',
                'birds': []
            }), 200

        return jsonify({
            'success': True,
            'birds': [bird.to_dict() for bird in birds],
            'total': len(birds)
        }), 200

    except Exception as e:
        print(f"[ERROR] Search birds failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Tìm kiếm thất bại'}), 500


# ==========================================
# GET FILTER OPTIONS
# ==========================================
@bird_service.route('/filters', methods=['GET'])
def get_filter_options():
    """Get available filter options (regions, seasons, rarity levels, etc.)"""
    try:
        # Get unique values for filters
        regions = db.session.query(Bird.region).distinct().filter(Bird.region.isnot(None)).all()
        seasons = db.session.query(Bird.season).distinct().filter(Bird.season.isnot(None)).all()
        rarities = db.session.query(Bird.rarity_level).distinct().filter(Bird.rarity_level.isnot(None)).all()
        conservation_statuses = db.session.query(Bird.conservation_status).distinct().filter(Bird.conservation_status.isnot(None)).all()

        return jsonify({
            'success': True,
            'filters': {
                'regions': [r[0] for r in regions],
                'seasons': [s[0] for s in seasons],
                'rarities': [r[0] for r in rarities],
                'conservation_statuses': [c[0] for c in conservation_statuses]
            }
        }), 200

    except Exception as e:
        print(f"[ERROR] Get filter options failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Lấy bộ lọc thất bại'}), 500
