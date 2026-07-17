"""
AIResumeForge - Gemini AI Integration Service
Advanced AI-powered features using Google Gemini API
"""

import os
import json
from typing import Dict, List, Optional
import google.generativeai as genai
from flask import current_app

class GeminiAIService:
    """Service class for Gemini AI integration."""
    
    def __init__(self):
        """Initialize Gemini AI with API key."""
        api_key = current_app.config.get('GEMINI_API_KEY')
        if not api_key:
            raise ValueError("Gemini API key not configured")
        
        genai.configure(api_key=api_key)
        # Using gemini-pro
        self.model = genai.GenerativeModel('gemini-pro')
    
    def improve_resume_bullet_points(self, bullet_points: List[str], job_description: str = "") -> Dict:
        """
        Improve resume bullet points with action verbs and quantifiable achievements.
        
        Args:
            bullet_points: List of original bullet points
            job_description: Optional job description for context
            
        Returns:
            Dictionary with improved bullet points and explanations
        """
        prompt = f"""You are an expert resume writer and career coach. Improve the following resume bullet points:

Original Bullet Points:
{chr(10).join(f"- {bp}" for bp in bullet_points)}

{f"Target Job Description: {job_description}" if job_description else ""}

Instructions:
1. Start each bullet with strong action verbs (Developed, Implemented, Led, Achieved, etc.)
2. Add quantifiable metrics where possible (percentages, numbers, timeframes)
3. Use the STAR method (Situation, Task, Action, Result)
4. Make them impactful and results-focused
5. Keep them concise (1-2 lines max)
6. Ensure they're ATS-friendly with relevant keywords

Provide your response as a JSON object with this structure:
{{
    "improved_bullets": [
        {{
            "original": "original text",
            "improved": "improved text",
            "explanation": "why this is better"
        }}
    ],
    "overall_feedback": "general feedback on improvements"
}}
"""
        
        try:
            response = self.model.generate_content(prompt)
            # Parse JSON from response
            result_text = response.text.strip()
            # Remove markdown code blocks if present
            if result_text.startswith('```json'):
                result_text = result_text[7:]
            if result_text.startswith('```'):
                result_text = result_text[3:]
            if result_text.endswith('```'):
                result_text = result_text[:-3]
            
            return json.loads(result_text.strip())
        except Exception as e:
            current_app.logger.error(f"Gemini API error in improve_bullet_points: {str(e)}")
            return {
                "improved_bullets": [{"original": bp, "improved": bp, "explanation": "Error processing"} for bp in bullet_points],
                "overall_feedback": f"Error: {str(e)}"
            }
    
    def tailor_resume_to_job(self, resume_text: str, job_description: str, job_title: str) -> Dict:
        """
        Tailor resume content to match specific job description.
        
        Args:
            resume_text: Original resume text
            job_description: Target job description
            job_title: Target job title
            
        Returns:
            Dictionary with tailored resume sections
        """
        prompt = f"""You are an expert ATS optimization specialist. Tailor this resume for the following job:

Job Title: {job_title}

Job Description:
{job_description}

Current Resume:
{resume_text}

Instructions:
1. Identify key skills and keywords from the job description
2. Rewrite resume sections to naturally incorporate these keywords
3. Emphasize relevant experiences that match the job requirements
4. Adjust the professional summary/objective to target this role
5. Reorganize or rephrase skills to match job priorities
6. Maintain authenticity - don't add fake experiences
7. Keep the improved content professional and ATS-friendly

Provide response as JSON:
{{
    "tailored_summary": "improved professional summary",
    "tailored_experience": [
        {{
            "section": "experience title",
            "original": "original text",
            "tailored": "tailored text",
            "keywords_added": ["keyword1", "keyword2"]
        }}
    ],
    "tailored_skills": ["skill1", "skill2"],
    "optimization_notes": ["note1", "note2"],
    "match_score_improvement": "estimated improvement percentage"
}}
"""
        
        try:
            response = self.model.generate_content(prompt)
            result_text = response.text.strip()
            if result_text.startswith('```json'):
                result_text = result_text[7:]
            if result_text.startswith('```'):
                result_text = result_text[3:]
            if result_text.endswith('```'):
                result_text = result_text[:-3]
            
            return json.loads(result_text.strip())
        except Exception as e:
            current_app.logger.error(f"Gemini API error in tailor_resume: {str(e)}")
            return {"error": str(e)}
    
    def generate_cover_letter(
        self, 
        resume_text: str, 
        job_title: str, 
        company_name: str, 
        job_description: str,
        tone: str = "professional",
        additional_info: str = ""
    ) -> Dict:
        """
        Generate a tailored cover letter using AI.
        
        Args:
            resume_text: Candidate's resume text
            job_title: Target job title
            company_name: Target company name
            job_description: Job description
            tone: Desired tone (professional, friendly, formal, enthusiastic)
            additional_info: Additional points to include
            
        Returns:
            Dictionary with cover letter content
        """
        prompt = f"""You are an expert cover letter writer. Create a compelling, personalized cover letter:

Job Title: {job_title}
Company: {company_name}
Tone: {tone}

Job Description:
{job_description}

Candidate's Resume:
{resume_text}

{f"Additional Information: {additional_info}" if additional_info else ""}

Instructions:
1. Write a professional cover letter (3-4 paragraphs)
2. Opening: Show enthusiasm and explain why you're interested
3. Body: Highlight 2-3 key achievements from resume that match the role
4. Closing: Express interest in interview and thank them
5. Use specific examples and quantifiable achievements
6. Match the tone: {tone}
7. Keep it concise (300-400 words)
8. Make it personal and compelling
9. Include proper formatting with [Your Name], [Date] placeholders

Provide response as JSON:
{{
    "cover_letter": "full cover letter text with proper formatting",
    "key_highlights": ["highlight1", "highlight2", "highlight3"],
    "word_count": number,
    "suggestions": ["tip1", "tip2"]
}}
"""
        
        try:
            response = self.model.generate_content(prompt)
            result_text = response.text.strip()
            if result_text.startswith('```json'):
                result_text = result_text[7:]
            if result_text.startswith('```'):
                result_text = result_text[3:]
            if result_text.endswith('```'):
                result_text = result_text[:-3]
            
            return json.loads(result_text.strip())
        except Exception as e:
            current_app.logger.error(f"Gemini API error in generate_cover_letter: {str(e)}")
            return {"error": str(e)}
    
    def analyze_skill_gaps(self, resume_text: str, job_description: str) -> Dict:
        """
        Identify skill gaps between resume and job requirements.
        
        Args:
            resume_text: Candidate's resume text
            job_description: Target job description
            
        Returns:
            Dictionary with skill gap analysis
        """
        prompt = f"""You are a career development advisor. Analyze skill gaps:

Job Description:
{job_description}

Candidate's Resume:
{resume_text}

Instructions:
1. Identify required skills in the job description
2. Identify candidate's current skills from resume
3. Find missing skills (gap analysis)
4. Categorize gaps: Critical, Important, Nice-to-have
5. Suggest learning resources for each missing skill
6. Provide timeline estimates for learning each skill
7. Recommend online courses, certifications, or projects

Provide response as JSON:
{{
    "matched_skills": ["skill1", "skill2"],
    "skill_gaps": [
        {{
            "skill": "skill name",
            "importance": "Critical/Important/Nice-to-have",
            "current_level": "None/Beginner/Intermediate",
            "recommended_resources": [
                {{
                    "name": "resource name",
                    "type": "Course/Certification/Book/Project",
                    "url": "URL if available",
                    "estimated_time": "time to complete"
                }}
            ]
        }}
    ],
    "career_advice": "overall advice on bridging the gaps",
    "priority_skills": ["skill1", "skill2", "skill3"]
}}
"""
        
        try:
            response = self.model.generate_content(prompt)
            result_text = response.text.strip()
            if result_text.startswith('```json'):
                result_text = result_text[7:]
            if result_text.startswith('```'):
                result_text = result_text[3:]
            if result_text.endswith('```'):
                result_text = result_text[:-3]
            
            return json.loads(result_text.strip())
        except Exception as e:
            current_app.logger.error(f"Gemini API error in analyze_skill_gaps: {str(e)}")
            return {"error": str(e)}
    
    def suggest_career_paths(self, resume_text: str) -> Dict:
        """
        Suggest potential career paths based on resume.
        
        Args:
            resume_text: Candidate's resume text
            
        Returns:
            Dictionary with career path suggestions
        """
        prompt = f"""You are a career counselor. Analyze this resume and suggest career paths:

Resume:
{resume_text}

Instructions:
1. Identify candidate's core competencies and strengths
2. Suggest 5-7 suitable job roles they could pursue
3. Identify potential career progression paths
4. Suggest industries that align with their background
5. Recommend skills to develop for each path
6. Provide realistic timeline for transition

Provide response as JSON:
{{
    "current_profile": "brief summary of candidate's profile",
    "core_strengths": ["strength1", "strength2"],
    "recommended_roles": [
        {{
            "title": "job title",
            "match_score": 85,
            "reason": "why this role fits",
            "industries": ["industry1", "industry2"],
            "skills_to_develop": ["skill1", "skill2"],
            "transition_difficulty": "Easy/Moderate/Challenging",
            "estimated_timeline": "timeline"
        }}
    ],
    "career_progression": [
        {{
            "stage": "Current/Next/Future",
            "roles": ["role1", "role2"],
            "timeframe": "years"
        }}
    ],
    "industry_insights": ["insight1", "insight2"]
}}
"""
        
        try:
            response = self.model.generate_content(prompt)
            result_text = response.text.strip()
            if result_text.startswith('```json'):
                result_text = result_text[7:]
            if result_text.startswith('```'):
                result_text = result_text[3:]
            if result_text.endswith('```'):
                result_text = result_text[:-3]
            
            return json.loads(result_text.strip())
        except Exception as e:
            current_app.logger.error(f"Gemini API error in suggest_career_paths: {str(e)}")
            return {"error": str(e)}
    
    def extract_resume_entities(self, resume_text: str) -> Dict:
        """
        Extract structured information from resume text.
        
        Args:
            resume_text: Raw resume text
            
        Returns:
            Dictionary with extracted entities
        """
        prompt = f"""Extract structured information from this resume:

Resume:
{resume_text}

Extract and provide as JSON:
{{
    "personal_info": {{
        "name": "full name",
        "email": "email",
        "phone": "phone",
        "location": "location",
        "linkedin": "linkedin url",
        "github": "github url"
    }},
    "professional_summary": "summary text",
    "education": [
        {{
            "degree": "degree name",
            "institution": "institution name",
            "year": "graduation year",
            "gpa": "GPA if mentioned"
        }}
    ],
    "experience": [
        {{
            "title": "job title",
            "company": "company name",
            "duration": "duration",
            "responsibilities": ["resp1", "resp2"]
        }}
    ],
    "skills": {{
        "technical": ["skill1", "skill2"],
        "soft": ["skill1", "skill2"],
        "tools": ["tool1", "tool2"],
        "languages": ["lang1", "lang2"]
    }},
    "certifications": ["cert1", "cert2"],
    "projects": [
        {{
            "name": "project name",
            "description": "description",
            "technologies": ["tech1", "tech2"]
        }}
    ]
}}
"""
        
        try:
            response = self.model.generate_content(prompt)
            result_text = response.text.strip()
            if result_text.startswith('```json'):
                result_text = result_text[7:]
            if result_text.startswith('```'):
                result_text = result_text[3:]
            if result_text.endswith('```'):
                result_text = result_text[:-3]
            
            return json.loads(result_text.strip())
        except Exception as e:
            current_app.logger.error(f"Gemini API error in extract_entities: {str(e)}")
            return {"error": str(e)}

# Global instance
_gemini_service = None

def get_gemini_service() -> GeminiAIService:
    """Get or create Gemini AI service instance."""
    global _gemini_service
    if _gemini_service is None:
        _gemini_service = GeminiAIService()
    return _gemini_service
