import pytest
from app.services.parser import parse_document_content


def test_parse_plain_text():
    raw_content = b"John Doe\nExperienced Backend Developer\nPython, Django, PostgreSQL"
    text = parse_document_content(raw_content, "resume.txt")
    assert "John Doe" in text
    assert "Django" in text


def test_parse_docx(sample_docx_bytes):
    text = parse_document_content(sample_docx_bytes, "candidate.docx")
    assert "Alice Smith" in text
    assert "Kafka" in text
    assert "FastAPI" in text


def test_parse_pdf(sample_pdf_bytes):
    # Tests that blank page PDF parses without throwing exceptions
    text = parse_document_content(sample_pdf_bytes, "resume.pdf")
    assert isinstance(text, str)


def test_unsupported_file_extension():
    with pytest.raises(ValueError, match="Unsupported file format"):
        parse_document_content(b"fake data", "resume.png")