"""
AIResumeForge - Dashboard Blueprint
User dashboard showing resumes, analyses, and statistics
"""

import os
from flask import Blueprint, render_template, request, flash, redirect, url_for, current_app
from flask_login import login_required, current_user
from sqlalchemy import desc, func
from app import db
from app.models import Resume, Analysis, CoverLetter, TailoredResume

bp = Blueprint('dashboard', __name__, url_prefix='/dashboard')

@bp.route('/')
@login_required
def index():
    """Main dashboard view with overview statistics."""
    # Get user statistics
    total_resumes = Resume.query.filter_by(user_id=current_user.id).count()
    total_analyses = Analysis.query.filter_by(user_id=current_user.id).count()
    total_cover_letters = CoverLetter.query.filter_by(user_id=current_user.id).count()
    
    # Get average ATS score
    avg_score = db.session.query(func.avg(Analysis.ats_score)).filter_by(
        user_id=current_user.id
    ).scalar()
    avg_score = round(avg_score, 1) if avg_score else 0
    
    # Get recent resumes
    recent_resumes = Resume.query.filter_by(user_id=current_user.id).order_by(
        desc(Resume.created_at)
    ).limit(5).all()
    
    # Get recent analyses
    recent_analyses = Analysis.query.filter_by(user_id=current_user.id).order_by(
        desc(Analysis.created_at)
    ).limit(5).all()
    
    # Get primary resume
    primary_resume = Resume.query.filter_by(
        user_id=current_user.id,
        is_primary=True
    ).first()
    
    return render_template(
        'dashboard/index.html',
        total_resumes=total_resumes,
        total_analyses=total_analyses,
        total_cover_letters=total_cover_letters,
        avg_score=avg_score,
        recent_resumes=recent_resumes,
        recent_analyses=recent_analyses,
        primary_resume=primary_resume
    )

@bp.route('/resumes')
@login_required
def resumes():
    """View all user resumes."""
    page = request.args.get('page', 1, type=int)
    per_page = 10
    
    resumes_pagination = Resume.query.filter_by(user_id=current_user.id).order_by(
        desc(Resume.created_at)
    ).paginate(page=page, per_page=per_page, error_out=False)
    
    # Get statistics
    total_analyses = Analysis.query.filter_by(user_id=current_user.id).count()
    
    # Get average ATS score
    avg_score = db.session.query(func.avg(Analysis.ats_score)).filter_by(
        user_id=current_user.id
    ).scalar()
    avg_score = round(avg_score, 1) if avg_score else 0
    
    # Get primary resume
    primary_resume = Resume.query.filter_by(
        user_id=current_user.id,
        is_primary=True
    ).first()
    
    return render_template(
        'dashboard/resumes.html',
        resumes=resumes_pagination.items,
        pagination=resumes_pagination,
        total_analyses=total_analyses,
        avg_score=avg_score,
        primary_resume=primary_resume
    )

@bp.route('/analyses')
@login_required
def analyses():
    """View all user analyses."""
    page = request.args.get('page', 1, type=int)
    per_page = 10
    
    analyses_pagination = Analysis.query.filter_by(user_id=current_user.id).order_by(
        desc(Analysis.created_at)
    ).paginate(page=page, per_page=per_page, error_out=False)
    
    return render_template(
        'dashboard/analyses.html',
        analyses=analyses_pagination.items,
        pagination=analyses_pagination
    )

@bp.route('/cover-letters')
@login_required
def cover_letters():
    """View all user cover letters."""
    page = request.args.get('page', 1, type=int)
    per_page = 10
    
    letters_pagination = CoverLetter.query.filter_by(user_id=current_user.id).order_by(
        desc(CoverLetter.created_at)
    ).paginate(page=page, per_page=per_page, error_out=False)
    
    return render_template(
        'dashboard/cover_letters.html',
        cover_letters=letters_pagination.items,
        pagination=letters_pagination
    )

@bp.route('/resume/<int:resume_id>')
@login_required
def resume_detail(resume_id):
    """View detailed resume information."""
    resume = Resume.query.filter_by(
        id=resume_id,
        user_id=current_user.id
    ).first_or_404()
    
    # Get analyses for this resume
    analyses = Analysis.query.filter_by(resume_id=resume_id).order_by(
        desc(Analysis.created_at)
    ).limit(10).all()
    
    return render_template(
        'dashboard/resume_detail.html',
        resume=resume,
        analyses=analyses
    )

@bp.route('/resume/<int:resume_id>/set-primary', methods=['POST'])
@login_required
def set_primary_resume(resume_id):
    """Set a resume as primary."""
    resume = Resume.query.filter_by(
        id=resume_id,
        user_id=current_user.id
    ).first_or_404()
    
    # Unset all other primary resumes
    Resume.query.filter_by(user_id=current_user.id).update({'is_primary': False})
    
    # Set this as primary
    resume.is_primary = True
    db.session.commit()
    
    flash('✅ Primary resume updated!', 'success')
    return redirect(url_for('dashboard.resumes'))

@bp.route('/resume/<int:resume_id>/delete', methods=['POST'])
@login_required
def delete_resume(resume_id):
    """Delete a resume."""
    resume = Resume.query.filter_by(
        id=resume_id,
        user_id=current_user.id
    ).first_or_404()
    
    # Delete file from disk
    if os.path.exists(resume.file_path):
        try:
            os.remove(resume.file_path)
        except Exception as e:
            current_app.logger.error(f"Error deleting file: {e}")
    
    # Delete from database (cascades to analyses)
    db.session.delete(resume)
    db.session.commit()
    
    flash('🗑️ Resume deleted successfully!', 'success')
    return redirect(url_for('dashboard.resumes'))

@bp.route('/analysis/<int:analysis_id>/delete', methods=['POST'])
@login_required
def delete_analysis(analysis_id):
    """Delete an analysis."""
    analysis = Analysis.query.filter_by(
        id=analysis_id,
        user_id=current_user.id
    ).first_or_404()
    
    db.session.delete(analysis)
    db.session.commit()
    
    flash('🗑️ Analysis deleted successfully!', 'success')
    return redirect(url_for('dashboard.analyses'))

@bp.route('/cover-letter/<int:letter_id>')
@login_required
def view_cover_letter(letter_id):
    """View a specific cover letter."""
    letter = CoverLetter.query.filter_by(
        id=letter_id,
        user_id=current_user.id
    ).first_or_404()
    
    return render_template(
        'analyze/cover_letter_result.html',
        cover_letter=letter,
        cover_letter_data={'cover_letter': letter.content}
    )

@bp.route('/cover-letter/<int:letter_id>/delete', methods=['POST'])
@login_required
def delete_cover_letter(letter_id):
    """Delete a cover letter."""
    letter = CoverLetter.query.filter_by(
        id=letter_id,
        user_id=current_user.id
    ).first_or_404()
    
    db.session.delete(letter)
    db.session.commit()
    
    flash('🗑️ Cover letter deleted successfully!', 'success')
    return redirect(url_for('dashboard.cover_letters'))
