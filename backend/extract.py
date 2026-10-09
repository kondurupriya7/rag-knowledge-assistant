"""
Milestone 1, step 2: pull raw text out of an uploaded file.

Only .txt and .pdf are handled for now — that's enough to prove the pipeline.
You can add .docx (via python-docx, which you already have from other
projects) later without changing anything else in the app.
"""

import io

from pypdf import PdfReader


class UnsupportedFileType(Exception):
    pass


def extract_text(filename: str, file_bytes: bytes) -> str:
    lower = filename.lower()

    if lower.endswith(".txt"):
        return file_bytes.decode("utf-8", errors="replace")

    if lower.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(file_bytes))
        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n\n".join(pages)

    raise UnsupportedFileType(
        f"'{filename}' is not supported yet. Only .txt and .pdf are handled in Milestone 1."
    )
