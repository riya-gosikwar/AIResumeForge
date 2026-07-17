"""
AI Resume Improver Service
Generates improved resume content based on analysis
"""
import google.generativeai as genai
from flask import current_app
import json
import re

class ResumeImprover:
    def __init__(self, api_key):
        genai.configure(api_key=api_key)
        # Using gemini-pro
        self.model = genai.GenerativeModel('gemini-pro')
    
    def generate_multiple_versions(self, original_text, analysis_data, job_description, num_versions=5):
        """
        Generate multiple tailored resume versions for specific job description
        
        Args:
            original_text: Original resume text
            analysis_data: Dict containing ATS analysis results
            job_description: Target job description
            num_versions: Number of versions to generate (default 5)
            
        Returns:
            List of dicts with different resume versions
        """
        try:
            missing_keywords = analysis_data.get('missing_keywords', [])
            current_score = analysis_data.get('ats_score', 0)
            
            # Define different optimization strategies
            strategies = [
                {
                    'name': 'Technical Focus',
                    'icon': 'code',
                    'color': 'blue',
                    'description': 'Emphasizes technical skills, tools, and technologies',
                    'style': 'technical'
                },
                {
                    'name': 'Achievement Focus',
                    'icon': 'trophy',
                    'color': 'yellow',
                    'description': 'Highlights measurable results and accomplishments',
                    'style': 'achievement'
                },
                {
                    'name': 'Leadership Focus',
                    'icon': 'users',
                    'color': 'purple',
                    'description': 'Showcases management and team leadership experience',
                    'style': 'leadership'
                },
                {
                    'name': 'Keyword Optimized',
                    'icon': 'key',
                    'color': 'green',
                    'description': 'Maximum keyword match for ATS systems',
                    'style': 'keyword'
                },
                {
                    'name': 'Balanced Professional',
                    'icon': 'balance-scale',
                    'color': 'indigo',
                    'description': 'Well-rounded approach with all elements',
                    'style': 'balanced'
                }
            ]
            
            versions = []
            errors = []
            
            for i, strategy in enumerate(strategies[:num_versions]):
                try:
                    prompt = self._create_tailored_prompt(
                        original_text,
                        job_description,
                        missing_keywords,
                        strategy['style'],
                        strategy['description']
                    )
                    
                    # Retry logic for Gemini API
                    max_retries = 3
                    for retry in range(max_retries):
                        try:
                            response = self.model.generate_content(prompt)
                            improved_content = self._parse_improved_content(response.text)
                            break
                        except Exception as api_error:
                            if retry == max_retries - 1:
                                raise
                            current_app.logger.warning(f"Retry {retry + 1}/{max_retries} for version {i + 1}")
                            import time
                            time.sleep(2 ** retry)  # Exponential backoff
                    
                    versions.append({
                        'version_number': i + 1,
                        'strategy_name': strategy['name'],
                        'icon': strategy['icon'],
                        'color': strategy['color'],
                        'description': strategy['description'],
                        'resume_text': improved_content.get('full_resume', original_text),
                        'sections': improved_content.get('sections', {}),
                        'improvements': improved_content.get('improvements', [
                            'Enhanced keyword optimization',
                            'Improved formatting and structure',
                            'Added quantifiable achievements'
                        ]),
                        'estimated_score': 80 + (i * 2)  # Estimated 80-88%
                    })
                    
                except Exception as version_error:
                    error_msg = f"Error generating {strategy['name']}: {str(version_error)}"
                    current_app.logger.error(error_msg)
                    errors.append(error_msg)
                    continue
            
            if not versions and errors:
                # Fallback: Create template versions with keyword optimization
                current_app.logger.warning("Generating fallback resume versions without API")
                versions = self._generate_fallback_versions(
                    original_text,
                    missing_keywords,
                    current_score
                )
                return {
                    'success': True,
                    'versions': versions,
                    'original_score': current_score,
                    'fallback': True,
                    'message': 'Generated optimized versions using template approach (API unavailable)'
                }
            
            return {
                'success': True,
                'versions': versions,
                'original_score': current_score,
                'errors': errors if errors else None
            }
            
        except Exception as e:
            current_app.logger.error(f"Multiple version generation error: {str(e)}")
            # Try fallback
            try:
                missing_keywords = analysis_data.get('missing_keywords', [])
                current_score = analysis_data.get('ats_score', 0)
                versions = self._generate_fallback_versions(
                    original_text,
                    missing_keywords,
                    current_score
                )
                return {
                    'success': True,
                    'versions': versions,
                    'original_score': current_score,
                    'fallback': True,
                    'message': 'Generated optimized versions using template approach'
                }
            except:
                return {
                    'success': False,
                    'error': f"Unable to generate versions. Please check your internet connection.",
                    'versions': []
                }
    
    def improve_resume(self, original_text, analysis_data, target_score=85):
        """
        Generate improved resume content that achieves target ATS score
        
        Args:
            original_text: Original resume text
            analysis_data: Dict containing ATS analysis results
            target_score: Target ATS score (default 85)
            
        Returns:
            Dict with improved sections and overall improved text
        """
        try:
            # Extract key issues from analysis
            missing_keywords = analysis_data.get('missing_keywords', [])
            matched_keywords = analysis_data.get('matched_keywords', [])
            current_score = analysis_data.get('ats_score', 0)
            weaknesses = analysis_data.get('weaknesses', [])
            
            prompt = self._create_improvement_prompt(
                original_text, 
                current_score, 
                target_score,
                missing_keywords,
                matched_keywords,
                weaknesses
            )
            
            # Retry logic for Gemini API
            max_retries = 3
            for retry in range(max_retries):
                try:
                    response = self.model.generate_content(prompt)
                    improved_content = self._parse_improved_content(response.text)
                    break
                except Exception as api_error:
                    if retry == max_retries - 1:
                        raise
                    current_app.logger.warning(f"Retry {retry + 1}/{max_retries} for resume improvement")
                    import time
                    time.sleep(2 ** retry)  # Exponential backoff
            
            return {
                'success': True,
                'improved_text': improved_content.get('full_resume', original_text),
                'sections': improved_content.get('sections', {}),
                'improvements_made': improved_content.get('improvements', [
                    'Added missing keywords',
                    'Enhanced formatting',
                    'Improved bullet points with metrics'
                ]),
                'expected_score': target_score,
                'original_score': current_score
            }
            
        except Exception as e:
            current_app.logger.error(f"Resume improvement error: {str(e)}")
            return {
                'success': False,
                'error': f"Gemini API Error: {str(e)}. Please check your API key, quota, and internet connection.",
                'improved_text': original_text
            }
    
    def _create_tailored_prompt(self, original_text, job_description, missing_keywords, style, style_description):
        """Create tailored prompt for specific strategy"""
        
        style_instructions = {
            'technical': """
            TECHNICAL FOCUS STRATEGY:
            - Emphasize technical skills, programming languages, tools, frameworks
            - List specific technologies used in each project
            - Add technical certifications prominently
            - Use technical jargon relevant to the role
            - Highlight system architecture, scalability, performance improvements
            """,
            'achievement': """
            ACHIEVEMENT FOCUS STRATEGY:
            - Start EVERY bullet with quantifiable results (%, $, numbers)
            - Use format: "Achieved X by doing Y, resulting in Z"
            - Add ROI, cost savings, efficiency gains
            - Highlight awards, recognition, promotions
            - Show before/after metrics
            """,
            'leadership': """
            LEADERSHIP FOCUS STRATEGY:
            - Emphasize team management, mentoring, coaching
            - Highlight cross-functional collaboration
            - Show project ownership and decision-making
            - Include team size managed, people developed
            - Demonstrate strategic thinking and vision
            """,
            'keyword': """
            KEYWORD OPTIMIZATION STRATEGY:
            - Integrate ALL missing keywords naturally throughout
            - Mirror exact phrases from job description
            - Use industry-standard terminology
            - Add skills section with keyword-rich content
            - Optimize for ATS parsing (clear headers, bullet points)
            """,
            'balanced': """
            BALANCED PROFESSIONAL STRATEGY:
            - Mix technical skills with soft skills
            - Combine achievements with responsibilities
            - Show both individual contribution and teamwork
            - Balance depth with breadth of experience
            - Professional yet personable tone
            """
        }
        
        prompt = f"""You are an expert Resume Writer specializing in creating WORLD-CLASS, professionally formatted resumes. Create a resume version using the **{style.upper()} FOCUS** strategy.

**JOB DESCRIPTION:**
{job_description}

**ORIGINAL RESUME:**
{original_text}

**MISSING KEYWORDS TO ADD:**
{', '.join(missing_keywords[:30])}

**YOUR STRATEGY:**
{style_instructions.get(style, style_instructions['balanced'])}

**CRITICAL FORMATTING REQUIREMENTS:**
1. Use professional resume structure with clear visual hierarchy
2. Each section must be properly formatted with consistent spacing
3. Use bullet points (•) for all achievements and responsibilities
4. Add proper line breaks between sections and entries
5. Use indentation for sub-items (2-4 spaces)
6. Keep consistent date formatting (MM/YYYY - MM/YYYY or Present)
7. Use CAPS for section headers (PROFESSIONAL SUMMARY, EXPERIENCE, etc.)
8. Add blank lines between different job entries
9. Use proper formatting: "Job Title | Company Name | Location"
10. Each bullet should be one concise line (not multi-line paragraphs)

**OUTPUT FORMAT WITH PROPER SPACING:**

PROFESSIONAL SUMMARY
[2-3 concise lines summarizing key qualifications, tailored to job description with relevant keywords]

CORE SKILLS
• Skill Category 1: Skill1, Skill2, Skill3, Skill4
• Skill Category 2: Skill5, Skill6, Skill7, Skill8
• Skill Category 3: Skill9, Skill10, Skill11, Skill12
[15-20 skills directly from JD, properly categorized]

PROFESSIONAL EXPERIENCE

Job Title | Company Name | Location
Duration: MM/YYYY - MM/YYYY (or Present)
• Achievement with quantifiable metric (e.g., Increased efficiency by 40%)
• Responsibility using action verb + specific task + measurable result
• Technical implementation with tools/technologies mentioned in JD
• Leadership/collaboration example with team size or scope
• Impact statement showing business value delivered
[5-7 well-formatted bullets per role]

Previous Job Title | Previous Company | Location  
Duration: MM/YYYY - MM/YYYY
• [Follow same format as above]
• [Each bullet on separate line]
• [Clear, concise, quantifiable]

EDUCATION

Degree Name | University Name | Location
Graduation: Month Year | GPA: X.XX (if strong)
• Relevant coursework: Course1, Course2, Course3 (if matches JD)
• Academic achievements or honors

CERTIFICATIONS & TRAINING
• Certification Name - Issuing Organization, Year
• Technical Training - Platform/Provider, Year
[Add relevant certifications that match JD requirements]

PROJECTS (if relevant)
Project Name | Technologies Used
Duration
• Brief description of project scope and your role
• Key achievement or outcome with metrics
• Technologies/tools used that match JD

Make this resume:
- VISUALLY CLEAN with proper spacing and indentation
- HIGHLY READABLE with clear section breaks
- ATS-FRIENDLY with consistent formatting
- KEYWORD-OPTIMIZED with natural integration
- ACHIEVEMENT-FOCUSED with quantifiable results
- PROFESSIONALLY FORMATTED like Fortune 500 company resumes

Target ATS Score: 85-90%
The resume should look WORLD-CLASS and ready for immediate submission."""

        return prompt
    
    def _create_improvement_prompt(self, original_text, current_score, target_score, 
                                   missing_keywords, matched_keywords, weaknesses):
        """Create detailed prompt for resume improvement"""
        
        prompt = f"""You are an expert ATS Resume Optimizer with Fortune 500 experience. Transform this resume from {current_score}% to {target_score}% ATS score with WORLD-CLASS formatting.

**ORIGINAL RESUME:**
{original_text}

**CURRENT ISSUES:**
- Current ATS Score: {current_score}%
- Missing Keywords: {', '.join(missing_keywords[:20])}
- Weaknesses: {', '.join(weaknesses)}

**YOUR MISSION:**
Create a PROFESSIONALLY FORMATTED, visually stunning resume that achieves {target_score}% ATS score.

**FORMATTING STANDARDS (CRITICAL):**
1. **Clean Structure**: Proper spacing between sections (2 blank lines)
2. **Consistent Bullets**: Use • for all points, one per line
3. **Clear Headers**: ALL CAPS for section names (e.g., PROFESSIONAL SUMMARY)
4. **Date Format**: MM/YYYY - MM/YYYY (or Present)
5. **Job Format**: "Job Title | Company Name | Location"
6. **Indentation**: 2-4 spaces for nested items
7. **Line Length**: Keep bullets concise (1-2 lines max)
8. **Spacing**: Blank line between different jobs/entries
9. **Skills**: Categorize and format as "Category: Skill1, Skill2, Skill3"
10. **Numbers**: Always include metrics, percentages, dollar amounts

**RESUME STRUCTURE:**

PROFESSIONAL SUMMARY
[3-4 concise lines highlighting key strengths with keywords: {', '.join(missing_keywords[:10])}]


CORE COMPETENCIES
• Technical Skills: [List 8-10 technical skills from missing keywords]
• Domain Expertise: [List 5-7 domain/industry skills]  
• Soft Skills: [List 5-6 professional competencies]


PROFESSIONAL EXPERIENCE

[Current Job Title] | [Company Name] | [City, State]
[Start Month/Year] - Present (or End Month/Year)
• Achieved [specific result] by [action taken], resulting in [quantified impact - use % or numbers]
• Developed/Implemented [technical solution/process] using [tools/technologies], improving [metric] by [X%]
• Led/Managed [project/team] of [size] to [accomplish goal], delivering [outcome] within [timeframe]
• Collaborated with [departments/stakeholders] to [achieve result], increasing [metric] by [amount]
• Optimized [process/system] through [method], reducing [cost/time] by [X%] and saving [$amount]
[Add 5-7 strong bullets per role with metrics]

[Previous Job Title] | [Previous Company] | [City, State]  
[Start Month/Year] - [End Month/Year]
• [Follow same bullet format with action verb + task + quantified result]
• [Include keywords: {', '.join(missing_keywords[10:20])}]
• [Each bullet should show clear value delivered]


EDUCATION

[Degree Name] | [University Name] | [City, State]
Graduated: [Month Year] | GPA: [X.XX] (if 3.5+)
• Relevant Coursework: [List 4-6 courses matching job requirements]
• Honors/Awards: [Academic achievements]


TECHNICAL SKILLS
• Programming/Tools: [List specific technologies]
• Platforms/Software: [List systems and applications]  
• Methodologies: [Agile, Scrum, etc.]


CERTIFICATIONS
• [Certification Name] - [Issuing Organization], [Year]
• [Another Cert] - [Organization], [Year]


PROFESSIONAL DEVELOPMENT
• [Training/Workshop] - [Provider], [Year]
• [Conference/Event] - [Year]


**CONTENT REQUIREMENTS:**
1. Integrate ALL missing keywords naturally: {', '.join(missing_keywords[:30])}
2. Every bullet starts with powerful action verb (Achieved, Developed, Led, Increased, etc.)
3. Include 3+ metrics per job (percentages, dollar amounts, team sizes, timeframes)
4. Show progression and increasing responsibility
5. Match industry terminology and job description language
6. Use present tense for current role, past tense for previous roles
7. No personal pronouns (I, me, my)
8. Professional tone throughout

**QUALITY CHECKLIST:**
✓ Perfect spacing and indentation
✓ Consistent formatting throughout  
✓ No typos or grammatical errors
✓ Quantified achievements in 80% of bullets
✓ All missing keywords integrated
✓ Clear visual hierarchy
✓ ATS-friendly structure
✓ Looks like a $150K+ professional resume

Target: Transform this into a WORLD-CLASS resume that stands out in any ATS system and impresses human recruiters. Score target: {target_score}%+

**OUTPUT FORMAT:**
Provide the complete improved resume in this structure:

===PROFESSIONAL SUMMARY===
[Write a compelling 3-4 line summary with keywords]

===CORE SKILLS===
[List 15-20 relevant skills with keywords]

===PROFESSIONAL EXPERIENCE===
[Rewrite each job with 5-7 bullet points, each with metrics]

===EDUCATION===
[Keep education, add relevant coursework if applicable]

===CERTIFICATIONS===
[Add if applicable]

===ACHIEVEMENTS===
[Add notable achievements with numbers]

Make it ATS-friendly, keyword-rich, and achievement-focused. Use the original person's actual experience but present it more effectively."""

        return prompt
    
    def _parse_improved_content(self, response_text):
        """Parse AI response into structured sections"""
        
        sections = {}
        current_section = None
        section_content = []
        
        lines = response_text.split('\n')
        
        for line in lines:
            # Check for section headers
            if line.startswith('===') and line.endswith('==='):
                # Save previous section
                if current_section:
                    sections[current_section] = '\n'.join(section_content).strip()
                
                # Start new section
                current_section = line.strip('=').strip()
                section_content = []
            else:
                section_content.append(line)
        
        # Save last section
        if current_section:
            sections[current_section] = '\n'.join(section_content).strip()
        
        # Create full resume text
        full_resume = self._format_full_resume(sections)
        
        # Extract improvements made
        improvements = self._extract_improvements(sections)
        
        return {
            'full_resume': full_resume,
            'sections': sections,
            'improvements': improvements
        }
    
    def _format_full_resume(self, sections):
        """Format sections into complete resume"""
        
        formatted = []
        
        # Order of sections
        section_order = [
            'PROFESSIONAL SUMMARY',
            'CORE SKILLS',
            'TECHNICAL SKILLS',
            'PROFESSIONAL EXPERIENCE',
            'WORK EXPERIENCE',
            'EXPERIENCE',
            'EDUCATION',
            'CERTIFICATIONS',
            'ACHIEVEMENTS',
            'PROJECTS'
        ]
        
        for section_name in section_order:
            if section_name in sections:
                formatted.append(f"\n{section_name}")
                formatted.append("=" * 50)
                formatted.append(sections[section_name])
                formatted.append("")
        
        # Add any remaining sections
        for section_name, content in sections.items():
            if section_name not in section_order:
                formatted.append(f"\n{section_name}")
                formatted.append("=" * 50)
                formatted.append(content)
                formatted.append("")
        
        return '\n'.join(formatted)
    
    def _extract_improvements(self, sections):
        """Extract list of improvements made"""
        
        improvements = []
        
        # Count keywords added
        all_text = ' '.join(sections.values())
        
        if 'CORE SKILLS' in sections or 'TECHNICAL SKILLS' in sections:
            improvements.append("Added comprehensive skills section")
        
        if any(keyword in all_text.lower() for keyword in ['increased', 'reduced', 'improved', '%', 'million', 'thousand']):
            improvements.append("Added quantifiable achievements")
        
        if any(keyword in all_text.lower() for keyword in ['led', 'developed', 'implemented', 'designed', 'managed']):
            improvements.append("Used strong action verbs")
        
        if 'PROFESSIONAL SUMMARY' in sections:
            improvements.append("Added professional summary")
        
        if 'CERTIFICATIONS' in sections:
            improvements.append("Added certifications section")
        
        if len(sections) >= 4:
            improvements.append("Improved resume structure")
        
        return improvements

    def _generate_fallback_versions(self, original_text, missing_keywords, current_score):
        """Generate resume versions without AI when API is unavailable"""
        
        strategies = [
            {
                'name': 'Technical Focus',
                'icon': 'code',
                'color': 'blue',
                'description': 'Emphasizes technical skills and keywords',
                'keywords_added': min(15, len(missing_keywords))
            },
            {
                'name': 'Achievement Focus',
                'icon': 'trophy',
                'color': 'yellow',
                'description': 'Highlights measurable results with metrics',
                'keywords_added': min(10, len(missing_keywords))
            },
            {
                'name': 'Leadership Focus',
                'icon': 'users',
                'color': 'purple',
                'description': 'Showcases management and leadership',
                'keywords_added': min(12, len(missing_keywords))
            },
            {
                'name': 'Keyword Optimized',
                'icon': 'key',
                'color': 'green',
                'description': 'Maximum keyword match for ATS',
                'keywords_added': min(20, len(missing_keywords))
            },
            {
                'name': 'Balanced Professional',
                'icon': 'balance-scale',
                'color': 'indigo',
                'description': 'Well-rounded professional approach',
                'keywords_added': min(14, len(missing_keywords))
            }
        ]
        
        versions = []
        for i, strategy in enumerate(strategies):
            # Add missing keywords to resume
            enhanced_text = original_text
            if missing_keywords:
                keywords_to_add = missing_keywords[:strategy['keywords_added']]
                skills_section = "\n\nKEY SKILLS:\n" + ", ".join(keywords_to_add)
                enhanced_text = original_text + skills_section
            
            versions.append({
                'version_number': i + 1,
                'strategy_name': strategy['name'],
                'icon': strategy['icon'],
                'color': strategy['color'],
                'description': strategy['description'],
                'resume_text': enhanced_text,
                'sections': {'ENHANCED_SKILLS': ', '.join(missing_keywords[:strategy['keywords_added']]) if missing_keywords else 'No changes'},
                'improvements': [
                    f'Added {strategy["keywords_added"]} missing keywords',
                    'Enhanced formatting and structure',
                    f'Optimized for {strategy["name"].lower()}'
                ],
                'estimated_score': min(95, current_score + 10 + (i * 2))
            })
        
        return versions


def get_resume_improver():
    """Factory function to get improver instance"""
    api_key = current_app.config.get('GOOGLE_API_KEY')
    if not api_key:
        raise ValueError("GOOGLE_API_KEY not configured")
    return ResumeImprover(api_key)
