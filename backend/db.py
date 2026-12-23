"""
Milestone 1, step 4: store the document + its chunks so they survive a
server restart. Plain sqlite3 (standard library, no ORM) on purpose — it
keeps this milestone focused on upload/chunk/store, and you already know
SQL from your backend background. Milestone 2 swaps nothing here except
adding an `embedding` column once you introduce the vector DB.
"""

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

DB_PATH = "rag_assistant.db"


def init_db():
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                uploaded_at TEXT NOT NULL,
                char_count INTEGER NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS chunks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                document_id INTEGER NOT NULL,
                chunk_index INTEGER NOT NULL,
                text TEXT NOT NULL,
                char_count INTEGER NOT NULL,
                FOREIGN KEY (document_id) REFERENCES documents (id)
            )
            """
        )
        conn.commit()


@contextmanager
def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def insert_document(filename: str, char_count: int) -> int:
    with get_connection() as conn:
        cur = conn.execute(
            "INSERT INTO documents (filename, uploaded_at, char_count) VALUES (?, ?, ?)",
            (filename, datetime.now(timezone.utc).isoformat(), char_count),
        )
        conn.commit()
        return cur.lastrowid


def insert_chunks(document_id: int, chunks) -> None:
    with get_connection() as conn:
        conn.executemany(
            "INSERT INTO chunks (document_id, chunk_index, text, char_count) VALUES (?, ?, ?, ?)",
            [(document_id, c.index, c.text, c.char_count) for c in chunks],
        )
        conn.commit()


def list_documents():
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT d.id, d.filename, d.uploaded_at, d.char_count, COUNT(c.id) AS num_chunks
            FROM documents d
            LEFT JOIN chunks c ON c.document_id = d.id
            GROUP BY d.id
            ORDER BY d.id DESC
            """
        ).fetchall()
        return [dict(row) for row in rows]


def delete_document(document_id: int) -> bool:
    """Delete a document and its chunks. Returns False if it didn't exist."""
    with get_connection() as conn:
        conn.execute("DELETE FROM chunks WHERE document_id = ?", (document_id,))
        cur = conn.execute("DELETE FROM documents WHERE id = ?", (document_id,))
        conn.commit()
        return cur.rowcount > 0


def get_chunks_for_document(document_id: int):
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT chunk_index, text, char_count FROM chunks WHERE document_id = ? ORDER BY chunk_index",
            (document_id,),
        ).fetchall()
        return [dict(row) for row in rows]
