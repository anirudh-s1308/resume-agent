import io
import json
import pytest
from unittest.mock import AsyncMock, MagicMock
from fastapi.testclient import TestClient
from sqlmodel import SQLModel, Session, create_engine
from sqlmodel.pool import StaticPool
from docx import Document
from pypdf import PdfWriter

from app.main import app
from app.database import get_session
from app.models.schema import CandidateEvaluation

# In-memory SQLite DB for isolated, fast test runs
TEST_DATABASE_URL = "sqlite://"
test_engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)


@pytest.fixture(name="db_session", autouse=True)
def db_session_fixture():
    """Creates a fresh in-memory database for every test."""
    SQLModel.metadata.create_all(test_engine)
    with Session(test_engine) as session:
        yield session
    SQLModel.metadata.drop_all(test_engine)


@pytest.fixture(name="client")
def client_fixture(db_session: Session):
    """FastAPI TestClient with overridden database session."""
    def get_session_override():
        return db_session

    app.dependency_overrides[get_session] = get_session_override
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def mock_candidate_eval_factory():
    """Factory to create valid CandidateEvaluation payloads for testing."""
    def _create(name="Jane Doe", score=88, file_name="resume.pdf"):
        return CandidateEvaluation(
            candidate_name=name,
            file_name=file_name,
            overall_score=score,
            rubric={
                "skills_score": 35,
                "experience_score": 26,
                "impact_score": 14,
                "education_score": 13,
            },
            recommendation="Strong Match",
            direct_evidence_strengths=["5+ years Python/FastAPI", "Architected Kafka pipelines"],
            critical_gaps=["No direct Kubernetes production cluster administration mentioned"],
            targeted_interview_questions=[
                "How would you migrate a Docker Compose service to a multi-node Kubernetes cluster?"
            ],
            concise_reasoning="Strong technical match across Python and high-throughput systems.",
        )
    return _create


@pytest.fixture
def sample_pdf_bytes():
    """Generates valid minimal in-memory PDF binary data."""
    writer = PdfWriter()
    writer.add_blank_page(width=100, height=100)
    pdf_buffer = io.BytesIO()
    writer.write(pdf_buffer)
    pdf_buffer.seek(0)
    return pdf_buffer.getvalue()


@pytest.fixture
def sample_docx_bytes():
    """Generates valid in-memory DOCX binary data with sample text."""
    doc = Document()
    doc.add_paragraph("Alice Smith. 6 years Python experience. Built Kafka pipelines and FastAPI microservices.")
    docx_buffer = io.BytesIO()
    doc.save(docx_buffer)
    docx_buffer.seek(0)
    return docx_buffer.getvalue()