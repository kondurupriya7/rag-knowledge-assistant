"""
Milestone 1: Upload & Chunk — FastAPI app.

Endpoints:
  POST /documents/upload      upload a .txt or .pdf, extract + chunk + store it
  GET  /documents             list uploaded documents
  GET  /documents/{id}/chunks list the chunks stored for one document

Run:
  uvicorn main:app --reload --port 8000

Then open http://localhost:8000/docs for the interactive Swagger UI — you
can upload a file straight from the browser without writing any frontend
code yet, which is the fastest way to confirm this milestone works before
wiring up Angular.
"""

import os

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Storage backend is chosen by an env var so you can switch between local
# SQLite (for quick dev) and Amazon RDS Postgres without editing code:
#   USE_POSTGRES=true uvicorn main:app --reload --port 8000
USE_POSTGRES = os.environ.get("USE_POSTGRES", "false").lower() == "true"
if USE_POSTGRES:
    import db_postgres as db
else:
    import db

from chunking import chunk_text
from extract import UnsupportedFileType, extract_text

app = FastAPI(title="Personal RAG Assistant — Upload & Chunk API")

# Angular's dev server runs on localhost:4200 by default. Add your deployed
# frontend origin here too once you host it.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:4200"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    db.init_db()


class UploadResponse(BaseModel):
    document_id: int
    filename: str
    char_count: int
    num_chunks: int
    preview: list[str]  # first ~2 chunks, so the UI has something to show immediately


@app.post("/documents/upload", response_model=UploadResponse)
async def upload_document(file: UploadFile = File(...)):
    file_bytes = await file.read()
    if not file_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    try:
        text = extract_text(file.filename, file_bytes)
    except UnsupportedFileType as e:
        raise HTTPException(status_code=415, detail=str(e))

    if not text.strip():
        raise HTTPException(
            status_code=422,
            detail="No extractable text found (scanned/image-only PDFs need OCR, which isn't handled yet).",
        )

    chunks = chunk_text(text, chunk_size=1000, overlap=150)

    document_id = db.insert_document(file.filename, char_count=len(text))
    if USE_POSTGRES:
        # Milestone 2: embed every chunk locally and store the vectors.
        from embeddings import embed_texts

        db.insert_chunks(document_id, chunks, embed_texts([c.text for c in chunks]))
    else:
        db.insert_chunks(document_id, chunks)

    return UploadResponse(
        document_id=document_id,
        filename=file.filename,
        char_count=len(text),
        num_chunks=len(chunks),
        preview=[c.text[:200] for c in chunks[:2]],
    )


@app.get("/documents")
def list_documents():
    return db.list_documents()


class SearchRequest(BaseModel):
    query: str
    top_k: int = 5


@app.post("/search")
def search(request: SearchRequest):
    """Milestone 2: semantic search over all uploaded chunks."""
    if not USE_POSTGRES:
        raise HTTPException(
            status_code=501,
            detail="Search needs pgvector. Start with USE_POSTGRES=true (see README).",
        )
    if not request.query.strip():
        raise HTTPException(status_code=400, detail="Query must not be empty.")

    from embeddings import embed_query

    return db.search_chunks(embed_query(request.query), top_k=request.top_k)


class AskRequest(BaseModel):
    question: str
    top_k: int = 4


@app.post("/ask")
def ask(request: AskRequest):
    """Milestone 3: answer a question from the uploaded documents, with citations."""
    if not USE_POSTGRES:
        raise HTTPException(
            status_code=501,
            detail="Ask needs pgvector. Start with USE_POSTGRES=true (see README).",
        )
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question must not be empty.")

    from embeddings import embed_query
    from qa import QAError, ask_claude

    chunks = db.search_chunks(embed_query(request.question), top_k=request.top_k)
    if not chunks:
        raise HTTPException(
            status_code=404,
            detail="No documents with embeddings found. Upload a document first.",
        )

    try:
        result = ask_claude(request.question, chunks)
    except QAError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)

    result["sources"] = [
        {
            "citation": i,
            "document_id": c["document_id"],
            "filename": c["filename"],
            "chunk_index": c["chunk_index"],
            "similarity": round(float(c["similarity"]), 4),
            "text": c["text"],
        }
        for i, c in enumerate(chunks, start=1)
    ]
    return result


@app.get("/documents/{document_id}/chunks")
def get_chunks(document_id: int):
    chunks = db.get_chunks_for_document(document_id)
    if not chunks:
        raise HTTPException(status_code=404, detail="Document not found or has no chunks.")
    return chunks
