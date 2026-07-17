"""
AIResumeForge - Main Routes Blueprint
Landing page, about, features, and general routes
"""

from flask import Blueprint, render_template, redirect, url_for
from flask_login import current_user

bp = Blueprint('main', __name__)

@bp.route('/')
def index():
    """Landing page - redirect to dashboard if logged in."""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.index'))
    return render_template('index.html')

@bp.route('/features')
def features():
    """Features page showcasing AIResumeForge capabilities."""
    return render_template('features.html')

@bp.route('/about')
def about():
    """About page with project information."""
    return render_template('about.html')

@bp.route('/pricing')
def pricing():
    """Pricing page (future monetization)."""
    return render_template('pricing.html')

@bp.route('/contact')
def contact():
    """Contact page."""
    return render_template('contact.html')
