"""
AIResumeForge - Production Entry Point
Advanced AI-powered Resume Analyzer and Optimization Platform
"""

import os
from app import create_app, db
from app.models import User, Resume, Analysis

# Create Flask application instance
app = create_app(os.getenv('FLASK_ENV') or 'development')

# Shell context for Flask CLI
@app.shell_context_processor
def make_shell_context():
    """Make database models available in Flask shell."""
    return {
        'db': db,
        'User': User,
        'Resume': Resume,
        'Analysis': Analysis
    }

# Custom CLI commands
@app.cli.command()
def init_db():
    """Initialize the database."""
    db.create_all()
    print('✅ Database initialized successfully!')

@app.cli.command()
def create_admin():
    """Create an admin user."""
    from werkzeug.security import generate_password_hash
    
    admin = User(
        username='admin',
        email='admin@airesumeforge.com',
        password_hash=generate_password_hash('admin123', method='pbkdf2:sha256')
    )
    db.session.add(admin)
    db.session.commit()
    print('✅ Admin user created: admin / admin123')

if __name__ == '__main__':
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=True
    )
