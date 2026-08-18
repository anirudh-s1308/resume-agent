import asyncio
from contextlib import asynccontextmanager
from typing import List
from fastapi import FastAPI, UploadFile, File, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlmodel import Session, select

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
    async def process_file(file: UploadFile):
        content = await file.read()
        text = parse_document_content(content, file.filename)
        return await screener_service.evaluate_candidate(jd_text, text, file.filename)

    evaluations = await asyncio.gather(*(process_file(f) for f in resumes))
    ranked_evaluations = sorted(evaluations, key=lambda x: x.overall_score, reverse=True)

    # 3. Dual Storage: Write CSV and Persist to SQLite
    batch_record, csv_path = persist_screening_run(db, job_role, ranked_evaluations)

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