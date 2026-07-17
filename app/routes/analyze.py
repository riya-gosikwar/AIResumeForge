"""
AIResumeForge - Analysis Blueprint
Resume analysis, ATS scoring, AI improvements, cover letter generation
"""

import os
import json
from datetime import datetime
from flask import Blueprint, render_template, request, flash, redirect, url_for, jsonify, send_file, current_app
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from app import db
from app.models import Resume, Analysis, CoverLetter, TailoredResume
from app.forms import ResumeUploadForm, JobDescriptionForm, CoverLetterGenerationForm, ResumeTailoringForm
from app.services.resume_parser import ResumeParser
from app.services.ats_scorer import get_ats_scorer
from app.services.gemini_ai import get_gemini_service
from app.services.resume_improver import get_resume_improver

bp = Blueprint('analyze', __name__, url_prefix='/analyze')

def allowed_file(filename):
    """Check if file extension is allowed."""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in current_app.config['ALLOWED_EXTENSIONS']

@bp.route('/upload', methods=['GET', 'POST'])
@login_required
def upload():
    """Resume upload page."""
    form = ResumeUploadForm()
    
    if form.validate_on_submit():
        file = form.resume_file.data
        
        if file and allowed_file(file.filename):
            # Secure filename
            original_filename = secure_filename(file.filename)
            file_ext = original_filename.rsplit('.', 1)[1].lower()
            
            # Create unique filename
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"{current_user.id}_{timestamp}_{original_filename}"
            
            # Save file
            file_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
            file.save(file_path)
            
            # Parse resume
            try:
                parser = ResumeParser()
                parsed_data = parser.parse_resume(file_path, file_ext)
                
                # Extract additional entities using AI
                try:
                    gemini = get_gemini_service()
                    ai_entities = gemini.extract_resume_entities(parsed_data['text'])
                except Exception as e:
                    current_app.logger.error(f"AI entity extraction failed: {e}")
                    ai_entities = {}
                
                # Merge entities
                parsed_data['entities'].update(ai_entities)
                
                # Create resume record
                resume = Resume(
                    user_id=current_user.id,
                    filename=filename,
                    original_filename=original_filename,
                    file_path=file_path,
                    file_type=file_ext,
                    file_size=os.path.getsize(file_path),
                    raw_text=parsed_data['text'],
                    parsed_data=parsed_data['entities'],
                    title=form.title.data or original_filename,
                    description=form.description.data,
                    is_primary=form.is_primary.data
                )
                
                # If set as primary, unset others
                if form.is_primary.data:
                    Resume.query.filter_by(user_id=current_user.id).update({'is_primary': False})
                
                db.session.add(resume)
                db.session.commit()
                
                flash('✅ Resume uploaded successfully!', 'success')
                return redirect(url_for('analyze.start_analysis', resume_id=resume.id))
            
            except Exception as e:
                current_app.logger.error(f"Resume parsing error: {e}")
                flash(f'❌ Error parsing resume: {str(e)}', 'error')
                # Delete uploaded file on error
                if os.path.exists(file_path):
                    os.remove(file_path)
        else:
            flash('❌ Invalid file type. Please upload PDF or DOCX.', 'error')
    
    return render_template('analyze/upload.html', form=form)

@bp.route('/start/<int:resume_id>', methods=['GET', 'POST'])
@login_required
def start_analysis(resume_id):
    """Start resume analysis with job description."""
    resume = Resume.query.filter_by(
        id=resume_id,
        user_id=current_user.id
    ).first_or_404()
    
    form = JobDescriptionForm()
    
    if form.validate_on_submit():
        # Redirect to processing
        return redirect(url_for(
            'analyze.process_analysis',
            resume_id=resume_id,
            job_title=form.job_title.data,
            company_name=form.company_name.data or '',
            job_description=form.job_description.data
        ))
    
    return render_template('analyze/start_analysis.html', resume=resume, form=form)

@bp.route('/process/<int:resume_id>')
@login_required
def process_analysis(resume_id):
    """Process resume analysis (async-like with loading screen)."""
    resume = Resume.query.filter_by(
        id=resume_id,
        user_id=current_user.id
    ).first_or_404()
    
    job_title = request.args.get('job_title', '')
    company_name = request.args.get('company_name', '')
    job_description = request.args.get('job_description', '')
    
    if not job_description:
        flash('❌ Job description is required.', 'error')
        return redirect(url_for('analyze.start_analysis', resume_id=resume_id))
    
    return render_template(
        'analyze/processing.html',
        resume=resume,
        job_title=job_title,
        company_name=company_name,
        job_description=job_description
    )

@bp.route('/api/analyze/<int:resume_id>', methods=['POST'])
@login_required
def api_analyze(resume_id):
    """API endpoint for performing analysis."""
    resume = Resume.query.filter_by(
        id=resume_id,
        user_id=current_user.id
    ).first_or_404()
    
    data = request.get_json()
    job_description = data.get('job_description', '')
    job_title = data.get('job_title', '')
    company_name = data.get('company_name', '')
    
    if not job_description:
        return jsonify({'error': 'Job description required'}), 400
    
    try:
        # 1. Calculate ATS Score
        scorer = get_ats_scorer()
        ats_results = scorer.calculate_comprehensive_score(
            resume.raw_text,
            job_description
        )
        
        # 2. Get AI-powered skill gap analysis
        gemini = get_gemini_service()
        skill_gaps = gemini.analyze_skill_gaps(resume.raw_text, job_description)
        
        # 3. Get career recommendations
        career_paths = gemini.suggest_career_paths(resume.raw_text)
        
        # Create analysis record
        analysis = Analysis(
            user_id=current_user.id,
            resume_id=resume_id,
            job_title=job_title,
            company_name=company_name,
            job_description=job_description,
            ats_score=ats_results['overall_score'],
            keyword_score=ats_results['keyword_score'],
            semantic_score=ats_results['semantic_score'],
            structure_score=ats_results['structure_score'],
            skills_score=ats_results.get('skills_score', 0),
            matched_keywords=ats_results['matched_keywords'],
            missing_keywords=ats_results['missing_keywords'],
            skill_gaps=skill_gaps if not isinstance(skill_gaps, dict) or 'error' not in skill_gaps else {},
            recommendations=ats_results['recommendations'],
            strengths=ats_results.get('strengths', []),
            weaknesses=ats_results.get('weaknesses', []),
            recommended_roles=career_paths.get('recommended_roles', []),
            career_paths=career_paths.get('career_progression', [])
        )
        
        db.session.add(analysis)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'analysis_id': analysis.id,
            'redirect_url': url_for('analyze.view_results', analysis_id=analysis.id)
        })
    
    except Exception as e:
        current_app.logger.error(f"Analysis error: {e}")
        return jsonify({'error': str(e)}), 500

@bp.route('/results/<int:analysis_id>')
@login_required
def view_results(analysis_id):
    """View analysis results with charts and recommendations."""
    analysis = Analysis.query.filter_by(
        id=analysis_id,
        user_id=current_user.id
    ).first_or_404()
    
    # Prepare chart data
    chart_data = {
        'ats_breakdown': {
            'labels': ['Keyword Match', 'Semantic Match', 'Structure', 'Skills'],
            'scores': [
                analysis.keyword_score,
                analysis.semantic_score,
                analysis.structure_score,
                analysis.skills_score or 0
            ]
        },
        'keyword_stats': {
            'matched': len(analysis.matched_keywords) if analysis.matched_keywords else 0,
            'missing': len(analysis.missing_keywords) if analysis.missing_keywords else 0
        }
    }
    
    return render_template(
        'analyze/results.html',
        analysis=analysis,
        chart_data=chart_data
    )

@bp.route('/improve/<int:resume_id>', methods=['GET', 'POST'])
@login_required
def improve_resume(resume_id):
    """AI-powered resume improvement suggestions."""
    resume = Resume.query.filter_by(
        id=resume_id,
        user_id=current_user.id
    ).first_or_404()
    
    if request.method == 'POST':
        bullet_points = request.form.getlist('bullet_points[]')
        job_description = request.form.get('job_description', '')
        
        if not bullet_points:
            flash('❌ Please provide bullet points to improve.', 'error')
            return redirect(url_for('analyze.improve_resume', resume_id=resume_id))
        
        try:
            gemini = get_gemini_service()
            improvements = gemini.improve_resume_bullet_points(bullet_points, job_description)
            
            return render_template(
                'analyze/improve_results.html',
                resume=resume,
                improvements=improvements,
                original_bullets=bullet_points
            )
        
        except Exception as e:
            current_app.logger.error(f"Improvement error: {e}")
            flash(f'❌ Error generating improvements: {str(e)}', 'error')
    
    return render_template('analyze/improve.html', resume=resume)

@bp.route('/tailor/<int:resume_id>', methods=['GET', 'POST'])
@login_required
def tailor_resume(resume_id):
    """AI-powered resume tailoring for specific jobs."""
    resume = Resume.query.filter_by(
        id=resume_id,
        user_id=current_user.id
    ).first_or_404()
    
    form = ResumeTailoringForm()
    
    if form.validate_on_submit():
        try:
            gemini = get_gemini_service()
            tailored_result = gemini.tailor_resume_to_job(
                resume.raw_text,
                form.job_description.data,
                form.job_title.data
            )
            
            if 'error' in tailored_result:
                flash(f'❌ Error tailoring resume: {tailored_result["error"]}', 'error')
                return redirect(url_for('analyze.tailor_resume', resume_id=resume_id))
            
            # Save tailored resume
            tailored = TailoredResume(
                user_id=current_user.id,
                original_resume_id=resume_id,
                job_title=form.job_title.data,
                company_name=form.company_name.data,
                tailored_content=tailored_result,
                title=f"Tailored for {form.job_title.data}"
            )
            
            db.session.add(tailored)
            db.session.commit()
            
            return render_template(
                'analyze/tailor_results.html',
                resume=resume,
                tailored_result=tailored_result,
                tailored_id=tailored.id,
                form_data=form.data
            )
        
        except Exception as e:
            current_app.logger.error(f"Tailoring error: {e}")
            flash(f'❌ Error tailoring resume: {str(e)}', 'error')
    
    return render_template('analyze/tailor.html', resume=resume, form=form)

@bp.route('/cover-letter/<int:resume_id>', methods=['GET', 'POST'])
@login_required
def generate_cover_letter(resume_id):
    """Generate AI-powered cover letter."""
    resume = Resume.query.filter_by(
        id=resume_id,
        user_id=current_user.id
    ).first_or_404()
    
    form = CoverLetterGenerationForm()
    
    if form.validate_on_submit():
        try:
            gemini = get_gemini_service()
            cover_letter_result = gemini.generate_cover_letter(
                resume.raw_text,
                form.job_title.data,
                form.company_name.data,
                form.job_description.data,
                form.tone.data,
                form.additional_info.data or ''
            )
            
            if 'error' in cover_letter_result:
                flash(f'❌ Error generating cover letter: {cover_letter_result["error"]}', 'error')
                return redirect(url_for('analyze.generate_cover_letter', resume_id=resume_id))
            
            # Save cover letter
            cover_letter = CoverLetter(
                user_id=current_user.id,
                resume_id=resume_id,
                job_title=form.job_title.data,
                company_name=form.company_name.data,
                job_description=form.job_description.data,
                content=cover_letter_result.get('cover_letter', ''),
                tone=form.tone.data,
                title=f"Cover Letter - {form.company_name.data}"
            )
            
            db.session.add(cover_letter)
            db.session.commit()
            
            return render_template(
                'analyze/cover_letter_result.html',
                cover_letter=cover_letter,
                cover_letter_data=cover_letter_result
            )
        
        except Exception as e:
            current_app.logger.error(f"Cover letter generation error: {e}")
            flash(f'❌ Error generating cover letter: {str(e)}', 'error')
    
    return render_template('analyze/cover_letter.html', resume=resume, form=form)

@bp.route('/skill-gaps/<int:analysis_id>')
@login_required
def skill_gaps_detail(analysis_id):
    """Detailed skill gap analysis with learning resources."""
    analysis = Analysis.query.filter_by(
        id=analysis_id,
        user_id=current_user.id
    ).first_or_404()
    
    return render_template('analyze/skill_gaps.html', analysis=analysis)

@bp.route('/career-insights/<int:analysis_id>')
@login_required
def career_insights(analysis_id):
    """Career recommendations and insights."""
    analysis = Analysis.query.filter_by(
        id=analysis_id,
        user_id=current_user.id
    ).first_or_404()
    
    return render_template('analyze/career_insights.html', analysis=analysis)


@bp.route('/generate-improved/<int:analysis_id>')
@login_required
def generate_improved_resume(analysis_id):
    """Generate AI-improved resume from analysis."""
    analysis = Analysis.query.filter_by(
        id=analysis_id,
        user_id=current_user.id
    ).first_or_404()
    
    resume = analysis.resume
    
    try:
        # Get resume improver
        improver = get_resume_improver()
        
        # Prepare analysis data
        analysis_data = {
            'ats_score': analysis.ats_score,
            'missing_keywords': analysis.missing_keywords or [],
            'matched_keywords': analysis.matched_keywords or [],
            'weaknesses': analysis.weaknesses or [],
            'recommendations': analysis.recommendations or []
        }
        
        # Generate improved resume
        result = improver.improve_resume(
            original_text=resume.raw_text,
            analysis_data=analysis_data,
            target_score=85
        )
        
        if result['success']:
            flash('✨ AI-improved resume generated successfully!', 'success')
            return render_template(
                'analyze/improved_resume.html',
                analysis=analysis,
                original_text=resume.raw_text,
                improved_text=result['improved_text'],
                sections=result['sections'],
                improvements=result['improvements_made'],
                original_score=result['original_score'],
                expected_score=result['expected_score']
            )
        else:
            flash(f'Error generating improved resume: {result.get("error")}', 'error')
            return redirect(url_for('analyze.view_results', analysis_id=analysis_id))
            
    except Exception as e:
        current_app.logger.error(f"Resume improvement error: {e}")
        flash(f'Error: {str(e)}', 'error')
        return redirect(url_for('analyze.view_results', analysis_id=analysis_id))


@bp.route('/generate-versions/<int:analysis_id>')
@login_required
def generate_resume_versions(analysis_id):
    """Generate 5 different JD-tailored resume versions."""
    analysis = Analysis.query.filter_by(
        id=analysis_id,
        user_id=current_user.id
    ).first_or_404()
    
    resume = analysis.resume
    
    try:
        # Get resume improver
        improver = get_resume_improver()
        
        # Prepare analysis data
        analysis_data = {
            'ats_score': analysis.ats_score,
            'missing_keywords': analysis.missing_keywords or [],
            'matched_keywords': analysis.matched_keywords or [],
            'weaknesses': analysis.weaknesses or [],
            'recommendations': analysis.recommendations or []
        }
        
        # Generate multiple versions
        result = improver.generate_multiple_versions(
            original_text=resume.raw_text,
            analysis_data=analysis_data,
            job_description=analysis.job_description,
            num_versions=5
        )
        
        if result['success']:
            flash('🎯 Generated 5 JD-tailored resume versions!', 'success')
            return render_template(
                'analyze/resume_versions.html',
                analysis=analysis,
                original_text=resume.raw_text,
                versions=result['versions'],
                original_score=result['original_score']
            )
        else:
            flash(f'Error generating versions: {result.get("error")}', 'error')
            return redirect(url_for('analyze.view_results', analysis_id=analysis_id))
            
    except Exception as e:
        current_app.logger.error(f"Version generation error: {e}")
        flash(f'Error: {str(e)}', 'error')
        return redirect(url_for('analyze.view_results', analysis_id=analysis_id))


@bp.route('/download-version/<int:analysis_id>/<int:version_number>')
@login_required
def download_resume_version(analysis_id, version_number):
    """Download specific resume version as formatted PDF."""
    analysis = Analysis.query.filter_by(
        id=analysis_id,
        user_id=current_user.id
    ).first_or_404()
    
    resume = analysis.resume
    
    try:
        improver = get_resume_improver()
        
        analysis_data = {
            'ats_score': analysis.ats_score,
            'missing_keywords': analysis.missing_keywords or [],
            'matched_keywords': analysis.matched_keywords or [],
            'weaknesses': analysis.weaknesses or [],
            'recommendations': analysis.recommendations or []
        }
        
        result = improver.generate_multiple_versions(
            original_text=resume.raw_text,
            analysis_data=analysis_data,
            job_description=analysis.job_description,
            num_versions=5
        )
        
        if result['success'] and len(result['versions']) >= version_number:
            version = result['versions'][version_number - 1]
            
            # Generate PDF using ReportLab
            import tempfile
            from reportlab.lib.pagesizes import letter
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.units import inch
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
            from reportlab.lib.enums import TA_LEFT
            from reportlab.lib.colors import HexColor
            
            temp_pdf = tempfile.NamedTemporaryFile(delete=False, suffix='.pdf')
            doc = SimpleDocTemplate(temp_pdf.name, pagesize=letter,
                                  rightMargin=0.75*inch, leftMargin=0.75*inch,
                                  topMargin=0.75*inch, bottomMargin=0.75*inch)
            
            story = []
            styles = getSampleStyleSheet()
            
            # Custom styles
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=24,
                textColor=HexColor('#667eea'),
                spaceAfter=12,
                alignment=TA_LEFT,
                fontName='Helvetica-Bold'
            )
            
            heading_style = ParagraphStyle(
                'CustomHeading',
                parent=styles['Heading2'],
                fontSize=14,
                textColor=HexColor('#1a202c'),
                spaceAfter=8,
                spaceBefore=12,
                fontName='Helvetica-Bold'
            )
            
            body_style = ParagraphStyle(
                'CustomBody',
                parent=styles['BodyText'],
                fontSize=11,
                textColor=HexColor('#1a202c'),
                spaceAfter=6,
                leading=14
            )
            
            # Title
            story.append(Paragraph(f"<b>{version['strategy_name']} Resume</b>", title_style))
            story.append(Paragraph(f"<i>Optimized for: {analysis.job_title}</i>", body_style))
            story.append(Spacer(1, 0.2*inch))
            
            # Resume content
            resume_lines = version['resume_text'].split('\n')
            for line in resume_lines:
                line = line.strip()
                if line:
                    if line.isupper() and len(line) < 50:
                        # Section heading
                        story.append(Paragraph(f"<b>{line}</b>", heading_style))
                    else:
                        # Regular content
                        story.append(Paragraph(line, body_style))
                else:
                    story.append(Spacer(1, 0.1*inch))
            
            doc.build(story)
            temp_pdf.close()
            
            filename = f"{version['strategy_name'].replace(' ', '_').lower()}_resume_{datetime.now().strftime('%Y%m%d')}.pdf"
            
            return send_file(
                temp_pdf.name,
                as_attachment=True,
                download_name=filename,
                mimetype='application/pdf'
            )
        else:
            flash('Error generating version', 'error')
            return redirect(url_for('analyze.view_results', analysis_id=analysis_id))
            
    except Exception as e:
        current_app.logger.error(f"Download error: {e}")
        flash(f'Error: {str(e)}', 'error')
        return redirect(url_for('analyze.view_results', analysis_id=analysis_id))


@bp.route('/download-improved/<int:analysis_id>')
@login_required
def download_improved_resume(analysis_id):
    """Download improved resume as text file."""
    analysis = Analysis.query.filter_by(
        id=analysis_id,
        user_id=current_user.id
    ).first_or_404()
    
    resume = analysis.resume
    
    try:
        improver = get_resume_improver()
        
        analysis_data = {
            'ats_score': analysis.ats_score,
            'missing_keywords': analysis.missing_keywords or [],
            'matched_keywords': analysis.matched_keywords or [],
            'weaknesses': analysis.weaknesses or [],
            'recommendations': analysis.recommendations or []
        }
        
        result = improver.improve_resume(
            original_text=resume.raw_text,
            analysis_data=analysis_data,
            target_score=85
        )
        
        if result['success']:
            # Save to temporary file
            import tempfile
            with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt') as f:
                f.write(result['improved_text'])
                temp_path = f.name
            
            return send_file(
                temp_path,
                as_attachment=True,
                download_name=f'improved_resume_{datetime.now().strftime("%Y%m%d")}.txt',
                mimetype='text/plain'
            )
        else:
            flash('Error generating improved resume', 'error')
            return redirect(url_for('analyze.view_results', analysis_id=analysis_id))
            
    except Exception as e:
        current_app.logger.error(f"Download error: {e}")
        flash(f'Error: {str(e)}', 'error')
        return redirect(url_for('analyze.view_results', analysis_id=analysis_id))
