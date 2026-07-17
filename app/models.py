"""
AIResumeForge Database Models
SQLAlchemy models for User, Resume, Analysis, and related entities
Production-grade with relationships, timestamps, and proper indexing
"""

from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app import db

class User(UserMixin, db.Model):
    """User model for authentication and profile management."""
    
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    
    # Profile information
    full_name = db.Column(db.String(150))
    phone = db.Column(db.String(20))
    linkedin = db.Column(db.String(200))
    github = db.Column(db.String(200))
    portfolio = db.Column(db.String(200))
    
    # Preferences
    theme_preference = db.Column(db.String(10), default='dark')  # 'dark' or 'light'
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_login = db.Column(db.DateTime)
    
    # Relationships
    resumes = db.relationship('Resume', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    analyses = db.relationship('Analysis', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    cover_letters = db.relationship('CoverLetter', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    
    def set_password(self, password):
        """Hash and set user password."""
        self.password_hash = generate_password_hash(password, method='pbkdf2:sha256')
    
    def check_password(self, password):
        """Verify password against hash."""
        return check_password_hash(self.password_hash, password)
    
    def __repr__(self):
        return f'<User {self.username}>'

class Resume(db.Model):
    """Resume model for storing uploaded and parsed resume data."""
    
    __tablename__ = 'resumes'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    
    # File information
    filename = db.Column(db.String(255), nullable=False)
    original_filename = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(500), nullable=False)
    file_type = db.Column(db.String(10), nullable=False)  # 'pdf' or 'docx'
    file_size = db.Column(db.Integer)  # Size in bytes
    
    # Parsed content
    raw_text = db.Column(db.Text)
    parsed_data = db.Column(db.JSON)  # Store structured data (name, email, phone, skills, etc.)
    
    # Metadata
    title = db.Column(db.String(200))  # User-given title for the resume
    description = db.Column(db.Text)
    is_primary = db.Column(db.Boolean, default=False)  # Primary/active resume
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    analyses = db.relationship('Analysis', backref='resume', lazy='dynamic', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Resume {self.original_filename}>'

class Analysis(db.Model):
    """Analysis model for storing resume analysis results."""
    
    __tablename__ = 'analyses'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    resume_id = db.Column(db.Integer, db.ForeignKey('resumes.id'), nullable=False, index=True)
    
    # Job description
    job_title = db.Column(db.String(200))
    company_name = db.Column(db.String(200))
    job_description = db.Column(db.Text)
    
    # ATS Scoring
    ats_score = db.Column(db.Float)  # Overall score (0-100)
    keyword_score = db.Column(db.Float)  # Keyword match score
    semantic_score = db.Column(db.Float)  # Semantic similarity score
    structure_score = db.Column(db.Float)  # Resume structure score
    skills_score = db.Column(db.Float)  # Skills match score
    
    # Analysis results (stored as JSON for flexibility)
    matched_keywords = db.Column(db.JSON)  # List of matched keywords
    missing_keywords = db.Column(db.JSON)  # List of missing keywords
    skill_gaps = db.Column(db.JSON)  # Identified skill gaps
    recommendations = db.Column(db.JSON)  # AI-generated recommendations
    
    # Detailed analysis
    strengths = db.Column(db.JSON)  # List of strengths
    weaknesses = db.Column(db.JSON)  # List of weaknesses
    improvement_suggestions = db.Column(db.JSON)  # Specific improvement suggestions
    
    # Skill distribution (for charts)
    skills_data = db.Column(db.JSON)  # Categorized skills with counts
    
    # Career insights
    recommended_roles = db.Column(db.JSON)  # AI-suggested job roles
    career_paths = db.Column(db.JSON)  # Suggested career progression
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False, index=True)
    
    def __repr__(self):
        return f'<Analysis {self.id} - Score: {self.ats_score}>'

class CoverLetter(db.Model):
    """Cover letter model for storing AI-generated cover letters."""
    
    __tablename__ = 'cover_letters'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    resume_id = db.Column(db.Integer, db.ForeignKey('resumes.id'), index=True)
    
    # Job information
    job_title = db.Column(db.String(200))
    company_name = db.Column(db.String(200))
    job_description = db.Column(db.Text)
    
    # Generated content
    content = db.Column(db.Text, nullable=False)
    tone = db.Column(db.String(50), default='professional')  # professional, friendly, formal
    
    # Metadata
    title = db.Column(db.String(200))  # User-given title
    is_favorite = db.Column(db.Boolean, default=False)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<CoverLetter {self.id} - {self.job_title}>'

class TailoredResume(db.Model):
    """Store AI-tailored/optimized resume versions."""
    
    __tablename__ = 'tailored_resumes'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    original_resume_id = db.Column(db.Integer, db.ForeignKey('resumes.id'), nullable=False)
    analysis_id = db.Column(db.Integer, db.ForeignKey('analyses.id'))
    
    # Job targeting
    job_title = db.Column(db.String(200))
    company_name = db.Column(db.String(200))
    
    # Tailored content
    tailored_content = db.Column(db.JSON)  # Section-wise tailored content
    optimized_text = db.Column(db.Text)  # Full optimized text
    
    # File if exported
    file_path = db.Column(db.String(500))
    
    # Metadata
    title = db.Column(db.String(200))
    improvements_made = db.Column(db.JSON)  # List of improvements
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    original_resume = db.relationship('Resume', foreign_keys=[original_resume_id])
    
    def __repr__(self):
        return f'<TailoredResume {self.id} - {self.job_title}>'
