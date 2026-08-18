from google import genai
from google.genai import types
from app.config import settings
from app.models.schema import CandidateEvaluation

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