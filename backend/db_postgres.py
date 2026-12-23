"""
Milestone 1 storage backend — Amazon RDS (PostgreSQL) version.

Drop-in replacement for db.py: identical function names and return shapes,
so main.py doesn't change except which module it imports. Connection
details come from environment variables — never hardcode credentials here
or commit them.

The `CREATE EXTENSION IF NOT EXISTS vector;` call turns on pgvector now,
even though nothing uses it yet. That means Milestone 2 (embeddings) only
needs to ADD a column to `chunks` — this schema doesn't need to change.

Setup:
  1. Create the RDS instance — see README.md "Setting up RDS Postgres".
  2. cp .env.example .env, then fill in your instance's real values.
  3. pip install -r requirements.txt (adds psycopg2-binary + python-dotenv).
  4. Run the backend with USE_POSTGRES=true, e.g.:
       USE_POSTGRES=true uvicorn main:app --reload --port 8000
"""

import os
import re
from contextlib import contextmanager
from datetime import datetime, timezone

import psycopg2
import psycopg2.extras
from dotenv import load_dotenv

load_dotenv()

DB_CONFIG = {
    "host": os.environ["RDS_HOST"],
    "port": os.environ.get("RDS_PORT", "5432"),
    "dbname": os.environ["RDS_DB_NAME"],
    "user": os.environ["RDS_USER"],
    "password": os.environ["RDS_PASSWORD"],
    "sslmode": os.environ.get("RDS_SSLMODE", "require"),
}


@contextmanager
def get_connection():
    conn = psycopg2.connect(**DB_CONFIG)
    try:
        yield conn
    finally:
        conn.close()


def init_db():
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("CREATE EXTENSION IF NOT EXISTS vector;")
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS documents (
                    id SERIAL PRIMARY KEY,
                    filename TEXT NOT NULL,
                    uploaded_at TIMESTAMPTZ NOT NULL,
                    char_count INTEGER NOT NULL
                )
                """
            )
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS chunks (
                    id SERIAL PRIMARY KEY,
                    document_id INTEGER NOT NULL REFERENCES documents (id) ON DELETE CASCADE,
                    chunk_index INTEGER NOT NULL,
                    text TEXT NOT NULL,
                    char_count INTEGER NOT NULL
                )
                """
            )
            # Milestone 2: embedding column (384 dims = bge-small-en-v1.5).
            # Must match EMBEDDING_DIM in embeddings.py.
            cur.execute(
                "ALTER TABLE chunks ADD COLUMN IF NOT EXISTS embedding vector(384)"
            )
            # HNSW index for fast approximate cosine-similarity search.
            cur.execute(
                """
                CREATE INDEX IF NOT EXISTS chunks_embedding_idx
                ON chunks USING hnsw (embedding vector_cosine_ops)
                """
            )
            # Milestone 5: full-text (keyword) search column, maintained
            # automatically by Postgres, plus a GIN index. Requires Postgres 12+.
            cur.execute(
                """
                ALTER TABLE chunks ADD COLUMN IF NOT EXISTS tsv tsvector
                GENERATED ALWAYS AS (to_tsvector('english', text)) STORED
                """
            )
            cur.execute(
                "CREATE INDEX IF NOT EXISTS chunks_tsv_idx ON chunks USING gin (tsv)"
            )
        conn.commit()


def _to_pgvector(vec) -> str:
    """pgvector accepts vectors as text like '[0.1,0.2,...]'."""
    return "[" + ",".join(f"{x:.6f}" for x in vec) + "]"


def insert_document(filename: str, char_count: int) -> int:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO documents (filename, uploaded_at, char_count)
                VALUES (%s, %s, %s)
                RETURNING id
                """,
                (filename, datetime.now(timezone.utc), char_count),
            )
            document_id = cur.fetchone()[0]
        conn.commit()
        return document_id


def insert_chunks(document_id: int, chunks, embeddings=None) -> None:
    """Store chunks; `embeddings` is an optional list of vectors, one per chunk."""
    if embeddings is None:
        embeddings = [None] * len(chunks)
    rows = [
        (
            document_id,
            c.index,
            c.text,
            c.char_count,
            _to_pgvector(e) if e is not None else None,
        )
        for c, e in zip(chunks, embeddings)
    ]
    with get_connection() as conn:
        with conn.cursor() as cur:
            psycopg2.extras.execute_values(
                cur,
                """
                INSERT INTO chunks (document_id, chunk_index, text, char_count, embedding)
                VALUES %s
                """,
                rows,
                template="(%s, %s, %s, %s, %s::vector)",
            )
        conn.commit()


def search_chunks(query_embedding, top_k: int = 5):
    """Return the top_k chunks most similar to the query (cosine similarity)."""
    qvec = _to_pgvector(query_embedding)
    with get_connection() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                """
                SELECT c.id AS chunk_id, d.id AS document_id, d.filename,
                       c.chunk_index, c.text,
                       1 - (c.embedding <=> %s::vector) AS similarity
                FROM chunks c
                JOIN documents d ON d.id = c.document_id
                WHERE c.embedding IS NOT NULL
                ORDER BY c.embedding <=> %s::vector
                LIMIT %s
                """,
                (qvec, qvec, top_k),
            )
            return [dict(row) for row in cur.fetchall()]


def keyword_search_chunks(query: str, limit: int = 20):
    """
    Keyword (full-text) search. Good at exact terms that embeddings can blur,
    like form numbers ("HR-204"), names, and acronyms.

    Words are OR-ed together (a natural-language question rarely contains
    every word of the matching passage) and ranked with ts_rank.
    """
    words = re.findall(r"[A-Za-z0-9]+", query)
    if not words:
        return []
    tsquery = " | ".join(words)
    with get_connection() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                """
                SELECT c.id AS chunk_id, d.id AS document_id, d.filename,
                       c.chunk_index, c.text,
                       ts_rank(c.tsv, to_tsquery('english', %s)) AS keyword_score
                FROM chunks c
                JOIN documents d ON d.id = c.document_id
                WHERE c.tsv @@ to_tsquery('english', %s)
                ORDER BY keyword_score DESC
                LIMIT %s
                """,
                (tsquery, tsquery, limit),
            )
            return [dict(row) for row in cur.fetchall()]


def delete_document(document_id: int) -> bool:
    """Delete a document; its chunks go with it (ON DELETE CASCADE)."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM documents WHERE id = %s", (document_id,))
            deleted = cur.rowcount > 0
        conn.commit()
        return deleted


def list_documents():
    with get_connection() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                """
                SELECT d.id, d.filename, d.uploaded_at, d.char_count, COUNT(c.id) AS num_chunks
                FROM documents d
                LEFT JOIN chunks c ON c.document_id = d.id
                GROUP BY d.id
                ORDER BY d.id DESC
                """
            )
            return [dict(row) for row in cur.fetchall()]


def get_chunks_for_document(document_id: int):
    with get_connection() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                """
                SELECT chunk_index, text, char_count
                FROM chunks
                WHERE document_id = %s
                ORDER BY chunk_index
                """,
                (document_id,),
            )
            return [dict(row) for row in cur.fetchall()]
