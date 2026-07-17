from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

class User(db.Model, UserMixin):
    """User model for authentication and profile management."""
    
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    
    # Profile Information
    first_name = db.Column(db.String(50))
    last_name = db.Column(db.String(50))
    phone = db.Column(db.String(20))
    company = db.Column(db.String(100))
    job_title = db.Column(db.String(100))
    
    # Account Management
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime)
    
    # Relationships
    analyses = db.relationship('ResumeAnalysis', backref='user', lazy=True, cascade='all, delete-orphan')
    
    def __init__(self, username, email, password):
        self.username = username
        self.email = email
        self.set_password(password)
    
    def set_password(self, password):
        """Hash and set the user's password."""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Check if the provided password matches the user's password."""
        return check_password_hash(self.password_hash, password)
    
    def get_full_name(self):
        """Get the user's full name."""
        if self.first_name and self.last_name:
            return f"{self.first_name} {self.last_name}"
        elif self.first_name:
            return self.first_name
        else:
            return self.username
    
    def update_last_login(self):
        """Update the last login timestamp."""
        self.last_login = datetime.utcnow()
        db.session.commit()
    
    def to_dict(self):
        """Convert user object to dictionary."""
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'first_name': self.first_name,
            'last_name': self.last_name,
            'full_name': self.get_full_name(),
            'company': self.company,
            'job_title': self.job_title,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'last_login': self.last_login.isoformat() if self.last_login else None
        }
    
    def __repr__(self):
        return f'<User {self.username}>'

class ResumeAnalysis(db.Model):
    """Model to store resume analysis results."""
    
    __tablename__ = 'resume_analyses'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    # Analysis Data
    filename = db.Column(db.String(255), nullable=False)
    job_description = db.Column(db.Text, nullable=False)
    extracted_text = db.Column(db.Text, nullable=False)
    
    # Analysis Results (JSON stored as text)
    summary = db.Column(db.Text)
    strengths = db.Column(db.Text)  # JSON array as string
    improvements = db.Column(db.Text)  # JSON array as string
    match_score = db.Column(db.Float)  # Overall match score (0-100)
    
    # Metadata
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    analysis_duration = db.Column(db.Float)  # Time taken for analysis in seconds
    
    def __init__(self, user_id, filename, job_description, extracted_text):
        self.user_id = user_id
        self.filename = filename
        self.job_description = job_description
        self.extracted_text = extracted_text
    
    def set_analysis_results(self, analysis_result, duration=None):
        """Set the analysis results from the AI response."""
        import json
        
        self.summary = analysis_result.get('Summary', '')
        self.strengths = json.dumps(analysis_result.get('Strengths', []))
        self.improvements = json.dumps(analysis_result.get('Improvements', []))
        self.match_score = analysis_result.get('MatchScore', 0)
        
        if duration:
            self.analysis_duration = duration
    
    def get_strengths_list(self):
        """Get strengths as a Python list."""
        import json
        try:
            return json.loads(self.strengths) if self.strengths else []
        except (json.JSONDecodeError, TypeError):
            return []
    
    def get_improvements_list(self):
        """Get improvements as a Python list."""
        import json
        try:
            return json.loads(self.improvements) if self.improvements else []
        except (json.JSONDecodeError, TypeError):
            return []
    
    def to_dict(self):
        """Convert analysis object to dictionary."""
        return {
            'id': self.id,
            'filename': self.filename,
            'job_description': self.job_description[:200] + '...' if len(self.job_description) > 200 else self.job_description,
            'summary': self.summary,
            'strengths': self.get_strengths_list(),
            'improvements': self.get_improvements_list(),
            'match_score': self.match_score,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'analysis_duration': self.analysis_duration
        }
    
    def __repr__(self):
        return f'<ResumeAnalysis {self.id} - {self.filename}>'

class UserSession(db.Model):
    """Model to track user sessions."""
    
    __tablename__ = 'user_sessions'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    session_token = db.Column(db.String(255), unique=True, nullable=False)
    ip_address = db.Column(db.String(45))  # IPv6 compatible
    user_agent = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_activity = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    
    # Relationship
    user = db.relationship('User', backref='sessions')
    
    def update_activity(self):
        """Update the last activity timestamp."""
        self.last_activity = datetime.utcnow()
        db.session.commit()
    
    def deactivate(self):
        """Deactivate the session."""
        self.is_active = False
        db.session.commit()
    
    def __repr__(self):
        return f'<UserSession {self.id} - User {self.user_id}>'

# Database initialization function
def init_db(app):
    """Initialize the database with the Flask app."""
    db.init_app(app)
    
    with app.app_context():
        # Create all tables
        db.create_all()
        
        # Create default admin user if it doesn't exist
        if not User.query.filter_by(username='admin').first():
            admin_user = User(
                username='admin',
                email='admin@resumeanalyzer.com',
                password='admin123'
            )
            admin_user.first_name = 'Admin'
            admin_user.last_name = 'User'
            admin_user.company = 'Resume Analyzer'
            admin_user.job_title = 'Administrator'
            
            db.session.add(admin_user)
            db.session.commit()
            print("Default admin user created - Username: admin, Password: admin123")
