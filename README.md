# Personal RAG Knowledge Assistant

A full-stack retrieval-augmented generation (RAG) app: upload documents, split them into searchable chunks, and (in progress) answer questions grounded in your own files using Claude.

**Stack:** Angular · Python (FastAPI) · SQLite / PostgreSQL (pgvector planned) · Claude API

## Status

| Milestone | Description | State |
|---|---|---|
| 1 | Upload, extract text, chunk, store | Done |
| 2 | Embeddings + vector search (pgvector) | Done |
| 3 | Grounded Q&A with Claude + citations | Done |
| 4 | Angular question UI | Done |
| 5 | Hybrid search + reranking + evaluation | Done |
| 6 | Deployment | Planned |

## Screenshots

**Cited answer, with the source chunk and relevance score**

![Answer with citations](docs/Screenshot%202026-12-23%20at%201.49.21%20PM.png)

**A question the documents can't answer: no guessing**

![Not-found answer](docs/Screenshot%202026-12-23%20at%201.50.24%20PM.png)

**Retrieval evaluation (22 questions, top-3)**

![Eval results](docs/Screenshot%202026-12-23%20at%201.51.39%20PM.png)

## Architecture

```mermaid
flowchart TD
  UI["Angular UI<br/>Upload and ask"] --> API
  subgraph API["FastAPI backend"]
    ING["Ingestion<br/>Extract and chunk text<br/>Embed locally (fastembed)"]
    QRY["Query<br/>Vector + keyword search<br/>Rerank, then prompt"]
  end
  ING --> DB[("PostgreSQL + pgvector<br/>Chunks, vectors, keywords")]
  QRY --> DB
  QRY --> LLM["Claude API<br/>Answers with citations"]
```

- **Upload path:** extract text, split into overlapping chunks, embed each chunk with a local model, store chunks, vectors, and a keyword index in Postgres.
- **Question path:** embed the question, run vector and keyword search, merge with Reciprocal Rank Fusion, rerank, then send the top chunks to Claude for a cited answer.
- Embeddings and reranking run locally; only the final answer call to Claude is billed.

## Project structure

```
project1-rag-assistant/
  backend/            FastAPI API (upload, chunking, storage)
    main.py           Endpoints: POST /documents/upload, GET /documents, GET /documents/{id}/chunks
    extract.py        Text extraction for .txt and .pdf
    chunking.py       Overlapping chunker (1000 chars, 150 overlap)
    db.py             SQLite storage (default, local dev)
    db_postgres.py    Optional Amazon RDS PostgreSQL storage (pgvector enabled)
    .env.example      Template for RDS connection settings
  frontend-app/       Angular app (upload form + document list)
  sample_rag_test.pdf Sample PDF for testing (expect 6 chunks)
```

## Run it locally

Prerequisites: Python 3.10+, Node.js 22.22.3+ (required by the current Angular CLI), Angular CLI (`npm install -g @angular/cli`).

**Backend** (first time):

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

On later runs you only need `source venv/bin/activate` and the `uvicorn` command. API docs are at http://localhost:8000/docs.

**Frontend** (separate terminal):

```bash
cd frontend-app
npm install        # first time only
ng serve
```

Open http://localhost:4200.

## Try it

Upload `sample_rag_test.pdf` through the UI or Swagger. You should see 6 chunks, and the document should still be listed after restarting the backend (data is stored in a local `rag_assistant.db` SQLite file).

## Milestone 2: embeddings + semantic search (pgvector in Docker)

Requires Docker Desktop. Search only works with the Postgres backend.

```bash
# from the project root: start Postgres with pgvector
docker compose up -d

# backend
cd backend
cp .env.example .env            # defaults already match docker-compose.yml
source venv/bin/activate
pip install -r requirements.txt  # adds fastembed
USE_POSTGRES=true uvicorn main:app --reload --port 8000
```

The first upload downloads the embedding model (~130 MB, one time). Then:

1. Upload `sample_rag_test.pdf` at http://localhost:8000/docs.
2. Call `POST /search` with `{"query": "why is chunk overlap used?", "top_k": 3}`.
3. The top results should be the chunks about chunking, with a `similarity` score. Try a few differently worded questions; matches should follow meaning, not exact words.

Documents uploaded before this milestone (or with SQLite) have no embeddings; re-upload them.

## Milestone 3: grounded Q&A with Claude

Add your key to `backend/.env` (git-ignored; never commit it):

```
ANTHROPIC_API_KEY=your-key-here
# optional: ANTHROPIC_MODEL=claude-haiku-4-5-20251001
```

Then `pip install -r requirements.txt` (adds `anthropic`), restart the backend with `USE_POSTGRES=true`, and call `POST /ask`:

```json
{"question": "Why is chunk overlap used?", "top_k": 4}
```

The response has the `answer` (with citations like `[1]`), the `sources` it was based on, and `usage` with token counts and an estimated cost. If the prepaid credit runs out, the endpoint returns a 402 with a message to add credit in the Claude Console.

## Milestone 5: hybrid search, reranking, and evaluation

Vector search finds chunks with similar meaning but can blur exact terms (form numbers, names). Retrieval now has three modes (`mode` on `/search` and `/ask`):

| Mode | How it works |
|---|---|
| `vector` | pgvector cosine similarity only (Milestone 2 behavior) |
| `hybrid` | vector + Postgres full-text keyword search, merged with Reciprocal Rank Fusion |
| `hybrid_rerank` | hybrid, then a cross-encoder reranks the top candidates (default for `/ask`) |

Upgrade steps: `pip install -r requirements.txt`, restart the backend (it adds a `tsv` column and index on startup). The reranker model (~80 MB) downloads on first use. Existing documents need no re-upload: the keyword column fills in automatically.

**Demo document:** `samples/northwind_hr_handbook.pdf` is a fictional 6-page HR handbook (about 21 chunks). `samples/DEMO_QUESTIONS.md` lists demo questions with expected answers.

**Evaluate retrieval** (no API cost). Upload the handbook, then from `backend`:

```bash
USE_POSTGRES=true python eval.py --k 3
```

It prints, for 22 questions, whether the right chunk appears in the top 3 for each mode, plus the hit rate and average latency. 

**Results** (22 questions, top-3, one 21-chunk document):

| Mode | Hit rate | Avg latency |
|---|---|---|
| vector | 21/22 (95%) | 28 ms |
| hybrid | 22/22 (100%) | 52 ms |
| hybrid_rerank | 22/22 (100%) | 243 ms |

The single vector-only miss was "How much does the company match on retirement contributions?" (the handbook says "401(k)"); keyword search in hybrid mode recovered it. Reranking did not improve hit rate on this small document and added about 190 ms per query over hybrid alone (measured on a second run, after the model was already loaded). The test set is small and covers one document, so these numbers are a signal and not proof. A larger and harder test set is the next step.

## Using Amazon RDS instead of SQLite (optional)

`db_postgres.py` is a drop-in replacement for `db.py` and enables the `pgvector` extension for Milestone 2.

1. Create a PostgreSQL RDS instance (free-tier `db.t3.micro` works) and restrict its security group to your IP.
2. `cd backend && cp .env.example .env` and fill in the endpoint, database name, user, and password. `.env` is git-ignored; never commit it.
3. Run with `USE_POSTGRES=true uvicorn main:app --reload --port 8000`.

Stop or delete the RDS instance when you're not using it to avoid charges. A SQLite file will not persist on AWS Lambda, so use RDS for any cloud deployment.

## Design notes

- **Chunking:** fixed-size windows that back up to paragraph/sentence boundaries, with overlap so answers split across a boundary can still be retrieved.
- **Storage is swappable:** `main.py` picks `db.py` or `db_postgres.py` from the `USE_POSTGRES` env var; both expose the same functions.
- **Limitations:** scanned/image-only PDFs need OCR, which is not implemented yet. Only `.txt` and `.pdf` are supported.
