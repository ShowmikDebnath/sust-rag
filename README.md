# AskAboutSUST (SUST-RAG)

An intelligent question-answering system for university notices. Students ask in
**Bangla or English** and get answers taken **only from approved notices**, each
with its source. If the notices do not contain the answer, the system says so
instead of guessing.

> **Status: pre-defence prototype.** This is the working core. Login, hybrid
> retrieval, structured (SQL) querying, version-conflict detection and a full
> evaluation are planned for the final defence. See [Roadmap](#roadmap).

Master's project, Institute of Information and Communication Technology (IICT),
Shahjalal University of Science and Technology.

## Screenshots

| Ask page | Admin review |
|---|---|
| ![Ask page](docs/Screenshots/2.ask_page.png) | ![Admin page](docs/Screenshots/3.Admin_page.png) |

## The problem

University information is spread across scanned notices posted on social media,
PDFs, and spreadsheets. Students cannot search it, notices get revised without
a clear trail, and scanned images cannot be read by ordinary search tools.

## What works today

- Upload a notice (image or PDF) and read its text with OCR (Bangla and English)
- Automatic extraction of notice date, memo number, session, language and a
  "revised" hint
- **Admin review before anything becomes searchable**: the admin compares the
  scan with the extracted text, fixes mistakes and approves
- Document versions: a revision of a notice replaces the old version, which is
  kept as history; exact duplicate files are rejected
- Semantic search over approved notices with a multilingual embedding model
- Answers generated only from retrieved text, with numbered citations
- Two layers of "I don't know": weak retrieval, or the model finding no answer
  in the sources

## How it works

```
Upload ──> OCR ──> metadata extraction ──> DRAFT version
                                              │ admin reviews and corrects
                                              ▼
                                       APPROVED version
                                              │ split into chunks, embed
                                              ▼
                              PostgreSQL + pgvector (Supabase)

Question ──> embed ──> nearest chunks ──> score too low? ──> "not found"
                                              │ no
                                              ▼
                              LLM answers only from numbered sources
                                              │
                                              ▼
                       answer with citations, or "not found"
```

## Tech stack

| Part | Choice |
|---|---|
| Backend | Python, FastAPI, SQLAlchemy |
| Database and vectors | PostgreSQL with pgvector (Supabase) |
| OCR | Tesseract (Bangla + English) |
| Embeddings | BAAI/bge-m3, run locally |
| Answer model | `openai/gpt-oss-120b` through Groq |
| Frontend | Plain HTML, CSS and JavaScript |

## API overview

| Endpoint | Purpose |
|---|---|
| `POST /documents/upload` | Upload a file, run OCR, save a draft |
| `GET /documents/versions` | List versions (`?status=draft`) |
| `GET /documents/versions/{id}` | One version in full |
| `PATCH /documents/versions/{id}` | Edit a draft |
| `POST /documents/versions/{id}/approve` | Approve (optionally as a revision) |
| `DELETE /documents/versions/{id}` | Delete a draft |
| `GET /documents/versions/{id}/file` | The original uploaded file |
| `GET /search` | Raw nearest chunks (for debugging) |
| `POST /ask` | Answer a question with sources |

## Run it locally

Requirements: Python 3.10 or newer, [Tesseract](https://github.com/tesseract-ocr/tesseract)
with Bangla data, a free [Supabase](https://supabase.com) project and a free
[Groq](https://console.groq.com) API key.

```bash
# 1. Clone and install
git clone https://github.com/ShowmikDebnath/sust-rag.git
cd sust-rag/backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 2. OCR engine (macOS)
brew install tesseract tesseract-lang

# 3. Configure: copy the template and fill in your own values
cp .env.example .env
```

In Supabase, open the SQL editor and run `create extension if not exists vector;`.
Use the **Session pooler** connection string, written as
`postgresql+psycopg://...`, as `DATABASE_URL`. Never commit `.env`.

```bash
# 4. Create the tables
python -m scripts.create_tables

# 5. Start the backend
uvicorn app.main:app --reload

# 6. In a second terminal, start the frontend
cd ../frontend
python3 -m http.server 5500
```

Open http://localhost:5500. Upload notices on the **Admin** page, review and
approve them, then ask questions on the **Ask** page. The first question or
approval is slow while the embedding model (about 2 GB) downloads and loads.

## Project structure

```
backend/
  app/
    api/          documents, search and ask endpoints
    core/         settings
    db/           models and database session
    ingestion/    OCR, text cleanup, chunking, embeddings, indexing
    retrieval/    vector search
    generation/   prompt, answer, citation checks
    schemas/      request and response models
  scripts/        table creation, indexing, experiments
  tests/
frontend/         landing, ask and admin pages
docs/             observations log, screenshots
evaluation/       test questions (in progress)
```

## Early findings

Details and evidence are in [`docs/observations.md`](docs/observations.md).

- Scanned **tables** are unreliable with OCR, so notices need human review.
- A multilingual embedding model (bge-m3) answered a Bangla question about an
  English notice correctly, and clearly separated unanswerable questions;
  a smaller model did not.
- Plain vector search can rank the right passage third, which motivates
  hybrid retrieval with re-ranking.
- Questions that look up or count table rows ("how many students registered?")
  cannot be answered by retrieval alone, which motivates a structured SQL route.
- Language models sometimes add details the notice does not state, so answer
  verification is needed.

## Roadmap

| Planned | Status |
|---|---|
| Admin login and role-based access | Planned |
| Query routing and Text-to-SQL over structured records | Planned |
| Hybrid retrieval (keyword + semantic) with re-ranking | Planned |
| Version comparison and conflict detection | Planned |
| Answer verification and confidence | Planned |
| Query history, feedback and admin analytics | Planned |
| Evaluation against a plain-RAG baseline | In progress |

## Limitations

- No authentication yet, so run it only on a trusted machine.
- OCR output must be reviewed by an admin before approval.
- The embedding model runs locally; free hosting tiers cannot hold it.
- The current data set is small.

## Privacy

Only public notices belong in this system. Documents with personal data, such as
student lists, are not committed and must not be indexed in a shared demo.

## Author

Showmik Debnath, Master's in Information Technology, IICT, SUST.

Supervisor: Prof. Dr. Mohammad Reza Selim.