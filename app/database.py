from datetime import datetime, timezone
from typing import List, Optional
from sqlmodel import SQLModel, Field, Relationship, Session, create_engine

DATABASE_URL = "sqlite:///./screening_history.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})

class ScreeningBatch(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    job_role: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    total_candidates: int
    csv_file_path: Optional[str] = None

    candidates: List["CandidateRecord"] = Relationship(back_populates="batch")

class CandidateRecord(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    batch_id: int = Field(foreign_key="screeningbatch.id")
    candidate_name: str
    file_name: str
    overall_score: int
    skills_score: int
    experience_score: int
    impact_score: int
    education_score: int
    recommendation: str
    strengths_json: str
    gaps_json: str
    questions_json: str
    summary_reasoning: str

    batch: Optional[ScreeningBatch] = Relationship(back_populates="candidates")

def init_db():
    SQLModel.metadata.create_all(engine)

def get_session():
    with Session(engine) as session:
        yield session