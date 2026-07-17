from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed, FileRequired
from wtforms import StringField, TextAreaField, PasswordField, SubmitField, BooleanField
from wtforms.validators import DataRequired, Email, Length, EqualTo, Optional
from wtforms.widgets import TextArea

class ResumeAnalysisForm(FlaskForm):
    """Form for resume analysis."""
    
    resume_file = FileField(
        'Resume (PDF)',
        validators=[
            FileRequired(message='Please select a resume file'),
            FileAllowed(['pdf'], message='Only PDF files are allowed')
        ]
    )
    
    job_description = TextAreaField(
        'Job Description',
        validators=[
            DataRequired(message='Job description is required'),
            Length(min=50, max=5000, message='Job description must be between 50 and 5000 characters')
        ],
        widget=TextArea(),
        render_kw={
            'rows': 8,
            'placeholder': 'Paste the job description here...',
            'class': 'form-control'
        }
    )
    
    submit = SubmitField('Analyze Resume')

class LoginForm(FlaskForm):
    """User login form."""
    
    username = StringField(
        'Username or Email',
        validators=[
            DataRequired(message='Username or email is required'),
            Length(min=3, max=120, message='Username must be between 3 and 120 characters')
        ],
        render_kw={'placeholder': 'Enter your username or email'}
    )
    
    password = PasswordField(
        'Password',
        validators=[
            DataRequired(message='Password is required')
        ],
        render_kw={'placeholder': 'Enter your password'}
    )
    
    remember_me = BooleanField('Remember Me')
    submit = SubmitField('Sign In')

class RegistrationForm(FlaskForm):
    """User registration form."""
    
    username = StringField(
        'Username',
        validators=[
            DataRequired(message='Username is required'),
            Length(min=3, max=80, message='Username must be between 3 and 80 characters')
        ],
        render_kw={'placeholder': 'Choose a username'}
    )
    
    email = StringField(
        'Email',
        validators=[
            DataRequired(message='Email is required'),
            Email(message='Please enter a valid email address'),
            Length(max=120, message='Email must be less than 120 characters')
        ],
        render_kw={'placeholder': 'Enter your email address'}
    )
    
    first_name = StringField(
        'First Name',
        validators=[
            Optional(),
            Length(max=50, message='First name must be less than 50 characters')
        ],
        render_kw={'placeholder': 'Your first name'}
    )
    
    last_name = StringField(
        'Last Name',
        validators=[
            Optional(),
            Length(max=50, message='Last name must be less than 50 characters')
        ],
        render_kw={'placeholder': 'Your last name'}
    )
    
    password = PasswordField(
        'Password',
        validators=[
            DataRequired(message='Password is required'),
            Length(min=6, message='Password must be at least 6 characters long')
        ],
        render_kw={'placeholder': 'Create a password'}
    )
    
    password_confirm = PasswordField(
        'Confirm Password',
        validators=[
            DataRequired(message='Please confirm your password'),
            EqualTo('password', message='Passwords must match')
        ],
        render_kw={'placeholder': 'Confirm your password'}
    )
    
    submit = SubmitField('Create Account')

class ProfileForm(FlaskForm):
    """User profile update form."""
    
    first_name = StringField(
        'First Name',
        validators=[
            Optional(),
            Length(max=50, message='First name must be less than 50 characters')
        ]
    )
    
    last_name = StringField(
        'Last Name',
        validators=[
            Optional(),
            Length(max=50, message='Last name must be less than 50 characters')
        ]
    )
    
    email = StringField(
        'Email',
        validators=[
            DataRequired(message='Email is required'),
            Email(message='Please enter a valid email address'),
            Length(max=120, message='Email must be less than 120 characters')
        ]
    )
    
    phone = StringField(
        'Phone Number',
        validators=[
            Optional(),
            Length(max=20, message='Phone number must be less than 20 characters')
        ]
    )
    
    company = StringField(
        'Company',
        validators=[
            Optional(),
            Length(max=100, message='Company name must be less than 100 characters')
        ]
    )
    
    job_title = StringField(
        'Job Title',
        validators=[
            Optional(),
            Length(max=100, message='Job title must be less than 100 characters')
        ]
    )
    
    submit = SubmitField('Update Profile')

class PasswordChangeForm(FlaskForm):
    """Password change form."""
    
    current_password = PasswordField(
        'Current Password',
        validators=[
            DataRequired(message='Current password is required')
        ]
    )
    
    new_password = PasswordField(
        'New Password',
        validators=[
            DataRequired(message='New password is required'),
            Length(min=6, message='Password must be at least 6 characters long')
        ]
    )
    
    new_password_confirm = PasswordField(
        'Confirm New Password',
        validators=[
            DataRequired(message='Please confirm your new password'),
            EqualTo('new_password', message='Passwords must match')
        ]
    )
    
    submit = SubmitField('Change Password')

class ContactForm(FlaskForm):
    """Contact form for user inquiries."""
    
    name = StringField(
        'Your Name',
        validators=[
            DataRequired(message='Name is required'),
            Length(min=2, max=100, message='Name must be between 2 and 100 characters')
        ]
    )
    
    email = StringField(
        'Your Email',
        validators=[
            DataRequired(message='Email is required'),
            Email(message='Please enter a valid email address')
        ]
    )
    
    subject = StringField(
        'Subject',
        validators=[
            DataRequired(message='Subject is required'),
            Length(min=5, max=200, message='Subject must be between 5 and 200 characters')
        ]
    )
    
    message = TextAreaField(
        'Message',
        validators=[
            DataRequired(message='Message is required'),
            Length(min=10, max=1000, message='Message must be between 10 and 1000 characters')
        ],
        widget=TextArea(),
        render_kw={'rows': 6}
    )
    
    submit = SubmitField('Send Message')
