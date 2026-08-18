from google import genai
from google.genai import types
from app.config import settings
from app.models.schema import CandidateEvaluation

# --- ADD THIS MISSING CONSTANT BACK ---
SCREENER_SYSTEM_INSTRUCTION = """
You are an expert Technical Recruiter and Staff Engineering Hiring Specialist.
Your task is to analyze candidate resumes against a Job Description (JD) and produce an objective, evidence-based evaluation.

### Scoring Rubric (100 Points Total)
1. Skills & Tech Stack Alignment (40 Points): Primary languages, frameworks, databases, and tooling.
2. Experience & Domain Match (30 Points): Seniority level, years of active building, system scale.
3. Quantifiable Impact (15 Points): Measurable outcomes (latency reduced, revenue generated, scale supported).
4. Education & Credentials (15 Points): Alignment with required education or certifications.

### Operating Rules
- Ground all strengths in direct facts or verbatim quotes from the resume.
- Identify real gaps against the JD and generate probing interview questions tailored specifically to test those gaps.
- Return ONLY valid structured JSON matching the provided schema.
"""
# --------------------------------------

class ScreeningService:
    def __init__(self):
        # Use GenAI client
        self.client = genai.Client(api_key=settings.gemini_api_key)

    async def evaluate_candidate(self, jd_text: str, resume_text: str, filename: str) -> CandidateEvaluation:
        # Truncate to prevent context window explosion
        safe_resume_text = resume_text[:15000] if len(resume_text) > 15000 else resume_text
        
        prompt = f"""
=== JOB DESCRIPTION ===
{jd_text}

=== CANDIDATE RESUME ({filename}) ===
{safe_resume_text}

Analyze the candidate and return the structured evaluation.
"""
        # Native async call prevents blocking FastAPI event loop
        response = await self.client.aio.models.generate_content(
            model=settings.gemini_model_id,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=SCREENER_SYSTEM_INSTRUCTION,
                response_mime_type="application/json",
                response_schema=CandidateEvaluation,
                temperature=0.1,
            )
        )
        
        evaluation = CandidateEvaluation.model_validate_json(response.text)
        evaluation.file_name = filename
        return evaluation