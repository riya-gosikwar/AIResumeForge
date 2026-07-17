"""
AIResumeForge - Resume Parser Service
Extract text and structured data from PDF and DOCX files
"""

import os
import re
from typing import Dict, Optional, List
import pdfplumber
import fitz  # PyMuPDF
from docx import Document
from flask import current_app

class ResumeParser:
    """Service for parsing resume files and extracting text."""
    
    @staticmethod
    def extract_text_from_pdf(file_path: str) -> str:
        """
        Extract text from PDF file using multiple methods for reliability.
        
        Args:
            file_path: Path to PDF file
            
        Returns:
            Extracted text content
        """
        text = ""
        
        try:
            # Method 1: pdfplumber (better for structured PDFs)
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
            
            # If pdfplumber didn't extract much, try PyMuPDF
            if len(text.strip()) < 100:
                text = ""
                doc = fitz.open(file_path)
                for page in doc:
                    text += page.get_text() + "\n"
                doc.close()
            
            return text.strip()
        
        except Exception as e:
            current_app.logger.error(f"Error extracting text from PDF: {str(e)}")
            # Fallback to PyMuPDF
            try:
                doc = fitz.open(file_path)
                text = ""
                for page in doc:
                    text += page.get_text() + "\n"
                doc.close()
                return text.strip()
            except Exception as fallback_error:
                current_app.logger.error(f"Fallback PDF extraction failed: {str(fallback_error)}")
                return ""
    
    @staticmethod
    def extract_text_from_docx(file_path: str) -> str:
        """
        Extract text from DOCX file.
        
        Args:
            file_path: Path to DOCX file
            
        Returns:
            Extracted text content
        """
        try:
            doc = Document(file_path)
            text = []
            
            # Extract from paragraphs
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    text.append(paragraph.text)
            
            # Extract from tables
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        if cell.text.strip():
                            text.append(cell.text)
            
            return "\n".join(text)
        
        except Exception as e:
            current_app.logger.error(f"Error extracting text from DOCX: {str(e)}")
            return ""
    
    @classmethod
    def parse_resume(cls, file_path: str, file_type: str) -> Dict:
        """
        Parse resume file and extract text.
        
        Args:
            file_path: Path to resume file
            file_type: File extension ('pdf' or 'docx')
            
        Returns:
            Dictionary with extracted text and metadata
        """
        if file_type.lower() == 'pdf':
            text = cls.extract_text_from_pdf(file_path)
        elif file_type.lower() in ['docx', 'doc']:
            text = cls.extract_text_from_docx(file_path)
        else:
            raise ValueError(f"Unsupported file type: {file_type}")
        
        # Basic entity extraction
        entities = cls.extract_basic_entities(text)
        
        return {
            'text': text,
            'entities': entities,
            'word_count': len(text.split()),
            'char_count': len(text)
        }
    
    @staticmethod
    def extract_basic_entities(text: str) -> Dict:
        """
        Extract basic entities from resume text using regex patterns.
        
        Args:
            text: Resume text
            
        Returns:
            Dictionary with extracted entities
        """
        entities = {
            'email': None,
            'phone': None,
            'linkedin': None,
            'github': None,
            'urls': []
        }
        
        # Email regex
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        emails = re.findall(email_pattern, text)
        if emails:
            entities['email'] = emails[0]
        
        # Phone regex (various formats)
        phone_patterns = [
            r'\b\d{3}[-.\s]?\d{3}[-.\s]?\d{4}\b',  # 123-456-7890
            r'\b\(\d{3}\)\s?\d{3}[-.\s]?\d{4}\b',  # (123) 456-7890
            r'\b\d{10}\b'  # 1234567890
        ]
        for pattern in phone_patterns:
            phones = re.findall(pattern, text)
            if phones:
                entities['phone'] = phones[0]
                break
        
        # LinkedIn
        linkedin_pattern = r'linkedin\.com/in/[\w-]+'
        linkedins = re.findall(linkedin_pattern, text, re.IGNORECASE)
        if linkedins:
            entities['linkedin'] = 'https://' + linkedins[0]
        
        # GitHub
        github_pattern = r'github\.com/[\w-]+'
        githubs = re.findall(github_pattern, text, re.IGNORECASE)
        if githubs:
            entities['github'] = 'https://' + githubs[0]
        
        # URLs
        url_pattern = r'https?://[^\s]+'
        urls = re.findall(url_pattern, text)
        entities['urls'] = urls
        
        return entities
    
    @staticmethod
    def extract_skills_simple(text: str, skill_database: Optional[List[str]] = None) -> List[str]:
        """
        Simple skill extraction by matching against a skill database.
        
        Args:
            text: Resume text
            skill_database: List of known skills to search for
            
        Returns:
            List of found skills
        """
        if skill_database is None:
            # Default skill database (expand this in production)
            skill_database = [
                # Programming Languages
                'Python', 'Java', 'JavaScript', 'C++', 'C#', 'Ruby', 'PHP', 'Swift',
                'Kotlin', 'Go', 'Rust', 'TypeScript', 'SQL', 'R', 'MATLAB',
                
                # Web Technologies
                'HTML', 'CSS', 'React', 'Angular', 'Vue.js', 'Node.js', 'Express',
                'Django', 'Flask', 'Spring', 'ASP.NET', 'Laravel', 'Next.js',
                
                # Databases
                'MySQL', 'PostgreSQL', 'MongoDB', 'Redis', 'Oracle', 'SQL Server',
                'Cassandra', 'DynamoDB', 'Firebase', 'SQLite',
                
                # Cloud & DevOps
                'AWS', 'Azure', 'Google Cloud', 'Docker', 'Kubernetes', 'Jenkins',
                'Git', 'GitHub', 'GitLab', 'CI/CD', 'Terraform', 'Ansible',
                
                # Data Science & ML
                'Machine Learning', 'Deep Learning', 'TensorFlow', 'PyTorch', 'Scikit-learn',
                'Pandas', 'NumPy', 'Data Analysis', 'Statistics', 'NLP', 'Computer Vision',
                
                # Tools & Frameworks
                'Agile', 'Scrum', 'JIRA', 'REST API', 'GraphQL', 'Microservices',
                'Linux', 'Unix', 'Windows Server', 'Bash', 'PowerShell',
                
                # Soft Skills
                'Leadership', 'Communication', 'Problem Solving', 'Teamwork',
                'Project Management', 'Analytical', 'Critical Thinking'
            ]
        
        text_lower = text.lower()
        found_skills = []
        
        for skill in skill_database:
            # Case-insensitive search with word boundaries
            if re.search(r'\b' + re.escape(skill.lower()) + r'\b', text_lower):
                found_skills.append(skill)
        
        return found_skills
