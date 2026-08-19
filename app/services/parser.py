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
        parts = [p.text for p in doc.paragraphs if p.text]

        # Many resume templates put content (skills grids, experience
        # columns, contact info) inside tables rather than paragraphs.
        # doc.paragraphs alone skips that content entirely, so walk every
        # table's cells too. Tables can be nested inside cells, so recurse.
        def _extract_table_text(table) -> list[str]:
            rows_text = []
            for row in table.rows:
                cells_text = []
                for cell in row.cells:
                    cell_parts = [p.text for p in cell.paragraphs if p.text]
                    for nested_table in cell.tables:
                        cell_parts.extend(_extract_table_text(nested_table))
                    if cell_parts:
                        cells_text.append(" ".join(cell_parts))
                if cells_text:
                    rows_text.append(" | ".join(cells_text))
            return rows_text

        for table in doc.tables:
            parts.extend(_extract_table_text(table))

        text = "\n".join(parts)
    elif ext in [".txt", ".md"]:
        text = file_bytes.decode("utf-8", errors="ignore")
    else:
        raise ValueError(f"Unsupported file format: {ext}")

    return text.strip()