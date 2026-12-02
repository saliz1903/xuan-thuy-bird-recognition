from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

# ==========================================
# USER MODELS
# ==========================================
class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=True)  # Nullable for OAuth users
    role = db.Column(db.String(20), default='user')  # 'user' or 'admin'
    oauth_provider = db.Column(db.String(20), nullable=True)  # 'gmail', 'facebook', or None
    is_verified = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    recognition_results = db.relationship('RecognitionResult', backref='user', lazy=True, cascade='all, delete-orphan')
    reports = db.relationship('MisidentificationReport', backref='user', lazy=True, cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'role': self.role,
            'oauth_provider': self.oauth_provider,
            'is_verified': self.is_verified,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

    def __repr__(self):
        return f'<User {self.username}>'


# ==========================================
# BIRD MODELS
# ==========================================
class Bird(db.Model):
    __tablename__ = 'birds'
    id = db.Column(db.Integer, primary_key=True)
    name_vi = db.Column(db.String(200), nullable=False)
    name_en = db.Column(db.String(200), nullable=False)
    name_sci = db.Column(db.String(200), unique=True, nullable=False)  # Scientific name
    description = db.Column(db.Text, nullable=True)
    characteristics = db.Column(db.Text, nullable=True)  # Đặc điểm
    region = db.Column(db.String(200), nullable=True)  # Vùng phân bố
    season = db.Column(db.String(100), nullable=True)  # Mùa xuất hiện
    rarity_level = db.Column(db.String(50), nullable=True)  # Độ hiếm (common, rare, endangered)
    conservation_status = db.Column(db.String(50), nullable=True)  # Tình trạng bảo tồn (LC, NT, VU, EN, CR)
    image = db.Column(db.String(500), nullable=True)
    ready_for_recognition = db.Column(db.Boolean, default=False)  # Đã có đủ ảnh training
    training_images_count = db.Column(db.Integer, default=0)  # Số ảnh training hiện có
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    recognition_results = db.relationship('RecognitionResult', backref='bird', lazy=True)

    def to_dict(self):
        return {
            'id': self.id,
            'name_vi': self.name_vi,
            'name_en': self.name_en,
            'name_sci': self.name_sci,
            'description': self.description,
            'characteristics': self.characteristics,
            'region': self.region,
            'season': self.season,
            'rarity_level': self.rarity_level,
            'conservation_status': self.conservation_status,
            'image': self.image,
            'ready_for_recognition': self.ready_for_recognition,
            'training_images_count': self.training_images_count,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

    def __repr__(self):
        return f'<Bird {self.name_vi} ({self.name_sci})>'


# ==========================================
# NEWS & ACTIVITIES MODELS
# ==========================================
class News(db.Model):
    __tablename__ = 'news'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(500), nullable=False)
    content = db.Column(db.Text, nullable=False)
    image = db.Column(db.String(500), nullable=True)
    author_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'content': self.content,
            'image': self.image,
            'author_id': self.author_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

    def __repr__(self):
        return f'<News {self.title}>'


# ==========================================
# AI MODEL MODELS
# ==========================================
class AIModel(db.Model):
    __tablename__ = 'ai_models'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    version = db.Column(db.String(50), nullable=False)
    accuracy = db.Column(db.Float, nullable=True)
    description = db.Column(db.Text, nullable=True)
    file_path = db.Column(db.String(500), nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    recognition_results = db.relationship('RecognitionResult', backref='model', lazy=True)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'version': self.version,
            'accuracy': self.accuracy,
            'description': self.description,
            'file_path': self.file_path,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

    def __repr__(self):
        return f'<AIModel {self.name} v{self.version}>'


# ==========================================
# RECOGNITION & REPORT MODELS
# ==========================================
class RecognitionResult(db.Model):
    __tablename__ = 'recognition_results'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    image_path = db.Column(db.String(500), nullable=False)
    bird_id = db.Column(db.Integer, db.ForeignKey('birds.id'), nullable=True)
    confidence = db.Column(db.Float, nullable=True)  # Độ tin cậy (0-1)
    model_id = db.Column(db.Integer, db.ForeignKey('ai_models.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    reports = db.relationship('MisidentificationReport', backref='result', lazy=True, cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'image_path': self.image_path,
            'bird_id': self.bird_id,
            'bird': self.bird.to_dict() if self.bird else None,
            'confidence': self.confidence,
            'model_id': self.model_id,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

    def __repr__(self):
        return f'<RecognitionResult {self.id}>'


class MisidentificationReport(db.Model):
    __tablename__ = 'misidentification_reports'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    result_id = db.Column(db.Integer, db.ForeignKey('recognition_results.id'), nullable=False)
    report_content = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), default='pending')  # 'pending', 'resolved', 'rejected'
    admin_note = db.Column(db.Text, nullable=True)
    user_seen = db.Column(db.Boolean, default=False)
    user_seen_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'result_id': self.result_id,
            'report_content': self.report_content,
            'status': self.status,
            'admin_note': self.admin_note,
            'user_seen': bool(self.user_seen),
            'user_seen_at': self.user_seen_at.isoformat() if self.user_seen_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

    def __repr__(self):
        return f'<MisidentificationReport {self.id}>'


class RecognitionBookmark(db.Model):
    __tablename__ = 'recognition_bookmarks'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    result_id = db.Column(db.Integer, db.ForeignKey('recognition_results.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    __table_args__ = (
        db.UniqueConstraint('user_id', 'result_id', name='uq_recognition_bookmark_user_result'),
    )

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'result_id': self.result_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }

    def __repr__(self):
        return f'<RecognitionBookmark u={self.user_id} r={self.result_id}>'


# ==========================================
# FEEDBACK MODELS
# ==========================================
class UserFeedback(db.Model):
    __tablename__ = 'user_feedback'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    email = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), default='pending')  # 'pending', 'resolved'
    admin_note = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'message': self.message,
            'status': self.status,
            'admin_note': self.admin_note,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

    def __repr__(self):
        return f'<UserFeedback {self.id} from {self.name}>'


# ==========================================
# ACTIVITY MODELS
# ==========================================
class Activity(db.Model):
    __tablename__ = 'activities'
    __table_args__ = {'extend_existing': True}
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    category = db.Column(db.String(100), nullable=False)  # 'research', 'conservation', 'environment', 'tourism'
    description = db.Column(db.Text, nullable=False)
    image = db.Column(db.String(500), nullable=True)
    icon = db.Column(db.String(50), nullable=True)  # Icon emoji or class
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'category': self.category,
            'description': self.description,
            'image': self.image,
            'icon': self.icon,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

    def __repr__(self):
        return f'<Activity {self.title}>'


# ==========================================
# STATISTICS MODELS
# ==========================================
class StatisticsReport(db.Model):
    __tablename__ = 'statistics_reports'
    id = db.Column(db.Integer, primary_key=True)
    report_type = db.Column(db.String(100), nullable=False)  # 'species_count', 'individual_count', etc.
    data = db.Column(db.Text, nullable=True)  # JSON data
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'report_type': self.report_type,
            'data': self.data,
            'created_by': self.created_by,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

    def __repr__(self):
        return f'<StatisticsReport {self.report_type}>'
