import os
import json
import time
import requests
import uuid
import re
from datetime import datetime
from flask import Flask, request, render_template, redirect, url_for, flash, jsonify, session
from werkzeug.utils import secure_filename
from pypdf import PdfReader, errors as pypdf_errors

# Load environment variables
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    # python-dotenv not installed, skip loading .env file
    pass

# Create the Flask application
app = Flask(__name__)

# Load configuration
from config import DevelopmentConfig
app.config.from_object(DevelopmentConfig)

# Initialize database
from models import db, User, ResumeAnalysis
db.init_app(app)

# Initialize Flask-Login
try:
    from flask_login import LoginManager, login_user, logout_user, login_required, current_user
    
    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'login'
    login_manager.login_message = 'Please log in to access this page.'
    login_manager.login_message_category = 'info'
    
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))
except ImportError:
    # Flask-Login not available, create dummy decorators
    def login_required(f):
        def decorated_function(*args, **kwargs):
            return f(*args, **kwargs)
        return decorated_function
    
    class DummyUser:
        is_authenticated = False
        def get_full_name(self):
            return 'Guest'
    
    current_user = DummyUser()
    login_user = lambda x, **kwargs: None
    logout_user = lambda: None
    
    # Make available in templates
    app.jinja_env.globals.update(current_user=current_user)

# Ensure required directories exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs('instance', exist_ok=True)
os.makedirs('templates', exist_ok=True)
os.makedirs('static', exist_ok=True)

# Import forms
try:
    from forms import ResumeAnalysisForm, LoginForm, RegistrationForm, ProfileForm, PasswordChangeForm, ContactForm
except ImportError:
    # Create simple form classes as fallback
    class SimpleForm:
        def __init__(self):
            pass
        def validate_on_submit(self):
            return True
    
    ResumeAnalysisForm = SimpleForm
    LoginForm = SimpleForm
    RegistrationForm = SimpleForm
    ProfileForm = SimpleForm
    PasswordChangeForm = SimpleForm
    ContactForm = SimpleForm

# Configuration
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_API_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-preview-05-20:generateContent"

# --- Helper Functions ---

def allowed_file(filename):
    """Checks if the file extension is allowed."""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

def extract_text_from_pdf(filepath):
    """Extracts text from a PDF file using pypdf."""
    text = ""
    try:
        # Check file size
        file_size = os.path.getsize(filepath)
        max_size = 10 * 1024 * 1024  # 10MB
        if file_size > max_size:
            return f"Error: File too large ({file_size / 1024 / 1024:.1f}MB). Maximum size is {max_size / 1024 / 1024:.1f}MB."
        
        reader = PdfReader(filepath)
        
        # Check page count
        if len(reader.pages) > 20:
            return f"Error: PDF has too many pages ({len(reader.pages)}). Maximum is 20 pages."
        
        for page in reader.pages:
            text += page.extract_text() + "\n"
        
        # Basic text validation
        if len(text.strip()) < 100:
            return "Error: PDF appears to contain very little readable text. Please ensure the PDF contains text (not just images)."
        
        return text
    except pypdf_errors.PdfStreamError:
        return "Error: Invalid PDF file or corrupted PDF."
    except pypdf_errors.FileNotDecryptedError:
        return "Error: PDF is password-protected. Please provide an unprotected PDF."
    except Exception as e:
        return f"Error reading PDF: {str(e)}"

def analyze_resume_with_gemini(resume_text, job_description, retry_short=False):
    """Attempt AI analysis, but fall back to a local heuristic if the API fails.

    Strategy:
    - Send a compact prompt to Gemini with reduced maxOutputTokens to avoid truncation.
    - Try to extract JSON from the model's text safely.
    - If anything goes wrong (network errors, parsing errors, MAX_TOKENS), return a fast local heuristic analysis so the app stays functional.
    """
    def local_fallback_analysis(resume_text, job_description):
        # Lightweight, deterministic analysis so the app remains usable without Gemini.
        summary = ''
        # Prefer first 2 non-empty sentences from resume_text or fallback to job desc
        sentences = re.split(r'[\n\.]\s+', (resume_text or '').strip())
        sentences = [s.strip() for s in sentences if s.strip()]
        if sentences:
            summary = ' '.join(sentences[:2])
        elif job_description:
            summary = (job_description.split('\n') or [''])[0][:250]
        else:
            summary = 'Resume analyzed (fallback).'

        # Simple keyword-matching score against job description
        jd = (job_description or '').lower()
        resume_l = (resume_text or '').lower()
        # Build job keywords: words longer than 3 chars, ignore common stopwords
        stop = set(['the','and','for','with','that','this','from','have','has','are','was','but','not','you','your','a','an','in','on','of','to','is','be'])
        words = re.findall(r"[a-zA-Z]{4,}", jd)
        keywords = [w for w in words if w not in stop]
        keywords = list(dict.fromkeys(keywords))[:60]

        if not keywords:
            match_pct = 50
        else:
            matched = [k for k in keywords if k in resume_l]
            match_pct = int(min(100, round(len(matched) / max(1, len(keywords)) * 100)))

        strengths = [f"Mentions relevant term: {k}" for k in matched[:5]] if keywords else []
        improvements = [f"Consider adding or emphasizing: {k}" for k in (keywords[:5] if keywords else []) if k not in matched]

        skills_alignment = {
            'Technical': min(100, match_pct + 10) if keywords else 70,
            'Experience': max(40, match_pct),
            'Education': 70,
            'Communication': 75
        }

        return {
            'Summary': summary,
            'MatchScore': match_pct,
            'MatchLevel': 'Excellent' if match_pct >= 90 else ('Good' if match_pct >= 75 else ('Fair' if match_pct >= 60 else 'Poor')),
            'Strengths': strengths or [],
            'Improvements': improvements or [],
            'SkillsAlignment': skills_alignment
        }

    # --- Attempt compact Gemini request ---
    try:
        prompt = f"""
Analyze the candidate resume vs. the job description and return a JSON object with keys: Summary, MatchScore (0-100), MatchLevel, Strengths (list), Improvements (list), SkillsAlignment (dict).

RESUME:\n{resume_text[:3000]}
\nJOB DESCRIPTION:\n{(job_description or '')[:1000]}

Return only valid JSON.
"""

        payload = {
            'contents': [{'parts': [{'text': prompt}]}],
            'generationConfig': {
                'temperature': 0.0,
                'topK': 40,
                'topP': 0.95,
                'maxOutputTokens': 512,
            }
        }
        headers = {'Content-Type': 'application/json'}

        response = None
        try:
            response = requests.post(f"{GEMINI_API_URL}?key={GEMINI_API_KEY}", headers=headers, json=payload, timeout=30)
            response.raise_for_status()
        except Exception as e:
            app.logger.warning('Gemini request failed: %s', e)
            return local_fallback_analysis(resume_text, job_description)

        # Parse JSON body from the model response safely
        try:
            result = response.json()
        except Exception:
            app.logger.warning('Gemini returned non-JSON body; falling back')
            return local_fallback_analysis(resume_text, job_description)

        # Try to locate text leaves that contain the JSON payload
        def collect_strings(obj, out):
            if isinstance(obj, str):
                out.append(obj)
            elif isinstance(obj, dict):
                for v in obj.values():
                    collect_strings(v, out)
            elif isinstance(obj, list):
                for item in obj:
                    collect_strings(item, out)

        strings = []
        collect_strings(result, strings)

        for s in strings:
            if not s or '{' not in s:
                continue
            cleaned = s.strip()
            # strip common fences
            if cleaned.startswith('```') and cleaned.endswith('```'):
                cleaned = cleaned[3:-3].strip()
            if cleaned.lower().startswith('json'):
                # remove leading 'json' label
                cleaned = re.sub(r'^json\s*', '', cleaned, flags=re.I).strip()
            # attempt to extract the first {...} block
            first = cleaned.find('{')
            last = cleaned.rfind('}')
            if first == -1 or last == -1 or last <= first:
                continue
            candidate = cleaned[first:last+1]
            try:
                parsed = json.loads(candidate)
                return parsed
            except json.JSONDecodeError:
                # attempt basic repair: close unbalanced braces/quotes
                opens = candidate.count('{') - candidate.count('}')
                repaired = candidate + ('}' * opens)
                if repaired.count('"') % 2 == 1:
                    repaired = repaired + '"'
                try:
                    return json.loads(repaired)
                except Exception:
                    continue

        # If no valid JSON found, check for MAX_TOKENS finishReason indicating truncation
        try:
            candidate0 = result.get('candidates', [None])[0]
            finish_reason = candidate0.get('finishReason') if candidate0 else None
        except Exception:
            finish_reason = None

        if finish_reason == 'MAX_TOKENS' and not retry_short:
            app.logger.info('Gemini truncated output (MAX_TOKENS); retrying once with shorter resume')
            shorter = resume_text[:1500] if len(resume_text) > 1500 else resume_text
            return analyze_resume_with_gemini(shorter, job_description, retry_short=True)

        # Nothing parseable found — fallback
        app.logger.error('No parseable JSON found in Gemini response; falling back to local analysis')
        app.logger.debug('Gemini raw response (truncated): %s', json.dumps(result)[:2000])
        return local_fallback_analysis(resume_text, job_description)

    except Exception as e:
        app.logger.exception('Unexpected error when contacting Gemini: %s', e)
        return local_fallback_analysis(resume_text, job_description)
    

@app.route('/analyze', methods=['POST'])
def analyze():
    """Handles file upload, analysis, and returns JSON result."""
    form = ResumeAnalysisForm()
    filepath = None  # Ensure filepath is defined
    try:
        # --- 1. Validate Form and File ---
        if not form.validate_on_submit():
            # This will catch missing file or invalid CSRF
            error_msg = "Invalid form submission."
            if 'resume_file' in form.errors:
                error_msg = form.errors['resume_file'][0]
            return jsonify({'message': error_msg}), 400

        file = form.resume_file.data
        job_description = form.job_description.data

        # --- 2. Save Uploaded File ---
        filename = secure_filename(f"{uuid.uuid4()}_{file.filename}")
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)

        # --- 3. Extract Text from PDF ---
        resume_text = extract_text_from_pdf(filepath)
        if resume_text.startswith("Error:"):
            raise ValueError(resume_text) # Raise error to be caught by the main handler

        # --- 4. Preflight: shorten very long resumes to avoid AI token truncation ---
        preflight_text = resume_text
        MAX_PROMPT_CHARS = 8000
        if len(preflight_text) > MAX_PROMPT_CHARS:
            app.logger.info(f'Resume too long ({len(preflight_text)} chars). Applying preflight shortening before sending to AI.')
            # Heuristic: keep headings (lines in ALL CAPS) and the first 2000 chars
            lines = preflight_text.splitlines()
            headings = [ln for ln in lines if ln.strip() and ln.strip().isupper()]
            head_text = '\n'.join(headings[:10])
            prefix = preflight_text[:2000]
            preflight_text = f"{head_text}\n\n{prefix}\n\n[...truncated for analysis...]"

        analysis_json = analyze_resume_with_gemini(preflight_text, job_description)
        # If the AI parsing code returned a special 'truncated' error, surface it clearly
        if isinstance(analysis_json, dict) and analysis_json.get('error') == 'truncated':
            app.logger.warning('AI analysis returned truncated result; informing client')
            return jsonify({'message': analysis_json.get('Summary', 'AI response truncated.')}), 502
        if 'Summary' in analysis_json and isinstance(analysis_json['Summary'], str) and analysis_json['Summary'].startswith("Invalid response"):
            raise ValueError(analysis_json['Summary'])

        # --- 5. Save to Database ---
        analysis_id = None
        if current_user.is_authenticated:
            analysis = ResumeAnalysis(
                user_id=current_user.id,
                filename=filename,
                job_description=job_description,
                extracted_text=resume_text[:5000]
            )
            analysis.set_analysis_results(analysis_json)
            db.session.add(analysis)
            db.session.commit()
            analysis_id = analysis.id
        
        return jsonify({
            'success': True,
            'analysis_id': analysis_id,
            'analysis': analysis_json,
            'message': 'Analysis completed successfully!'
        })

    except (ValueError, Exception) as e:
        # General error handler for the entire process
        app.logger.error(f"Error in /analyze route: {str(e)}")
        message = str(e) if isinstance(e, ValueError) else 'An unexpected server error occurred.'
        return jsonify({'message': message}), 500
        
    finally:
        # --- 6. Clean up ---
        # This block ensures the uploaded file is always deleted
        if filepath and os.path.exists(filepath):
            os.remove(filepath)

# --- Flask Routes ---

@app.route('/', methods=['GET'])
def index():
    """Renders the main upload form."""
    form = ResumeAnalysisForm()
    return render_template('index.html', form=form)

# --- Authentication Routes ---

@app.route('/login', methods=['GET', 'POST'])
def login():
    """User login route."""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user and user.check_password(form.password.data):
            login_user(user, remember=form.remember_me.data)
            next_page = request.args.get('next')
            if not next_page or not next_page.startswith('/'):
                next_page = url_for('dashboard')
            flash('Login successful!', 'success')
            return redirect(next_page)
        else:
            flash('Invalid username or password', 'error')
    
    return render_template('login.html', title='Sign In', form=form)

@app.route('/register', methods=['GET', 'POST'])
def register():
    """User registration route."""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    form = RegistrationForm()
    if form.validate_on_submit():
        # Check if username already exists
        if User.query.filter_by(username=form.username.data).first():
            flash('Username already exists. Please choose a different one.', 'error')
            return render_template('register.html', title='Register', form=form)
        
        # Check if email already exists
        if User.query.filter_by(email=form.email.data).first():
            flash('Email already registered. Please use a different email or login.', 'error')
            return render_template('register.html', title='Register', form=form)
        
        user = User(
            username=form.username.data,
            email=form.email.data,
            password=form.password.data
        )
        user.first_name = form.first_name.data
        user.last_name = form.last_name.data
        
        db.session.add(user)
        db.session.commit()
        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html', title='Register', form=form)

@app.route('/logout')
@login_required
def logout():
    """User logout route."""
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))

# --- Dashboard and Profile Routes ---

@app.route('/dashboard')
@login_required
def dashboard():
    """User dashboard showing analysis history."""
    # Get user's recent analyses
    recent_analyses = ResumeAnalysis.query.filter_by(user_id=current_user.id).order_by(ResumeAnalysis.created_at.desc()).limit(10).all()
    
    # Get statistics
    total_analyses = ResumeAnalysis.query.filter_by(user_id=current_user.id).count()
    
    # Calculate this month's analyses
    from datetime import datetime, timedelta
    this_month_start = datetime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    this_month_analyses = ResumeAnalysis.query.filter(
        ResumeAnalysis.user_id == current_user.id,
        ResumeAnalysis.created_at >= this_month_start
    ).count()
    
    # Calculate average match score (placeholder)
    avg_match_score = 0
    
    return render_template('dashboard.html', 
                         title='Dashboard',
                         analyses=recent_analyses, 
                         total_analyses=total_analyses,
                         this_month_analyses=this_month_analyses,
                         avg_match_score=avg_match_score)

@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    """User profile management."""
    form = ProfileForm()
    if form.validate_on_submit():
        current_user.first_name = form.first_name.data
        current_user.last_name = form.last_name.data
        current_user.email = form.email.data
        current_user.company = form.company.data
        current_user.job_title = form.job_title.data
        current_user.phone = form.phone.data
        
        # Handle password change if provided
        if form.new_password.data:
            if current_user.check_password(form.current_password.data):
                current_user.password = form.new_password.data
                flash('Password updated successfully!', 'success')
            else:
                flash('Current password is incorrect.', 'error')
                return render_template('profile.html', title='Profile', form=form)
        
        db.session.commit()
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('profile'))
    elif request.method == 'GET':
        # Pre-populate form with current user data
        form.first_name.data = current_user.first_name
        form.last_name.data = current_user.last_name
        form.email.data = current_user.email
        form.company.data = current_user.company
        form.job_title.data = current_user.job_title
        form.phone.data = current_user.phone
    
    return render_template('profile.html', title='Profile', form=form)

# --- Resume Analysis Routes ---

# This route has been replaced by the one at the top level after the helper functions.
# Keeping this code would cause a 'View function mapping is overwriting' error.

# --- API Routes ---

@app.route('/api/analysis/<int:analysis_id>')
@login_required
def get_analysis(analysis_id):
    """Get specific analysis by ID."""
    analysis = ResumeAnalysis.query.filter_by(id=analysis_id, user_id=current_user.id).first_or_404()
    
    return jsonify({
        'id': analysis.id,
        'filename': analysis.filename,
        'job_description': analysis.job_description,
        'created_at': analysis.created_at.isoformat(),
        'analysis': json.loads(analysis.raw_analysis) if analysis.raw_analysis else {}
    })

@app.route('/api/analyses')
@login_required
def get_analyses():
    """Get all analyses for current user."""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    
    analyses = ResumeAnalysis.query.filter_by(user_id=current_user.id).order_by(
        ResumeAnalysis.created_at.desc()
    ).paginate(page=page, per_page=per_page, error_out=False)
    
    return jsonify({
        'analyses': [{
            'id': analysis.id,
            'filename': analysis.filename,
            'job_description': analysis.job_description[:100] + '...' if len(analysis.job_description) > 100 else analysis.job_description,
            'created_at': analysis.created_at.isoformat(),
            'summary': analysis.analysis_summary
        } for analysis in analyses.items],
        'total': analyses.total,
        'pages': analyses.pages,
        'current_page': analyses.page,
        'has_prev': analyses.has_prev,
        'has_next': analyses.has_next
    })

@app.route('/api/user/stats')
@login_required
def get_user_stats():
    """Get user statistics."""
    total_analyses = ResumeAnalysis.query.filter_by(user_id=current_user.id).count()
    
    # This month's analyses
    from datetime import datetime, timedelta
    this_month_start = datetime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    this_month_analyses = ResumeAnalysis.query.filter(
        ResumeAnalysis.user_id == current_user.id,
        ResumeAnalysis.created_at >= this_month_start
    ).count()
    
    # This week's analyses
    week_ago = datetime.now() - timedelta(days=7)
    this_week_analyses = ResumeAnalysis.query.filter(
        ResumeAnalysis.user_id == current_user.id,
        ResumeAnalysis.created_at >= week_ago
    ).count()
    
    return jsonify({
        'total_analyses': total_analyses,
        'this_month': this_month_analyses,
        'this_week': this_week_analyses,
        'member_since': current_user.created_at.strftime('%B %Y') if current_user.created_at else 'Unknown'
    })

# --- Health Check and Error Handlers ---

@app.route('/health')
def health_check():
    """Health check endpoint."""
    return jsonify({'status': 'healthy', 'timestamp': datetime.now().isoformat()})

@app.errorhandler(404)
def not_found_error(error):
    """Handle 404 errors."""
    # Return a simple error message instead of missing template
    return '<h1>404 - Page Not Found</h1><p>The requested resource was not found on this server.</p>', 404

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    # Return simple error instead of missing template
    return '<h1>500 - Internal Server Error</h1><p>An internal error occurred. Please try again later.</p>', 500

@app.errorhandler(413)
def too_large(error):
    flash('File too large. Please upload a file smaller than 16MB.', 'error')
    return redirect(url_for('index'))

# Initialize database and create default user
if __name__ == '__main__':
    with app.app_context():
        # Ensure database tables exist
        db.create_all()
        print("Database tables created/verified")
        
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
            print("✅ Default admin user created - Username: admin, Password: admin123")
    
    print("🚀 Starting AI Resume Analyzer...")
    print("📊 Dashboard: http://127.0.0.1:5000/dashboard")
    print("🔑 Login: http://127.0.0.1:5000/login")
    print("📝 Main App: http://127.0.0.1:5000/")
    
    app.run(debug=True, host='127.0.0.1', port=5000)