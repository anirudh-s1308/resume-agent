import io
from pathlib import Path
from pypdf import PdfReader
from docx import Document

def parse_document_content(file_bytes: bytes, filename: str) -> str:
    """Extracts clean text from PDF, DOCX, or TXT formats."""
    ext = Path(filename).suffix.lower()
    text = ""

    if ext == ".pdf":
        reader = PdfReader(io.BytesIO(file_bytes))
        text = "\n".join([page.extract_text() or "" for page in reader.pages])
    elif ext == ".docx":
        doc = Document(io.BytesIO(file_bytes))
        text = "\n".join([p.text for p in doc.paragraphs])
    elif ext in [".txt", ".md"]:
        text = file_bytes.decode("utf-8", errors="ignore")
    else:
        raise ValueError(f"Unsupported file format: {ext}")

    return text.strip()