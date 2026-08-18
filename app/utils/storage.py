import csv
import json
from datetime import datetime
from pathlib import Path
from typing import List
from sqlmodel import Session
from app.models.schema import CandidateEvaluation
from app.database import ScreeningBatch, CandidateRecord

def persist_screening_run(
    session: Session,
    job_role: str,
    evaluations: List[CandidateEvaluation],
    output_dir: str = "output"
) -> tuple[ScreeningBatch, str]:
    """Persists evaluation results simultaneously to SQLite and a downloadable CSV file."""
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    clean_role = "".join(c for c in job_role if c.isalnum() or c in ("_", "-"))
    csv_file_name = f"shortlist_{clean_role}_{timestamp}.csv"
    csv_path = Path(output_dir) / csv_file_name

    # 1. Write CSV
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "Rank", "Candidate Name", "File", "Score (100)", 
            "Skills (40)", "Experience (30)", "Impact (15)", "Education (15)",
            "Recommendation", "Evidence/Strengths", "Critical Gaps", 
            "Suggested Interview Questions", "Summary"
        ])
        for rank, cand in enumerate(evaluations, start=1):
            writer.writerow([
                rank,
                cand.candidate_name,
                cand.file_name,
                cand.overall_score,
                cand.rubric.skills_score,
                cand.rubric.experience_score,
                cand.rubric.impact_score,
                cand.rubric.education_score,
                cand.recommendation,
                " | ".join(cand.direct_evidence_strengths),
                " | ".join(cand.critical_gaps),
                " | ".join(cand.targeted_interview_questions),
                cand.concise_reasoning
            ])

    # 2. Persist to SQLite
    batch = ScreeningBatch(
        job_role=job_role,
        total_candidates=len(evaluations),
        csv_file_path=str(csv_path)
    )
    session.add(batch)
    session.commit()
    session.refresh(batch)

    for cand in evaluations:
        record = CandidateRecord(
            batch_id=batch.id,
            candidate_name=cand.candidate_name,
            file_name=cand.file_name,
            overall_score=cand.overall_score,
            skills_score=cand.rubric.skills_score,
            experience_score=cand.rubric.experience_score,
            impact_score=cand.rubric.impact_score,
            education_score=cand.rubric.education_score,
            recommendation=cand.recommendation,
            strengths_json=json.dumps(cand.direct_evidence_strengths),
            gaps_json=json.dumps(cand.critical_gaps),
            questions_json=json.dumps(cand.targeted_interview_questions),
            summary_reasoning=cand.concise_reasoning
        )
        session.add(record)

    session.commit()
    return batch, str(csv_path)