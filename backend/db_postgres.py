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
        conn.commit()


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


def insert_chunks(document_id: int, chunks) -> None:
    with get_connection() as conn:
        with conn.cursor() as cur:
            psycopg2.extras.execute_values(
                cur,
                "INSERT INTO chunks (document_id, chunk_index, text, char_count) VALUES %s",
                [(document_id, c.index, c.text, c.char_count) for c in chunks],
            )
        conn.commit()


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
