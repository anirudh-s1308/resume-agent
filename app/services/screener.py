import httpx
from google import genai
from google.genai import types, errors
from pydantic import ValidationError
from tenacity import (
    retry,
    retry_if_exception,
    stop_after_attempt,
    wait_exponential,
    before_sleep_log,
)
import logging
from app.config import settings
from app.models.schema import CandidateEvaluation

logger = logging.getLogger(__name__)


def _is_retryable(exc: BaseException) -> bool:
    """Retry on transient Gemini/network failures and occasional malformed
    structured output. Do NOT retry on permanent client errors (e.g. bad API
    key -> 401/403, bad request -> 400) since retrying those just wastes time
    and quota for an error that will never succeed."""
    if isinstance(exc, errors.ServerError):
        # 5xx from Gemini - transient, safe to retry
        return True
    if isinstance(exc, errors.ClientError):
        # Only retry rate limiting (429); other 4xx (401/403/400) are permanent
        return getattr(exc, "code", None) == 429
    if isinstance(exc, (httpx.TransportError, httpx.TimeoutException)):
        return True
    if isinstance(exc, ValidationError):
        # Model occasionally returns JSON that doesn't match the schema;
        # a re-sample is often enough to fix this.
        return True
    return False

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

    @retry(
        retry=retry_if_exception(_is_retryable),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=8),
        before_sleep=before_sleep_log(logger, logging.WARNING),
        reraise=True,
    )
    async def _call_gemini(self, prompt: str) -> CandidateEvaluation:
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
        # Validated here (inside the retried call) so a malformed JSON
        # response also triggers a retry, not just transport-level errors.
        return CandidateEvaluation.model_validate_json(response.text)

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
        evaluation = await self._call_gemini(prompt)
        evaluation.file_name = filename
        return evaluation