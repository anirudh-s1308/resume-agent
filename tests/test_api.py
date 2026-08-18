import io
import pytest
from unittest.mock import patch
from sqlmodel import Session
from app.database import get_session
from fastapi import HTTPException
from app.main import screen_resumes


def test_health_check(client):
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "gemini-2.5-flash" in data["engine"]


def test_screen_resumes_missing_files(client):
    jd_content = io.BytesIO(b"Required: Python Developer")
    response = client.post(
        "/api/v1/screen",
        files={"job_description": ("jd.txt", jd_content, "text/plain")}
    )
    # 422 Unprocessable Entity because resumes field is missing
    assert response.status_code == 422


def test_screen_resumes_end_to_end(client, mock_candidate_eval_factory):
    # Mock Gemini evaluation outputs for 2 candidates
    eval_1 = mock_candidate_eval_factory("Alice Smith", 92, "alice.txt")
    eval_2 = mock_candidate_eval_factory("Bob Junior", 55, "bob.txt")
    eval_2.recommendation = "Reject"

    async def mock_evaluate_side_effect(jd_text, resume_text, filename):
        if "alice" in filename.lower():
            return eval_1
        return eval_2

    with patch("app.main.screener_service.evaluate_candidate", side_effect=mock_evaluate_side_effect):
        jd_file = ("senior_backend.txt", io.BytesIO(b"5+ years Python and Kafka"), "text/plain")
        resume_1 = ("alice.txt", io.BytesIO(b"Alice Smith. 6 years Python and Kafka microservices."), "text/plain")
        resume_2 = ("bob.txt", io.BytesIO(b"Bob Junior. 1 year Python Flask beginner."), "text/plain")

        response = client.post(
            "/api/v1/screen",
            files=[
                ("job_description", jd_file),
                ("resumes", resume_1),
                ("resumes", resume_2),
            ]
        )

        assert response.status_code == 200
        data = response.json()

        # Check response structure
        assert data["total_processed"] == 2
        assert len(data["ranked_candidates"]) == 2
        
        # Verify descending score sorting
        assert data["ranked_candidates"][0]["candidate_name"] == "Alice Smith"
        assert data["ranked_candidates"][0]["overall_score"] == 92
        assert data["ranked_candidates"][1]["candidate_name"] == "Bob Junior"
        assert data["ranked_candidates"][1]["overall_score"] == 55

        batch_id = data["batch_id"]

        # Verify history endpoint reflects this run
        history_resp = client.get("/api/v1/history")
        assert history_resp.status_code == 200
        history_data = history_resp.json()
        assert len(history_data) == 1
        assert history_data[0]["id"] == batch_id
        assert history_data[0]["total_candidates"] == 2

        # Verify CSV download endpoint
        csv_download_resp = client.get(f"/api/v1/history/{batch_id}/download-csv")
        assert csv_download_resp.status_code == 200
        assert "text/csv" in csv_download_resp.headers["content-type"]
        assert "Alice Smith" in csv_download_resp.text
        assert "Bob Junior" in csv_download_resp.text


def test_screen_resumes_with_unparseable_file(client, mock_candidate_eval_factory):
    """Verifies that an unreadable or corrupt file degrades gracefully without failing the batch."""
    eval_1 = mock_candidate_eval_factory("Alice Smith", 90, "alice.txt")

    with patch("app.main.screener_service.evaluate_candidate", return_value=eval_1):
        jd_file = ("jd.txt", io.BytesIO(b"Python Engineer"), "text/plain")
        valid_resume = ("alice.txt", io.BytesIO(b"Alice Smith. 5 years Python."), "text/plain")
        corrupt_resume = ("corrupt.pdf", io.BytesIO(b"invalid corrupt binary payload"), "application/pdf")

        response = client.post(
            "/api/v1/screen",
            files=[
                ("job_description", jd_file),
                ("resumes", valid_resume),
                ("resumes", corrupt_resume),
            ]
        )

        assert response.status_code == 200
        data = response.json()
        assert data["total_processed"] == 2

        # Valid candidate is ranked #1
        assert data["ranked_candidates"][0]["candidate_name"] == "Alice Smith"
        assert data["ranked_candidates"][0]["overall_score"] == 90

        # Corrupt file is gracefully marked with score 0 and rejected
        assert data["ranked_candidates"][1]["candidate_name"] == "Parse Error"
        assert data["ranked_candidates"][1]["overall_score"] == 0
        assert data["ranked_candidates"][1]["recommendation"] == "Reject"


def test_get_session_yields_session():
    """Covers app/database.py lines 39-40: production get_session generator."""
    gen = get_session()
    session = next(gen)
    assert isinstance(session, Session)
    try:
        next(gen)
    except StopIteration:
        pass


def test_screen_resumes_empty_list_validation(client):
    """Covers app/main.py line 40: empty resumes parameter check."""
    jd_file = ("jd.txt", io.BytesIO(b"Python Developer"), "text/plain")

    response = client.post(
        "/api/v1/screen",
        files=[("job_description", jd_file)]
    )
    assert response.status_code in (400, 422)


def test_screen_resumes_with_empty_text_file(client):
    """Covers app/main.py line 57: unparseable/empty text fallback logic."""
    jd_file = ("jd.txt", io.BytesIO(b"Python Engineer"), "text/plain")
    empty_resume = ("empty.txt", io.BytesIO(b"   \n\t  "), "text/plain")

    response = client.post(
        "/api/v1/screen",
        files=[
            ("job_description", jd_file),
            ("resumes", empty_resume),
        ]
    )

    assert response.status_code == 200
    data = response.json()
    assert data["ranked_candidates"][0]["candidate_name"] == "Parse Error"
    assert "no readable text" in data["ranked_candidates"][0]["critical_gaps"][0].lower()


def test_download_batch_csv_not_found(client):
    """Covers app/main.py line 104: 404 handler when batch ID does not exist."""
    response = client.get("/api/v1/history/99999/download-csv")
    assert response.status_code == 404
    assert response.json()["detail"] == "Screening batch or CSV file not found."

@pytest.mark.asyncio
async def test_screen_resumes_empty_list_triggers_400():
    """Covers app/main.py line 40: manual check for empty resumes collection."""
    from unittest.mock import MagicMock
    mock_jd = MagicMock()
    
    with pytest.raises(HTTPException) as exc_info:
        await screen_resumes(job_description=mock_jd, resumes=[], db=MagicMock())
    
    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == "No resume files uploaded." or "Please" in exc_info.value.detail