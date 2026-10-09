# Project 1, Milestone 1 — Upload & Chunk

This folder is a working starter for the first milestone: upload a document,
extract its text, split it into overlapping chunks, and store it. Embeddings
and vector search come in Milestone 2 — don't add them yet, this milestone
should stand on its own.

## What's here

```
backend/
  main.py         FastAPI app: POST /documents/upload, GET /documents, GET /documents/{id}/chunks
  extract.py       Pulls text out of .txt / .pdf files
  chunking.py      Splits text into overlapping chunks (no dependencies — already tested)
  db.py            SQLite storage (documents + chunks tables)
  requirements.txt

frontend/upload/
  upload.service.ts    Angular HttpClient calls to the backend
  upload.component.ts  Standalone component: file picker + results + document list
  upload.component.html
  upload.component.css
```

## Step 1 — Run the backend on its own first

Don't wire up Angular yet. Prove the API works by itself.

```bash
cd backend
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

Open **http://localhost:8000/docs** — this is FastAPI's auto-generated
Swagger UI. Expand `POST /documents/upload`, click "Try it out", choose a
`.txt` or `.pdf` file, and execute. You should get back JSON like:

```json
{
  "document_id": 1,
  "filename": "resume.pdf",
  "char_count": 4213,
  "num_chunks": 5,
  "preview": ["...first chunk text...", "...second chunk text..."]
}
```

Then try `GET /documents` — you should see your file listed with a chunk
count. This confirms upload, extraction, chunking, and storage all work
before any frontend code enters the picture. **Don't move to Step 2 until
this works** — it's much easier to debug backend issues here than through
a browser network tab.

A `rag_assistant.db` SQLite file will appear in `backend/` — that's your
storage. You can inspect it with `sqlite3 rag_assistant.db "select * from
documents;"` if you want to see the raw rows.

## Step 2 — Test the chunking logic directly (optional but useful)

`chunking.py` has no external dependencies, so you can run it standalone
and see exactly how a piece of text gets split:

```bash
python3 chunking.py
```

This is worth doing once so the overlap behavior is intuitive before you
trust it on real documents. Try changing `chunk_size`/`overlap` in
`main.py`'s call to `chunk_text(...)` and re-uploading the same file to see
how the chunk count changes.

## Step 3 — Wire up Angular

If you don't have an Angular app yet:

```bash
npm install -g @angular/cli
ng new rag-assistant-frontend --standalone --style=css
cd rag-assistant-frontend
```

Then:

1. Copy the four files from `frontend/upload/` into `src/app/upload/` in
   your generated project.
2. In `src/app/app.config.ts`, add HttpClient so the service can make
   requests:

   ```ts
   import { provideHttpClient } from '@angular/common/http';

   export const appConfig: ApplicationConfig = {
     providers: [
       // ...whatever is already here
       provideHttpClient(),
     ],
   };
   ```

3. In `src/app/app.component.ts`, import and use `UploadComponent`:

   ```ts
   import { UploadComponent } from './upload/upload.component';

   @Component({
     selector: 'app-root',
     standalone: true,
     imports: [UploadComponent],
     template: `<app-upload />`,
   })
   export class AppComponent {}
   ```

4. Run it:

   ```bash
   ng serve
   ```

   Open **http://localhost:4200**. With the backend still running on port
   8000, upload a file through the UI and confirm it shows up in the table
   below the upload button.

If the browser console shows a CORS error, double check the backend is
running on port 8000 (the `main.py` CORS config only allows
`http://localhost:4200` — update `allow_origins` in `main.py` if you serve
Angular from a different port).

## Milestone 1 "done" checklist

- [ ] Uploading a `.txt` file via Swagger returns a chunk count > 0
- [ ] Uploading a `.pdf` file via Swagger returns a chunk count > 0
- [ ] `GET /documents` lists everything you've uploaded, and counts persist
      after restarting `uvicorn` (proves SQLite storage works, not just
      in-memory)
- [ ] The Angular upload form shows the same result without you touching
      Swagger
- [ ] You've read through 2-3 actual chunks of a real document (print them,
      or check the `preview` field) and they look like coherent, readable
      text — not garbled mid-sentence cuts

Once all of those are true, you're ready for Milestone 2: generating
embeddings for each chunk and storing them in a vector database.

## Optional: swap SQLite for Amazon RDS (PostgreSQL)

`db.py` (SQLite) is fine for local dev, but it won't survive a Lambda
deployment — Lambda's filesystem is ephemeral. `db_postgres.py` is a
drop-in replacement with the same function names, backed by a real RDS
Postgres instance. It also enables the `pgvector` extension up front, so
Milestone 2 only has to add a column, not migrate the schema again.

### 1. Create the RDS instance (AWS Console — simplest path)

1. AWS Console → **RDS** → **Create database**.
2. Choose **Standard create** → Engine **PostgreSQL** (16.x is fine).
3. Templates → **Free tier** (this picks `db.t3.micro` and free storage —
   important if you're paying out of pocket for a portfolio project).
4. Settings: DB instance identifier `rag-assistant-db`, master username
   `postgres`, and set/save a master password.
5. Connectivity: for now, set **Public access → Yes** so you can connect
   from your laptop while developing. Under the VPC security group,
   **edit inbound rules** afterward to allow port `5432` only from **your
   IP** (not `0.0.0.0/0` — that's open to the entire internet).
6. Additional configuration → set **Initial database name** to
   `rag_assistant`.
7. Create the database and wait a few minutes for status **Available**.
8. Copy the **Endpoint** shown on the instance's detail page — that's your
   `RDS_HOST`.

> Cost note: `db.t3.micro` is free-tier eligible for 12 months on a new
> AWS account (750 hrs/month). After that, or outside free tier, it's a
> low hourly cost — but **stop or delete the instance** when you're not
> actively working on this project so it doesn't run up charges.

### 2. Configure the app

```bash
cd backend
cp .env.example .env
```

Edit `.env` and fill in the real endpoint, database name, username, and
password from Step 1. `.env` is already in `.gitignore` — never commit it.

```bash
pip install -r requirements.txt   # now includes psycopg2-binary + python-dotenv
```

### 3. Run against RDS instead of SQLite

```bash
USE_POSTGRES=true uvicorn main:app --reload --port 8000
```

Everything else — the `/docs` Swagger UI, the Angular frontend, the
milestone checklist above — works identically. Only the storage backend
changed. If the connection fails, the most common causes are: the
security group doesn't allow your current IP (your home IP can change),
or `RDS_SSLMODE` needs adjusting for your network.

### 4. Deploying to Lambda later

When you get to the Lambda deployment step, the Lambda function's
execution role/VPC needs network access to the RDS instance (usually by
placing the Lambda inside the same VPC as the RDS instance), and the same
`RDS_*` environment variables get set as Lambda environment variables
instead of a local `.env` file — never bake credentials into the deployed
code.
