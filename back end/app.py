from flask import Flask, render_template, request, jsonify, session, send_from_directory
import requests
from auth.auth import auth_bp
from crud.api import crud_bp
from models import db
import os
import logging
from datetime import timedelta

# Import all service blueprints
from services.bird_service import bird_service
from services.recognition_service import recognition_service
from services.statistics_service import statistics_service
from services.feedback_service import feedback_service

# Get the parent directory of the backend folder
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE_DIR = os.path.join(BASE_DIR, 'front end', 'templates')
STATIC_DIR = os.path.join(BASE_DIR, 'front end', 'static')

app = Flask(__name__, template_folder=TEMPLATE_DIR, static_folder=STATIC_DIR, static_url_path='/static')
app.secret_key = os.environ.get('FLASK_SECRET_KEY', 'dev-secret-key-change-in-production')

# Database configuration
# Use absolute path to instance/database.db in back end folder
BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE_PATH = os.path.join(BACKEND_DIR, 'instance', 'database.db')
app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{DATABASE_PATH}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
print(f"[INFO] Database path: {DATABASE_PATH}")
db.init_app(app)

# Cấu hình session cookie để đảm bảo session được giữ đúng
app.config.update(
    SESSION_COOKIE_SAMESITE='Lax',
    SESSION_COOKIE_SECURE=False,
    PERMANENT_SESSION_LIFETIME=timedelta(hours=2)
)

# Register all blueprints
app.register_blueprint(auth_bp, url_prefix='/auth')
app.register_blueprint(crud_bp)  # Admin CRUD API
app.register_blueprint(bird_service)  # Bird search & filter API
app.register_blueprint(recognition_service)  # AI recognition API
app.register_blueprint(statistics_service)  # Statistics API
app.register_blueprint(feedback_service)  # Feedback/Contact API


@app.route('/uploads/<path:filename>')
def serve_uploads(filename):
    uploads_dir = os.path.join(BASE_DIR, 'uploads')
    return send_from_directory(uploads_dir, filename)

@app.route('/')
def home():
    try:
        from sqlalchemy import func
        from models import News, Activity, Bird, User, RecognitionResult

        home_news = News.query.order_by(News.created_at.desc()).limit(3).all()
        home_activities = Activity.query.order_by(Activity.created_at.desc()).limit(3).all()

        total_uploads_all = RecognitionResult.query.count()
        recognized_all = RecognitionResult.query.filter(
            RecognitionResult.bird_id.isnot(None),
            RecognitionResult.confidence.isnot(None),
            RecognitionResult.confidence >= 0.50,
        ).count()

        accuracy_percent = 0.0
        if total_uploads_all:
            accuracy_percent = round((recognized_all / total_uploads_all) * 100.0, 1)

        ready_species_count = Bird.query.filter(Bird.ready_for_recognition.is_(True)).count()

        home_stats = {
            # Number of species ready for recognition (has enough training images)
            'species_count': ready_species_count,
            'photos_uploaded': total_uploads_all,
            'accuracy_percent': accuracy_percent,
            'user_count': User.query.filter(User.role == 'user').count(),
        }

        return render_template(
            'index.html',
            home_news=home_news,
            home_activities=home_activities,
            home_stats=home_stats,
        )
    except Exception as e:
        print(f"[ERROR] Home load failed: {str(e)}")
        return render_template('index.html', home_news=[], home_activities=[], home_stats=None)

from flask import request

EXTERNAL_API_BASE = "https://vuonquocgiaxuanthuy.org.vn/api"

def fetch_external_content(endpoint):
    try:
        response = requests.get(f"{EXTERNAL_API_BASE}/{endpoint}")
        logging.debug(f"Fetching API content from {EXTERNAL_API_BASE}/{endpoint}, status: {response.status_code}")
        if response.status_code == 200:
            json_data = response.json()
            logging.debug(f"API content fetched: {json_data}")
            return json_data
        else:
            logging.error(f"Failed to load content from {endpoint}: Status code {response.status_code}")
            return {"error": f"Failed to load content from {endpoint}, status code {response.status_code}"}
    except Exception as e:
        logging.error(f"Exception during fetching content from {endpoint}: {str(e)}")
        return {"error": str(e)}

@app.route('/gioithieu')
def gioithieu():
    content = fetch_external_content('gioithieu')
    return render_template('gioithieu.html', content=content)

@app.route('/tintuc')
def tintuc():
    from models import News
    # Get all news articles (newest first)
    news_list = News.query.order_by(News.created_at.desc()).all()
    return render_template('tintuc.html', news_list=news_list)

@app.route('/tintuc/<int:news_id>')
def tintuc_detail(news_id):
    from models import News
    news = News.query.get_or_404(news_id)
    return render_template('tintuc_detail.html', news=news)

@app.route('/hoatdong')
def hoatdong():
    from models import Activity
    # Get all activities grouped by category
    activities = {
        'research': Activity.query.filter_by(category='research').all(),
        'conservation': Activity.query.filter_by(category='conservation').all(),
        'environment': Activity.query.filter_by(category='environment').all(),
        'tourism': Activity.query.filter_by(category='tourism').all()
    }
    return render_template('hoatdong.html', activities=activities)

@app.route('/tracuu')
def tracuu():
    content = fetch_external_content('tracuu')
    return render_template('tracuu.html', content=content)

@app.route('/nhandien')
def nhandien():
    return render_template('nhandien.html')

@app.route('/thongke')
def thongke():
    # NOTE: Previously this route fetched an external API for overview stats.
    # If the remote response isn't valid JSON it surfaces as
    # "Expecting value: line ..." on the page. We compute overview locally
    # from our DB to keep the stats page stable.
    content = None

    try:
        from sqlalchemy import func
        from models import Bird, User, RecognitionResult

        total_uploads_all = RecognitionResult.query.count()
        recognized_all = RecognitionResult.query.filter(
            RecognitionResult.bird_id.isnot(None),
            RecognitionResult.confidence.isnot(None),
            RecognitionResult.confidence >= 0.50,
        ).count()

        ready_species_count = Bird.query.filter(Bird.ready_for_recognition.is_(True)).count()

        accuracy = "N/A"
        if total_uploads_all:
            accuracy = f"{round((recognized_all / total_uploads_all) * 100.0, 1)}%"

        content = {
            # Keep keys aligned with existing template
            # Match the label "Loài sẵn sàng nhận diện"
            'species_count': int(ready_species_count),
            'photos_uploaded': total_uploads_all,
            'accuracy': accuracy,
            'user_count': User.query.filter(User.role == 'user').count(),
        }
    except Exception as e:
        print(f"[WARN] Failed to compute overview stats for /thongke: {str(e)}")
        content = {'error': 'Không tải được dữ liệu tổng quan'}

    user_stats = None
    if session.get('role') == 'user' and session.get('user_id'):
        try:
            from datetime import datetime
            from sqlalchemy import func
            from models import RecognitionResult, RecognitionBookmark, MisidentificationReport, Bird

            user_id = int(session.get('user_id'))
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

            top_species_rows = db.session.query(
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
             .limit(5)\
             .all()

            user_stats = {
                'total_uploads': total_uploads,
                'recognized_count': recognized_count,
                'low_confidence_count': low_confidence_count,
                'unrecognized_count': unrecognized_count,
                'distinct_species_recognized': int(distinct_species_recognized),
                'saved_count': saved_count,
                'reports_count': reports_count,
                'last_7_days_uploads': last_7_days_uploads,
                'recognized_rate_percent': recognized_rate_percent,
                'top_species': [
                    {
                        'bird_id': r.id,
                        'name_vi': r.name_vi,
                        'name_en': r.name_en,
                        'name_sci': r.name_sci,
                        'recognition_count': r.count,
                    }
                    for r in top_species_rows
                ],
            }
        except Exception as e:
            print(f"[WARN] Failed to compute user stats for /thongke: {str(e)}")
            user_stats = None

    return render_template('thongke.html', content=content, user_stats=user_stats)

# Debug route to test external API response directly
@app.route('/test_api/<endpoint>')
def test_api(endpoint):
    content = fetch_external_content(endpoint)
    return jsonify(content)

from flask import session, redirect, url_for

from flask import session

@app.route('/admin')
def admin():
    print(f"[DEBUG] Accessing /admin, current session data: {dict(session)}")  # Debug print to check session content
    if session.get('role') == 'admin' or session.get('user') == 'admin':
        return render_template('admin.html')
    return redirect(url_for('home', auth='login', next='/admin'))

if __name__ == '__main__':
    # Create tables if they don't exist
    with app.app_context():
        db.create_all()
        print("[INFO] Database tables created/verified")

        # Lightweight SQLite migration for user notifications on misidentification reports
        try:
            import sqlite3

            conn = sqlite3.connect(DATABASE_PATH)
            cur = conn.cursor()
            cur.execute("PRAGMA table_info(misidentification_reports)")
            cols = [c[1] for c in cur.fetchall()]

            if 'user_seen' not in cols:
                cur.execute(
                    "ALTER TABLE misidentification_reports ADD COLUMN user_seen BOOLEAN DEFAULT 0"
                )
                print("[INFO] Migrated: added misidentification_reports.user_seen")
            if 'user_seen_at' not in cols:
                cur.execute(
                    "ALTER TABLE misidentification_reports ADD COLUMN user_seen_at DATETIME"
                )
                print("[INFO] Migrated: added misidentification_reports.user_seen_at")

            conn.commit()
        except Exception as e:
            print(f"[WARN] SQLite migration for misidentification_reports skipped/failed: {e}")
        finally:
            try:
                conn.close()  # type: ignore[name-defined]
            except Exception:
                pass
    
    # Run on all network interfaces (0.0.0.0) to allow access from other devices
    print("[INFO] Server starting...")
    print("[INFO] Access from this computer: http://localhost:5000")
    print("[INFO] Access from other devices: http://<YOUR_IP>:5000")
    print("[INFO] To find your IP: Run 'ipconfig' in terminal and look for IPv4 Address")
    app.run(host='0.0.0.0', port=5000, debug=True)
