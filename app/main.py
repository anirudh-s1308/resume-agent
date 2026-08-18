import asyncio
from contextlib import asynccontextmanager
from typing import List
from fastapi import FastAPI, UploadFile, File, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlmodel import Session, select
from app.models.schema import CandidateEvaluation, EvaluationRubricBreakdown

from app.database import init_db, get_session, ScreeningBatch, CandidateRecord
from app.services.parser import parse_document_content
from app.services.screener import ScreeningService
from app.models.schema import BatchScreeningResponse
from app.utils.storage import persist_screening_run

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield

app = FastAPI(
    title="Resume Screening Agent",
    description="Asynchronous resume screening agent powered by Google Gemini 2.5 Flash and SQLModel",
    version="1.0.0",
    lifespan=lifespan
)

screener_service = ScreeningService()

@app.get("/health")
def health_check():
    return {"status": "healthy", "engine": "gemini-2.5-flash", "storage": "sqlite + csv"}

@app.post("/api/v1/screen", response_model=BatchScreeningResponse)
async def screen_resumes(
    job_description: UploadFile = File(..., description="Job description (.txt, .pdf, or .docx)"),
    resumes: List[UploadFile] = File(..., description="10+ resume files"),
    db: Session = Depends(get_session)
):
    if not resumes:
        raise HTTPException(status_code=400, detail="No resume files uploaded.")

    # 1. Parse Job Description
    jd_bytes = await job_description.read()
    jd_text = parse_document_content(jd_bytes, job_description.filename)
    job_role = job_description.filename.replace("_", " ").rsplit(".", 1)[0]

    # 2. Async Parallel Candidate Screening
    # 2. Async Parallel Candidate Screening with Throttling & Error Handling
    sem = asyncio.Semaphore(5)  # Max 5 concurrent Gemini calls

    async def process_file(file: UploadFile):
        async with sem:
            try:
                content = await file.read()
                text = parse_document_content(content, file.filename)
                if not text.strip():
                    raise ValueError("File contains no readable text.")
                return await screener_service.evaluate_candidate(jd_text, text, file.filename)
            except Exception as e:
                # Return a graceful fallback instead of crashing asyncio.gather
                return CandidateEvaluation(
                    candidate_name="Parse Error",
                    file_name=file.filename,
                    overall_score=0,
                    rubric=EvaluationRubricBreakdown(
                        skills_score=0,
                        experience_score=0,
                        impact_score=0,
                        education_score=0
                    ),
                    recommendation="Reject",
                    direct_evidence_strengths=[],
                    critical_gaps=[f"Processing error: {str(e)}"],
                    targeted_interview_questions=[],
                    concise_reasoning=f"Automatic rejection: Failed to parse or score document ({str(e)})."
                )
    evaluations = await asyncio.gather(*(process_file(f) for f in resumes))
    ranked_evaluations = sorted(evaluations, key=lambda x: x.overall_score, reverse=True)

    # 3. Dual Storage: Write CSV and Persist to SQLite (in threadpool to avoid blocking loop)
    batch_record, csv_path = await asyncio.to_thread(
        persist_screening_run, db, job_role, ranked_evaluations
    )

    return BatchScreeningResponse(
        batch_id=batch_record.id,
        job_role=job_role,
        total_processed=len(ranked_evaluations),
        csv_report_path=csv_path,
        ranked_candidates=ranked_evaluations
    )

@app.get("/api/v1/history")
def get_screening_history(db: Session = Depends(get_session)):
    """Returns history of all screening batches."""
    batches = db.exec(select(ScreeningBatch).order_by(ScreeningBatch.created_at.desc())).all()
    return batches

@app.get("/api/v1/history/{batch_id}/download-csv")
def download_batch_csv(batch_id: int, db: Session = Depends(get_session)):
    """Downloads the generated CSV for a specific past screening run."""
    batch = db.get(ScreeningBatch, batch_id)
    if not batch or not batch.csv_file_path:
        raise HTTPException(status_code=404, detail="Screening batch or CSV file not found.")
    
    return FileResponse(
        path=batch.csv_file_path,
        media_type="text/csv",
        filename=f"shortlist_batch_{batch_id}.csv"
    )