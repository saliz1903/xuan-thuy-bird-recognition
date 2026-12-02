from flask import Blueprint, jsonify, request, session, redirect, url_for, render_template
from werkzeug.security import generate_password_hash, check_password_hash
from models import db, User, StatisticsReport
import re
import secrets
import string
import json
from datetime import datetime

auth_bp = Blueprint('auth_bp', __name__)

import os
ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "admin@gmail.com")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "123456")

# ==========================================
# HELPER FUNCTIONS
# ==========================================
def validate_email(email):
    """Validate email format"""
    pattern = r'^[\w\.-]+@[\w\.-]+\.\w+$'
    return re.match(pattern, email) is not None

def generate_verification_code():
    """Generate 6-digit verification code"""
    return ''.join(secrets.choice(string.digits) for _ in range(6))

def send_verification_email(email, code):
    """
    Send verification email (placeholder - implement with SMTP later)
    For now, just print the code
    """
    print(f"[EMAIL] Verification code for {email}: {code}")
    # TODO: Implement actual email sending with SMTP
    return True


def _ensure_user_default_records(user_id: int):
    """Create default per-user rows that should exist on registration.

    NOTE: We intentionally DO NOT create dummy RecognitionResult/MisidentificationReport rows
    because those are event-based and would skew statistics.
    """
    existing = StatisticsReport.query.filter_by(created_by=user_id, report_type='user_defaults').first()
    if existing:
        return

    defaults = {
        'created_at': datetime.utcnow().isoformat(),
        'recognition_results': {'count': 0},
        'misidentification_reports': {'count': 0},
        'recognition_bookmarks': {'count': 0},
    }
    db.session.add(
        StatisticsReport(
            report_type='user_defaults',
            data=json.dumps(defaults, ensure_ascii=False),
            created_by=user_id,
        )
    )

# ==========================================
# REGISTER ENDPOINTS
# ==========================================
@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    """
    User registration with email/password
    Request body: { "username": "...", "email": "...", "password": "..." }
    """
    try:
        if request.method == 'GET':
            return render_template('register.html')

        wants_json = request.is_json
        data = request.get_json() if wants_json else request.form
        next_url = (data.get('next') or '').strip()

        def _is_safe_next(value: str) -> bool:
            if not value:
                return False
            from urllib.parse import urlparse
            parsed = urlparse(value)
            if parsed.scheme or parsed.netloc:
                return False
            return parsed.path.startswith('/') and not parsed.path.startswith('//')

        def _redirect_next_with_modal(auth: str, **params):
            """Redirect to next_url (if safe) with modal query params, else to home."""
            from urllib.parse import urlparse, parse_qs, urlencode, urlunparse

            if _is_safe_next(next_url):
                parsed = urlparse(next_url)
                qs = parse_qs(parsed.query)
                qs['auth'] = [auth]
                for k, v in params.items():
                    if v is None:
                        continue
                    qs[k] = [str(v)]
                new_query = urlencode(qs, doseq=True)
                return redirect(urlunparse(('', '', parsed.path, parsed.params, new_query, parsed.fragment)))

            return redirect(url_for('home', auth=auth, **{k: v for k, v in params.items() if v is not None}))
        username = (data.get('username') or '').strip()
        email = (data.get('email') or '').strip().lower()
        password = data.get('password', '')
        password_confirm = data.get('password_confirm')

        # Validation
        if not username or not email or not password:
            msg = 'Vui lòng nhập đầy đủ thông tin'
            if wants_json:
                return jsonify({'success': False, 'message': msg}), 400
            if next_url:
                return _redirect_next_with_modal('register', error=msg)
            return render_template('register.html', error=msg), 400

        if len(username) < 3:
            msg = 'Tên đăng nhập phải có ít nhất 3 ký tự'
            if wants_json:
                return jsonify({'success': False, 'message': msg}), 400
            if next_url:
                return _redirect_next_with_modal('register', error=msg)
            return render_template('register.html', error=msg), 400

        if not validate_email(email):
            msg = 'Email không hợp lệ'
            if wants_json:
                return jsonify({'success': False, 'message': msg}), 400
            if next_url:
                return _redirect_next_with_modal('register', error=msg)
            return render_template('register.html', error=msg), 400

        if len(password) < 6:
            msg = 'Mật khẩu phải có ít nhất 6 ký tự'
            if wants_json:
                return jsonify({'success': False, 'message': msg}), 400
            if next_url:
                return _redirect_next_with_modal('register', error=msg)
            return render_template('register.html', error=msg), 400

        if password_confirm is not None and password_confirm != password:
            msg = 'Mật khẩu xác nhận không khớp'
            if wants_json:
                return jsonify({'success': False, 'message': msg}), 400
            if next_url:
                return _redirect_next_with_modal('register', error=msg)
            return render_template('register.html', error=msg), 400

        # Check if email already exists
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            msg = 'Email đã được đăng ký'
            if wants_json:
                return jsonify({'success': False, 'message': msg}), 400
            if next_url:
                return _redirect_next_with_modal('register', error=msg)
            return render_template('register.html', error=msg), 400

        # Check if username already exists
        existing_username = User.query.filter_by(username=username).first()
        if existing_username:
            msg = 'Tên đăng nhập đã tồn tại'
            if wants_json:
                return jsonify({'success': False, 'message': msg}), 400
            if next_url:
                return _redirect_next_with_modal('register', error=msg)
            return render_template('register.html', error=msg), 400

        # Create new user
        hashed_password = generate_password_hash(password, method='pbkdf2:sha256')
        new_user = User(
            username=username,
            email=email,
            password=hashed_password,
            role='user',
            is_verified=False
        )

        db.session.add(new_user)
        db.session.flush()  # ensure new_user.id is available

        _ensure_user_default_records(new_user.id)
        db.session.commit()

        # Generate and send verification code (placeholder)
        verification_code = generate_verification_code()
        send_verification_email(email, verification_code)
        # TODO: Store verification code in session or database

        success_msg = 'Đăng ký thành công! Vui lòng kiểm tra email để xác thực tài khoản.'
        if wants_json:
            return jsonify({
                'success': True,
                'message': success_msg,
                'user': new_user.to_dict()
            }), 201

        if next_url:
            return _redirect_next_with_modal('login', registered='1')
        return redirect(url_for('home', auth='login', registered='1'))

    except Exception as e:
        db.session.rollback()
        print(f"[ERROR] Registration failed: {str(e)}")
        msg = 'Đăng ký thất bại. Vui lòng thử lại'
        if request.is_json:
            return jsonify({'success': False, 'message': msg}), 500
        try:
            next_url = (request.form.get('next') or '').strip()
            if next_url:
                from urllib.parse import urlparse, parse_qs, urlencode, urlunparse
                parsed = urlparse(next_url)
                if not parsed.scheme and not parsed.netloc and parsed.path.startswith('/') and not parsed.path.startswith('//'):
                    qs = parse_qs(parsed.query)
                    qs['auth'] = ['register']
                    qs['error'] = [msg]
                    new_query = urlencode(qs, doseq=True)
                    return redirect(urlunparse(('', '', parsed.path, parsed.params, new_query, parsed.fragment)))
        except Exception:
            pass
        return render_template('register.html', error=msg), 500


@auth_bp.route('/register/oauth', methods=['POST'])
def register_oauth():
    """
    OAuth registration (Gmail/Facebook)
    Request body: { "provider": "gmail|facebook", "token": "...", "email": "...", "username": "..." }
    """
    try:
        data = request.get_json()
        provider = data.get('provider', '').lower()
        email = data.get('email', '').strip().lower()
        username = data.get('username', '').strip()
        oauth_token = data.get('token')

        # Validation
        if provider not in ['gmail', 'facebook']:
            return jsonify({'success': False, 'message': 'Provider không hợp lệ'}), 400

        if not email or not validate_email(email):
            return jsonify({'success': False, 'message': 'Email không hợp lệ'}), 400

        # TODO: Verify OAuth token with provider API

        # Check if user already exists
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            return jsonify({'success': False, 'message': 'Email đã được đăng ký'}), 400

        # Create new OAuth user
        if not username:
            username = email.split('@')[0]  # Use email prefix as username

        new_user = User(
            username=username,
            email=email,
            password=None,  # No password for OAuth users
            role='user',
            oauth_provider=provider,
            is_verified=True  # OAuth users are pre-verified
        )

        db.session.add(new_user)
        db.session.flush()
        _ensure_user_default_records(new_user.id)
        db.session.commit()

        # Auto login
        session.permanent = True
        session['user_id'] = new_user.id
        session['username'] = new_user.username
        session['role'] = new_user.role

        return jsonify({
            'success': True,
            'message': 'Đăng ký thành công',
            'user': new_user.to_dict()
        }), 201

    except Exception as e:
        db.session.rollback()
        print(f"[ERROR] OAuth registration failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Đăng ký thất bại'}), 500


# ==========================================
# LOGIN ENDPOINTS
# ==========================================
@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """Email/password login"""
    if request.method == 'GET':
        # No dedicated login page: always use auth modal.
        # Keep backward-compatible query param 'registered=1' for flows that redirect here.
        from urllib.parse import urlparse, parse_qs, urlencode, urlunparse

        registered = '1' if request.args.get('registered') == '1' else None
        next_url = (request.args.get('next') or '').strip()

        def _is_safe_next(value: str) -> bool:
            if not value:
                return False
            parsed = urlparse(value)
            if parsed.scheme or parsed.netloc:
                return False
            return parsed.path.startswith('/') and not parsed.path.startswith('//')

        if _is_safe_next(next_url):
            parsed = urlparse(next_url)
            qs = parse_qs(parsed.query)
            qs['auth'] = ['login']
            if registered:
                qs['registered'] = [registered]
            new_query = urlencode(qs, doseq=True)
            return redirect(urlunparse(('', '', parsed.path, parsed.params, new_query, parsed.fragment)))

        if registered:
            return redirect(url_for('home', auth='login', registered=registered))
        return redirect(url_for('home', auth='login'))

    def _is_safe_next(value: str) -> bool:
        if not value:
            return False
        from urllib.parse import urlparse
        parsed = urlparse(value)
        if parsed.scheme or parsed.netloc:
            return False
        return parsed.path.startswith('/') and not parsed.path.startswith('//')

    def _redirect_back_with_error(message: str, next_value: str | None = None):
        from urllib.parse import urlparse, parse_qs, urlencode, urlunparse

        ref = request.referrer
        try:
            if ref:
                parsed = urlparse(ref)
                qs = parse_qs(parsed.query)
                qs['auth'] = ['login']
                qs['error'] = [message]
                if next_value:
                    qs['next'] = [next_value]
                new_query = urlencode(qs, doseq=True)
                return redirect(urlunparse((parsed.scheme, parsed.netloc, parsed.path, parsed.params, new_query, parsed.fragment)))
        except Exception:
            pass
        if next_value:
            return redirect(url_for('home', auth='login', error=message, next=next_value))
        return redirect(url_for('home', auth='login', error=message))

    try:
        wants_json = request.is_json
        data = request.get_json() if wants_json else request.form
        identifier = (data.get('email') or data.get('username') or '').strip()
        password = data.get('password', '')
        next_url = (data.get('next') or '').strip()

        print(f"[DEBUG] Login attempt with identifier: {identifier}")

        # Check hardcoded admin first
        if identifier.lower() == ADMIN_EMAIL and password == ADMIN_PASSWORD:
            session.permanent = True
            session['user_id'] = 0
            session['username'] = 'admin'
            session['role'] = 'admin'
            session['user'] = 'admin'  # For backward compatibility
            print(f"[DEBUG] Admin logged in")
            if wants_json:
                return jsonify({'success': True, 'message': 'Đăng nhập thành công', 'redirect': '/admin'}), 200
            return redirect(url_for('admin'))

        # Validation
        if not identifier or not password:
            error_msg = 'Vui lòng nhập email và mật khẩu'
            if wants_json:
                return jsonify({'success': False, 'message': error_msg}), 400
            return _redirect_back_with_error(error_msg, next_url or None)

        # Find user
        if '@' in identifier:
            email = identifier.strip().lower()
            user = User.query.filter_by(email=email).first()
        else:
            username = identifier.strip()
            user = User.query.filter_by(username=username).first()
        if not user:
            error_msg = 'Email hoặc mật khẩu không đúng'
            if wants_json:
                return jsonify({'success': False, 'message': error_msg}), 401
            return _redirect_back_with_error(error_msg, next_url or None)

        # Check password
        if not user.password or not check_password_hash(user.password, password):
            error_msg = 'Email hoặc mật khẩu không đúng'
            if wants_json:
                return jsonify({'success': False, 'message': error_msg}), 401
            return _redirect_back_with_error(error_msg, next_url or None)

        # Successful login
        session.permanent = True
        session['user_id'] = user.id
        session['username'] = user.username
        session['role'] = user.role
        if user.role == 'admin':
            session['user'] = 'admin'  # For backward compatibility

        print(f"[DEBUG] User logged in: {user.username}")
        
        if wants_json:
            return jsonify({
                'success': True,
                'message': 'Đăng nhập thành công',
                'user': user.to_dict(),
                'redirect': '/admin' if user.role == 'admin' else (next_url if _is_safe_next(next_url) else '/')
            }), 200

        if user.role == 'admin':
            return redirect(url_for('admin'))
        if _is_safe_next(next_url):
            return redirect(next_url)
        return redirect(url_for('home'))

    except Exception as e:
        print(f"[ERROR] Login failed: {str(e)}")
        error_msg = 'Đăng nhập thất bại'
        if request.is_json:
            return jsonify({'success': False, 'message': error_msg}), 500
        return _redirect_back_with_error(error_msg, (request.form.get('next') or '').strip() or None)


@auth_bp.route('/login/oauth', methods=['POST'])
def login_oauth():
    """
    OAuth login (Gmail/Facebook)
    Request body: { "provider": "gmail|facebook", "token": "...", "email": "..." }
    """
    try:
        data = request.get_json()
        provider = data.get('provider', '').lower()
        email = data.get('email', '').strip().lower()
        oauth_token = data.get('token')

        # Validation
        if provider not in ['gmail', 'facebook']:
            return jsonify({'success': False, 'message': 'Provider không hợp lệ'}), 400

        if not email or not validate_email(email):
            return jsonify({'success': False, 'message': 'Email không hợp lệ'}), 400

        # TODO: Verify OAuth token with provider API

        # Find or create user
        user = User.query.filter_by(email=email).first()
        if not user:
            # Create new user
            username = email.split('@')[0]
            user = User(
                username=username,
                email=email,
                password=None,
                role='user',
                oauth_provider=provider,
                is_verified=True
            )
            db.session.add(user)
            db.session.commit()

        # Login
        session.permanent = True
        session['user_id'] = user.id
        session['username'] = user.username
        session['role'] = user.role

        return jsonify({
            'success': True,
            'message': 'Đăng nhập thành công',
            'user': user.to_dict()
        }), 200

    except Exception as e:
        db.session.rollback()
        print(f"[ERROR] OAuth login failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Đăng nhập thất bại'}), 500


# ==========================================
# LOGOUT ENDPOINT
# ==========================================
@auth_bp.route('/logout', methods=['GET', 'POST'])
def logout():
    """Logout user"""
    session.clear()
    
    if request.method == 'POST' or request.is_json:
        return jsonify({'success': True, 'message': 'Đăng xuất thành công'}), 200
    else:
        return redirect(url_for('home'))


# ==========================================
# EMAIL VERIFICATION
# ==========================================
@auth_bp.route('/verify-email', methods=['POST'])
def verify_email():
    """
    Verify email with code
    Request body: { "email": "...", "code": "..." }
    """
    try:
        data = request.get_json()
        email = data.get('email', '').strip().lower()
        code = data.get('code', '').strip()

        # TODO: Verify code from session/database
        # For now, accept any 6-digit code
        if not code or len(code) != 6:
            return jsonify({'success': False, 'message': 'Mã xác thực không hợp lệ'}), 400

        user = User.query.filter_by(email=email).first()
        if not user:
            return jsonify({'success': False, 'message': 'Người dùng không tồn tại'}), 404

        user.is_verified = True
        db.session.commit()

        return jsonify({'success': True, 'message': 'Xác thực email thành công'}), 200

    except Exception as e:
        db.session.rollback()
        print(f"[ERROR] Email verification failed: {str(e)}")
        return jsonify({'success': False, 'message': 'Xác thực thất bại'}), 500


# ==========================================
# GET CURRENT USER
# ==========================================
@auth_bp.route('/me', methods=['GET'])
def get_current_user():
    """Get current logged in user"""
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'success': False, 'message': 'Chưa đăng nhập'}), 401

    if user_id == 0:  # Admin
        return jsonify({
            'success': True,
            'user': {
                'id': 0,
                'username': 'admin',
                'email': ADMIN_EMAIL,
                'role': 'admin'
            }
        }), 200

    user = User.query.get(user_id)
    if not user:
        session.clear()
        return jsonify({'success': False, 'message': 'Người dùng không tồn tại'}), 404

    return jsonify({'success': True, 'user': user.to_dict()}), 200
