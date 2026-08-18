from typing import List, Literal
from pydantic import BaseModel, Field

class EvaluationRubricBreakdown(BaseModel):
    skills_score: int = Field(..., ge=0, le=40, description="Score out of 40 for required stack match")
    experience_score: int = Field(..., ge=0, le=30, description="Score out of 30 for domain experience and seniority")
    impact_score: int = Field(..., ge=0, le=15, description="Score out of 15 for quantifiable metric achievements")
    education_score: int = Field(..., ge=0, le=15, description="Score out of 15 for degree or industry certifications")

class CandidateEvaluation(BaseModel):
    candidate_name: str = Field(..., description="Full name extracted from resume")
    file_name: str = Field(default="", description="Original resume file name")
    overall_score: int = Field(..., ge=0, le=100, description="Total score out of 100")
    rubric: EvaluationRubricBreakdown
    recommendation: Literal["Strong Match", "Consider", "Reject"]
    direct_evidence_strengths: List[str] = Field(..., description="Key qualifications backed by verbatim quote or specific context")
    critical_gaps: List[str] = Field(..., description="Explicit requirements from JD missing in the resume")
    targeted_interview_questions: List[str] = Field(..., description="Technical or behavioral questions probing the identified gaps")
    concise_reasoning: str = Field(..., description="1-2 sentences summarizing hiring decision")

class BatchScreeningResponse(BaseModel):
    batch_id: int
    job_role: str
    total_processed: int
    csv_report_path: str
    ranked_candidates: List[CandidateEvaluation]