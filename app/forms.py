"""
AIResumeForge Forms
Flask-WTF forms with validation for authentication and data input
"""

from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed, FileRequired
from wtforms import StringField, PasswordField, BooleanField, TextAreaField, SelectField, SubmitField
from wtforms.validators import DataRequired, Email, EqualTo, Length, ValidationError, Optional, URL
from app.models import User

class RegistrationForm(FlaskForm):
    """User registration form with validation."""
    
    username = StringField('Username', validators=[
        DataRequired(),
        Length(min=3, max=80, message='Username must be between 3 and 80 characters')
    ])
    
    email = StringField('Email', validators=[
        DataRequired(),
        Email(message='Invalid email address')
    ])
    
    password = PasswordField('Password', validators=[
        DataRequired(),
        Length(min=8, message='Password must be at least 8 characters long')
    ])
    
    confirm_password = PasswordField('Confirm Password', validators=[
        DataRequired(),
        EqualTo('password', message='Passwords must match')
    ])
    
    full_name = StringField('Full Name', validators=[
        Optional(),
        Length(max=150)
    ])
    
    submit = SubmitField('Register')
    
    def validate_username(self, username):
        """Check if username already exists."""
        user = User.query.filter_by(username=username.data).first()
        if user:
            raise ValidationError('Username already taken. Please choose a different one.')
    
    def validate_email(self, email):
        """Check if email already exists."""
        user = User.query.filter_by(email=email.data).first()
        if user:
            raise ValidationError('Email already registered. Please use a different one.')

class LoginForm(FlaskForm):
    """User login form."""
    
    username = StringField('Username or Email', validators=[
        DataRequired()
    ])
    
    password = PasswordField('Password', validators=[
        DataRequired()
    ])
    
    remember_me = BooleanField('Remember Me')
    submit = SubmitField('Login')

class ProfileUpdateForm(FlaskForm):
    """User profile update form."""
    
    full_name = StringField('Full Name', validators=[
        Optional(),
        Length(max=150)
    ])
    
    email = StringField('Email', validators=[
        DataRequired(),
        Email(message='Invalid email address')
    ])
    
    phone = StringField('Phone Number', validators=[
        Optional(),
        Length(max=20)
    ])
    
    linkedin = StringField('LinkedIn Profile', validators=[
        Optional(),
        URL(message='Invalid URL'),
        Length(max=200)
    ])
    
    github = StringField('GitHub Profile', validators=[
        Optional(),
        URL(message='Invalid URL'),
        Length(max=200)
    ])
    
    portfolio = StringField('Portfolio Website', validators=[
        Optional(),
        URL(message='Invalid URL'),
        Length(max=200)
    ])
    
    theme_preference = SelectField('Theme Preference', choices=[
        ('dark', 'Dark'),
        ('light', 'Light')
    ])
    
    submit = SubmitField('Update Profile')

class ChangePasswordForm(FlaskForm):
    """Password change form."""
    
    current_password = PasswordField('Current Password', validators=[
        DataRequired()
    ])
    
    new_password = PasswordField('New Password', validators=[
        DataRequired(),
        Length(min=8, message='Password must be at least 8 characters long')
    ])
    
    confirm_new_password = PasswordField('Confirm New Password', validators=[
        DataRequired(),
        EqualTo('new_password', message='Passwords must match')
    ])
    
    submit = SubmitField('Change Password')

class ResumeUploadForm(FlaskForm):
    """Resume upload form with file validation."""
    
    resume_file = FileField('Upload Resume', validators=[
        FileRequired(message='Please select a file'),
        FileAllowed(['pdf', 'docx'], 'Only PDF and DOCX files are allowed')
    ])
    
    title = StringField('Resume Title', validators=[
        Optional(),
        Length(max=200)
    ])
    
    description = TextAreaField('Description', validators=[
        Optional()
    ])
    
    is_primary = BooleanField('Set as Primary Resume')
    submit = SubmitField('Upload Resume')

class JobDescriptionForm(FlaskForm):
    """Job description input form for analysis."""
    
    job_title = StringField('Job Title', validators=[
        DataRequired(),
        Length(max=200)
    ])
    
    company_name = StringField('Company Name', validators=[
        Optional(),
        Length(max=200)
    ])
    
    job_description = TextAreaField('Job Description', validators=[
        DataRequired(),
        Length(min=50, message='Job description must be at least 50 characters')
    ])
    
    submit = SubmitField('Analyze Resume')

class CoverLetterGenerationForm(FlaskForm):
    """Form for generating cover letters."""
    
    job_title = StringField('Job Title', validators=[
        DataRequired(),
        Length(max=200)
    ])
    
    company_name = StringField('Company Name', validators=[
        DataRequired(),
        Length(max=200)
    ])
    
    job_description = TextAreaField('Job Description', validators=[
        DataRequired()
    ])
    
    tone = SelectField('Tone', choices=[
        ('professional', 'Professional'),
        ('friendly', 'Friendly'),
        ('formal', 'Formal'),
        ('enthusiastic', 'Enthusiastic')
    ], default='professional')
    
    additional_info = TextAreaField('Additional Information', validators=[
        Optional()
    ], description='Any specific points you want to highlight')
    
    submit = SubmitField('Generate Cover Letter')

class ResumeTailoringForm(FlaskForm):
    """Form for resume tailoring."""
    
    job_title = StringField('Job Title', validators=[
        DataRequired(),
        Length(max=200)
    ])
    
    company_name = StringField('Company Name', validators=[
        Optional(),
        Length(max=200)
    ])
    
    job_description = TextAreaField('Job Description', validators=[
        DataRequired()
    ])
    
    focus_areas = TextAreaField('Focus Areas', validators=[
        Optional()
    ], description='Specific skills or experiences to emphasize')
    
    submit = SubmitField('Tailor Resume')
