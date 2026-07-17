"""
AIResumeForge - PDF Export Service
Generate ATS-friendly PDF resumes using WeasyPrint or ReportLab
"""

import os
from typing import Dict, Optional
from flask import render_template_string, current_app
from datetime import datetime

try:
    from weasyprint import HTML, CSS
    WEASYPRINT_AVAILABLE = True
except ImportError:
    WEASYPRINT_AVAILABLE = False
    current_app.logger.warning("WeasyPrint not available")

try:
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
    from reportlab.lib.enums import TA_LEFT, TA_CENTER
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False
    current_app.logger.warning("ReportLab not available")


class PDFExporter:
    """Service for generating PDF resumes."""
    
    @staticmethod
    def export_resume_html(resume_data: Dict, output_path: str) -> bool:
        """
        Export resume as PDF using WeasyPrint (HTML to PDF).
        
        Args:
            resume_data: Dictionary with resume information
            output_path: Path to save PDF file
            
        Returns:
            True if successful, False otherwise
        """
        if not WEASYPRINT_AVAILABLE:
            current_app.logger.error("WeasyPrint not available for PDF export")
            return False
        
        try:
            # Create HTML template
            html_template = """
            <!DOCTYPE html>
            <html>
            <head>
                <meta charset="UTF-8">
                <style>
                    @page { size: letter; margin: 0.75in; }
                    body { font-family: 'Arial', sans-serif; font-size: 11pt; line-height: 1.4; color: #333; }
                    h1 { font-size: 24pt; margin-bottom: 5px; color: #2c3e50; }
                    h2 { font-size: 14pt; margin-top: 15px; margin-bottom: 8px; color: #34495e; border-bottom: 2px solid #3498db; padding-bottom: 3px; }
                    h3 { font-size: 12pt; margin-bottom: 3px; color: #2c3e50; }
                    .header { text-align: center; margin-bottom: 20px; }
                    .contact { text-align: center; font-size: 10pt; color: #555; margin-bottom: 15px; }
                    .section { margin-bottom: 15px; }
                    .job-title { font-weight: bold; font-size: 12pt; }
                    .company { font-style: italic; color: #555; }
                    .date { float: right; color: #777; font-size: 10pt; }
                    ul { margin: 5px 0; padding-left: 20px; }
                    li { margin-bottom: 3px; }
                    .skills { display: flex; flex-wrap: wrap; }
                    .skill-tag { background: #ecf0f1; padding: 4px 8px; margin: 3px; border-radius: 3px; font-size: 10pt; }
                </style>
            </head>
            <body>
                <div class="header">
                    <h1>{{ name }}</h1>
                    <div class="contact">
                        {% if email %}<span>{{ email }}</span> | {% endif %}
                        {% if phone %}<span>{{ phone }}</span> | {% endif %}
                        {% if location %}<span>{{ location }}</span>{% endif %}
                    </div>
                    {% if linkedin or github or portfolio %}
                        <div class="contact">
                            {% if linkedin %}<span>LinkedIn: {{ linkedin }}</span> {% endif %}
                            {% if github %}<span>GitHub: {{ github }}</span> {% endif %}
                            {% if portfolio %}<span>Portfolio: {{ portfolio }}</span>{% endif %}
                        </div>
                    {% endif %}
                </div>
                
                {% if summary %}
                <div class="section">
                    <h2>Professional Summary</h2>
                    <p>{{ summary }}</p>
                </div>
                {% endif %}
                
                {% if experience %}
                <div class="section">
                    <h2>Experience</h2>
                    {% for job in experience %}
                        <div style="margin-bottom: 12px;">
                            <div>
                                <span class="job-title">{{ job.title }}</span>
                                <span class="date">{{ job.duration }}</span>
                            </div>
                            <div class="company">{{ job.company }}</div>
                            <ul>
                                {% for resp in job.responsibilities %}
                                    <li>{{ resp }}</li>
                                {% endfor %}
                            </ul>
                        </div>
                    {% endfor %}
                </div>
                {% endif %}
                
                {% if education %}
                <div class="section">
                    <h2>Education</h2>
                    {% for edu in education %}
                        <div style="margin-bottom: 8px;">
                            <div>
                                <span class="job-title">{{ edu.degree }}</span>
                                <span class="date">{{ edu.year }}</span>
                            </div>
                            <div class="company">{{ edu.institution }}</div>
                            {% if edu.gpa %}<div>GPA: {{ edu.gpa }}</div>{% endif %}
                        </div>
                    {% endfor %}
                </div>
                {% endif %}
                
                {% if skills %}
                <div class="section">
                    <h2>Skills</h2>
                    <div class="skills">
                        {% for skill in skills %}
                            <span class="skill-tag">{{ skill }}</span>
                        {% endfor %}
                    </div>
                </div>
                {% endif %}
                
                {% if projects %}
                <div class="section">
                    <h2>Projects</h2>
                    {% for project in projects %}
                        <div style="margin-bottom: 10px;">
                            <h3>{{ project.name }}</h3>
                            <p>{{ project.description }}</p>
                            {% if project.technologies %}
                                <div><strong>Technologies:</strong> {{ project.technologies|join(', ') }}</div>
                            {% endif %}
                        </div>
                    {% endfor %}
                </div>
                {% endif %}
                
                {% if certifications %}
                <div class="section">
                    <h2>Certifications</h2>
                    <ul>
                        {% for cert in certifications %}
                            <li>{{ cert }}</li>
                        {% endfor %}
                    </ul>
                </div>
                {% endif %}
            </body>
            </html>
            """
            
            # Render HTML with data
            html_content = render_template_string(html_template, **resume_data)
            
            # Generate PDF
            HTML(string=html_content).write_pdf(output_path)
            
            return True
        
        except Exception as e:
            current_app.logger.error(f"PDF export error: {e}")
            return False
    
    @staticmethod
    def export_cover_letter_pdf(content: str, job_title: str, company_name: str, output_path: str) -> bool:
        """
        Export cover letter as PDF.
        
        Args:
            content: Cover letter content
            job_title: Job title
            company_name: Company name
            output_path: Output file path
            
        Returns:
            True if successful
        """
        if not REPORTLAB_AVAILABLE:
            current_app.logger.error("ReportLab not available")
            return False
        
        try:
            doc = SimpleDocTemplate(output_path, pagesize=letter,
                                  topMargin=1*inch, bottomMargin=1*inch,
                                  leftMargin=1*inch, rightMargin=1*inch)
            
            styles = getSampleStyleSheet()
            story = []
            
            # Date
            date_style = ParagraphStyle('Date', parent=styles['Normal'], alignment=TA_LEFT)
            story.append(Paragraph(datetime.now().strftime("%B %d, %Y"), date_style))
            story.append(Spacer(1, 0.3*inch))
            
            # Title
            title_style = ParagraphStyle('Title', parent=styles['Heading1'], 
                                        fontSize=16, alignment=TA_CENTER)
            story.append(Paragraph(f"Cover Letter", title_style))
            story.append(Paragraph(f"{job_title} at {company_name}", 
                                 ParagraphStyle('Subtitle', parent=styles['Normal'], 
                                              fontSize=12, alignment=TA_CENTER)))
            story.append(Spacer(1, 0.4*inch))
            
            # Content
            for paragraph in content.split('\n\n'):
                if paragraph.strip():
                    story.append(Paragraph(paragraph.strip(), styles['Normal']))
                    story.append(Spacer(1, 0.2*inch))
            
            doc.build(story)
            return True
        
        except Exception as e:
            current_app.logger.error(f"Cover letter PDF export error: {e}")
            return False


# Global instance
_pdf_exporter = None

def get_pdf_exporter() -> PDFExporter:
    """Get or create PDF exporter instance."""
    global _pdf_exporter
    if _pdf_exporter is None:
        _pdf_exporter = PDFExporter()
    return _pdf_exporter
