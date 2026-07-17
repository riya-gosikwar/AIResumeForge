"""
AIResumeForge - ATS Scoring Engine
Advanced Applicant Tracking System scoring with keyword matching and semantic similarity
"""

import re
from typing import Dict, List, Tuple
from collections import Counter
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from flask import current_app

try:
    from sentence_transformers import SentenceTransformer
    SENTENCE_TRANSFORMERS_AVAILABLE = True
except ImportError:
    SENTENCE_TRANSFORMERS_AVAILABLE = False
    # current_app.logger.warning("sentence-transformers not available, using TF-IDF only")


class ATSScorer:
    """Advanced ATS scoring system with multiple scoring methods."""
    
    def __init__(self):
        """Initialize ATS scorer with semantic model if available."""
        self.semantic_model = None
        if SENTENCE_TRANSFORMERS_AVAILABLE:
            try:
                self.semantic_model = SentenceTransformer('all-MiniLM-L6-v2')
            except Exception as e:
                current_app.logger.error(f"Failed to load sentence transformer: {e}")
    
    def calculate_comprehensive_score(
        self, 
        resume_text: str, 
        job_description: str,
        resume_skills: List[str] = None
    ) -> Dict:
        """
        Calculate comprehensive ATS score with multiple components.
        
        Args:
            resume_text: Full resume text
            job_description: Job description text
            resume_skills: Optional list of extracted skills
            
        Returns:
            Dictionary with detailed scoring breakdown
        """
        # 1. Keyword Matching Score (40% weight)
        keyword_results = self._calculate_keyword_score(resume_text, job_description)
        keyword_score = keyword_results['score']
        
        # 2. Semantic Similarity Score (35% weight)
        semantic_score = self._calculate_semantic_score(resume_text, job_description)
        
        # 3. Structure & Format Score (15% weight)
        structure_score = self._calculate_structure_score(resume_text)
        
        # 4. Skills Match Score (10% weight)
        skills_score = self._calculate_skills_match(resume_text, job_description)
        
        # Calculate weighted overall score
        overall_score = (
            keyword_score * 0.40 +
            semantic_score * 0.35 +
            structure_score * 0.15 +
            skills_score * 0.10
        )
        
        # Extract matched and missing keywords
        matched_keywords = keyword_results['matched_keywords']
        missing_keywords = keyword_results['missing_keywords']
        
        # Generate recommendations
        recommendations = self._generate_recommendations(
            overall_score,
            keyword_score,
            semantic_score,
            missing_keywords
        )
        
        # Generate strengths and weaknesses
        strengths = []
        weaknesses = []
        
        if keyword_score >= 75:
            strengths.append("Excellent keyword alignment with job requirements")
        elif keyword_score >= 50:
            strengths.append("Good keyword coverage")
        else:
            weaknesses.append("Low keyword match - consider adding more relevant terms")
        
        if semantic_score >= 75:
            strengths.append("Strong semantic relevance to job description")
        elif semantic_score < 50:
            weaknesses.append("Content relevance could be improved")
        
        if structure_score >= 75:
            strengths.append("Well-structured and organized resume format")
        elif structure_score < 50:
            weaknesses.append("Resume structure needs improvement")
        
        if skills_score >= 75:
            strengths.append("Technical skills well-aligned with requirements")
        elif skills_score < 50:
            weaknesses.append("Missing key technical skills")
        
        if overall_score >= 75:
            strengths.append("Overall excellent match for this position")
        
        return {
            'overall_score': round(overall_score, 2),
            'keyword_score': round(keyword_score, 2),
            'semantic_score': round(semantic_score, 2),
            'structure_score': round(structure_score, 2),
            'skills_score': round(skills_score, 2),
            'matched_keywords': matched_keywords,
            'missing_keywords': missing_keywords,
            'total_keywords_in_jd': keyword_results['total_keywords'],
            'matched_count': len(matched_keywords),
            'missing_count': len(missing_keywords),
            'recommendations': recommendations,
            'strengths': strengths,
            'weaknesses': weaknesses,
            'score_breakdown': {
                'keyword': {'score': keyword_score, 'weight': '40%'},
                'semantic': {'score': semantic_score, 'weight': '35%'},
                'structure': {'score': structure_score, 'weight': '15%'},
                'skills': {'score': skills_score, 'weight': '10%'}
            }
        }
    
    def _calculate_keyword_score(self, resume_text: str, job_description: str) -> Dict:
        """
        Calculate keyword matching score between resume and job description.
        
        Returns:
            Dictionary with score and keyword details
        """
        # Extract important keywords from job description
        jd_keywords = self._extract_keywords(job_description)
        resume_text_lower = resume_text.lower()
        
        matched_keywords = []
        missing_keywords = []
        
        for keyword in jd_keywords:
            if re.search(r'\b' + re.escape(keyword.lower()) + r'\b', resume_text_lower):
                matched_keywords.append(keyword)
            else:
                missing_keywords.append(keyword)
        
        # Calculate score
        if len(jd_keywords) > 0:
            score = (len(matched_keywords) / len(jd_keywords)) * 100
        else:
            score = 0
        
        return {
            'score': score,
            'matched_keywords': matched_keywords,
            'missing_keywords': missing_keywords,
            'total_keywords': len(jd_keywords)
        }
    
    def _extract_keywords(self, text: str, top_n: int = 30) -> List[str]:
        """
        Extract important keywords from text using TF-IDF.
        
        Args:
            text: Input text
            top_n: Number of top keywords to extract
            
        Returns:
            List of important keywords
        """
        # Common stop words to ignore
        stop_words = {
            'the', 'be', 'to', 'of', 'and', 'a', 'in', 'that', 'have', 'i',
            'it', 'for', 'not', 'on', 'with', 'he', 'as', 'you', 'do', 'at',
            'this', 'but', 'his', 'by', 'from', 'they', 'we', 'say', 'her', 'she',
            'or', 'an', 'will', 'my', 'one', 'all', 'would', 'there', 'their',
            'is', 'are', 'was', 'were', 'been', 'has', 'had', 'can', 'may', 'must'
        }
        
        # Tokenize and filter
        words = re.findall(r'\b[a-zA-Z]+\b', text.lower())
        filtered_words = [w for w in words if w not in stop_words and len(w) > 2]
        
        # Count frequency
        word_freq = Counter(filtered_words)
        
        # Get top keywords
        top_keywords = [word for word, count in word_freq.most_common(top_n)]
        
        return top_keywords
    
    def _calculate_semantic_score(self, resume_text: str, job_description: str) -> float:
        """
        Calculate semantic similarity between resume and job description.
        
        Uses sentence transformers if available, otherwise falls back to TF-IDF.
        
        Returns:
            Similarity score (0-100)
        """
        if self.semantic_model:
            try:
                # Use sentence transformers for semantic similarity
                resume_embedding = self.semantic_model.encode([resume_text])[0]
                jd_embedding = self.semantic_model.encode([job_description])[0]
                
                # Calculate cosine similarity
                similarity = np.dot(resume_embedding, jd_embedding) / (
                    np.linalg.norm(resume_embedding) * np.linalg.norm(jd_embedding)
                )
                
                return float(similarity * 100)
            except Exception as e:
                current_app.logger.error(f"Semantic scoring error: {e}")
        
        # Fallback to TF-IDF
        return self._calculate_tfidf_similarity(resume_text, job_description)
    
    def _calculate_tfidf_similarity(self, resume_text: str, job_description: str) -> float:
        """
        Calculate TF-IDF based similarity (fallback method).
        
        Returns:
            Similarity score (0-100)
        """
        try:
            vectorizer = TfidfVectorizer(stop_words='english', max_features=500)
            tfidf_matrix = vectorizer.fit_transform([resume_text, job_description])
            similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
            return float(similarity * 100)
        except Exception as e:
            current_app.logger.error(f"TF-IDF similarity error: {e}")
            return 50.0  # Default score
    
    def _calculate_structure_score(self, resume_text: str) -> float:
        """
        Evaluate resume structure and formatting.
        
        Checks for:
        - Proper sections
        - Contact information
        - Bullet points
        - Length
        
        Returns:
            Structure score (0-100)
        """
        score = 0
        text_lower = resume_text.lower()
        
        # Check for common resume sections (20 points each)
        sections = ['experience', 'education', 'skills', 'summary', 'objective']
        for section in sections:
            if section in text_lower:
                score += 15
        
        # Check for contact info (10 points)
        if re.search(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', resume_text):
            score += 10
        
        # Check for phone number (5 points)
        if re.search(r'\b\d{3}[-.\s]?\d{3}[-.\s]?\d{4}\b', resume_text):
            score += 5
        
        # Check for bullet points (10 points)
        if '•' in resume_text or '-' in resume_text or '*' in resume_text:
            score += 10
        
        # Check length (optimal: 400-1000 words)
        word_count = len(resume_text.split())
        if 400 <= word_count <= 1500:
            score += 15
        elif word_count > 200:
            score += 10
        
        return min(score, 100)
    
    def _calculate_skills_match(self, resume_text: str, job_description: str) -> float:
        """
        Calculate how well resume skills match job requirements.
        
        Returns:
            Skills match score (0-100)
        """
        # Extract potential skills (words in title case or all caps)
        resume_skills = set(re.findall(r'\b[A-Z][a-z]+\b|\b[A-Z]{2,}\b', resume_text))
        jd_skills = set(re.findall(r'\b[A-Z][a-z]+\b|\b[A-Z]{2,}\b', job_description))
        
        if not jd_skills:
            return 50.0  # Default if no skills detected
        
        matched_skills = resume_skills.intersection(jd_skills)
        score = (len(matched_skills) / len(jd_skills)) * 100
        
        return min(score, 100)
    
    def _generate_recommendations(
        self,
        overall_score: float,
        keyword_score: float,
        semantic_score: float,
        missing_keywords: List[str]
    ) -> List[str]:
        """Generate actionable recommendations based on scores."""
        recommendations = []
        
        if overall_score < 60:
            recommendations.append("Your resume needs significant improvement to pass ATS systems.")
        elif overall_score < 75:
            recommendations.append("Your resume is decent but has room for improvement.")
        else:
            recommendations.append("Great job! Your resume is well-optimized for ATS.")
        
        if keyword_score < 50:
            recommendations.append(
                f"Add more relevant keywords from the job description. "
                f"Missing {len(missing_keywords)} important keywords."
            )
            if missing_keywords[:5]:
                recommendations.append(
                    f"High-priority keywords to add: {', '.join(missing_keywords[:5])}"
                )
        
        if semantic_score < 60:
            recommendations.append(
                "Tailor your resume content to better match the job requirements. "
                "Focus on relevant experiences and skills."
            )
        
        recommendations.append(
            "Use action verbs and quantify achievements wherever possible."
        )
        
        return recommendations


# Global instance
_ats_scorer = None

def get_ats_scorer() -> ATSScorer:
    """Get or create ATS scorer instance."""
    global _ats_scorer
    if _ats_scorer is None:
        _ats_scorer = ATSScorer()
    return _ats_scorer
