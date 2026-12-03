# Chat with your PDF

Upload a PDF and ask questions about it. Answers stream in as they are generated, cite page numbers such as `[p. 4]`, and each citation opens the PDF at that page with the source passage highlighted.

- **Backend:** Python 3.12, FastAPI, PyMuPDF with a Tesseract OCR fallback, ChromaDB (one collection per document)
- **Retrieval:** top 20 by cosine similarity, reranked to 6 with MMR. Follow-up questions are rewritten into standalone queries.
- **LLM:** Google Gemini by default. Anthropic and OpenAI are also supported.
- **Embeddings:** OpenAI `text-embedding-3-small` by default. Gemini or local sentence-transformers are also supported.
- **Frontend:** React, Vite, Tailwind and react-pdf, in a split view with the PDF on the left and chat on the right

## Project layout

```
.
├── .env.example            # copy to backend/.env and add your keys
├── docker-compose.yml      # backend + nginx frontend, one command
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt    requirements-local.txt (optional sentence-transformers)
│   ├── pytest.ini
│   ├── app/
│   │   ├── main.py         # create_app() factory, CORS, cleanup lifespan
│   │   ├── config.py       # settings from env and .env
│   │   ├── errors.py       # corrupted, scanned_no_text, api_failure
│   │   ├── models.py       deps.py
│   │   ├── routes/         # documents.py, chat.py
│   │   └── services/       # pdf_parser, chunker, embeddings, vector_store, indexer,
│   │                       # retriever, llm, prompts, answering, summary, registry,
│   │                       # rate_limiter, cleanup, container
│   └── tests/              # 53 tests, no API keys needed
└── frontend/
    ├── Dockerfile          # node build, then nginx
    ├── nginx.conf          # /api proxy with buffering off for SSE
    └── src/                # App.tsx, components/, lib/
```

## Quick start (Docker)

```bash
cp .env.example backend/.env     # then add your keys to backend/.env
docker compose up --build
```

Open **http://localhost:3000**. Only the frontend port is published. The backend is reachable through nginx at `/api`.

The default setup needs two keys: Gemini for answers and OpenAI for embeddings. To use one key, set `EMBEDDING_PROVIDER=gemini` and `EMBEDDING_MODEL=gemini-embedding-001`.

## Local development (without Docker)

**Backend** (Python 3.11+; Tesseract is optional, for scanned PDFs):

```bash
cd backend
python -m venv .venv && source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp ../.env.example .env                                  # then add your keys
uvicorn app.main:create_app --factory --reload --port 8000
```

**Frontend** (Node 22 recommended):

```bash
cd frontend
npm install
npm run dev                                              # http://localhost:5173, /api proxied to :8000
```

**Tests:**

```bash
cd backend && pytest
```

The suite uses fake embeddings and a fake LLM, so it needs no keys and no network.

## API

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/upload` | Multipart `file`. Returns `202 {document_id, status}`. 415 for non-PDF, 413 for oversized. |
| `GET` | `/documents/{id}/status` | `{status, stage, progress, page_count, summary, starter_questions, error_code, error_message}` |
| `GET` | `/documents/{id}/file` | The stored PDF, for the viewer |
| `POST` | `/chat` | Body `{document_id, question, history}`. Returns `text/event-stream`. Rate limited: 429 with `Retry-After`. |
| `DELETE` | `/documents/{id}` | Removes the PDF, vectors and registry entry (204) |
| `GET` | `/health` | Liveness probe |

Chat events:

```
event: sources  data: {"standalone_question": "...", "sources": [{"chunk_id": "p4-c0", "page": 4, "text": "...", "score": 0.81}]}
event: token    data: {"text": "The refund window is "}
event: done     data: {"citation_map": {"4": ["p4-c0"]}}
event: error    data: {"code": "api_failure", "message": "..."}
```

## Error states

| Situation | What the user sees |
|---|---|
| Not a PDF (magic bytes are checked and the filename is ignored) | Rejected with 415 |
| Over 50 MB | Rejected with 413 |
| Corrupted or encrypted PDF | Status `error`, code `corrupted` |
| Scanned PDF with no OCR text (or Tesseract missing) | Status `error`, code `scanned_no_text` |
| Bad key, no credits, or provider outage | Indexing: `api_failure`. Chat: an `error` event. |
| Question not in the document | "I couldn't find that in the document." |
| Too many questions | 429 |

Summary generation is non-fatal. If it fails, the document still becomes ready, without a summary.

## Swapping models

All choices come from `backend/.env`:

```env
LLM_PROVIDER=anthropic
LLM_MODEL=claude-sonnet-5-5
ANTHROPIC_API_KEY=...

EMBEDDING_PROVIDER=gemini
EMBEDDING_MODEL=gemini-embedding-001
```

Changing the embedding model requires re-uploading existing documents, because vectors from different models can't be compared. To add a provider, implement `complete` and `stream` in `backend/app/services/llm.py` and add a branch to `build_llm()`.

## Security notes

- The file must start with `%PDF-`. It is stored under a UUID name, so the client filename never reaches the filesystem.
- Document IDs must be canonical UUIDs, which blocks path traversal.
- Access is by capability: anyone with a document ID can query it. Add authentication before exposing this publicly.
- Rate limiting uses the client IP. Behind nginx, `X-Real-IP` is used, so set `TRUST_PROXY=false` if you expose the backend directly.
- Retrieved text is wrapped in a prompt that treats it as data. This reduces prompt-injection risk but doesn't remove it.

## Known limitations

- Documents stuck in `processing` after a restart stay that way. Orphaned `.part` files from interrupted uploads are not cleaned up.
- The registry and rate limiter are in-process, so run one worker.
- Highlighting matches text-layer items against the cited chunk. Very short items are skipped, and complex layouts may highlight only part of a passage.
- The Docker images have not been built in the environment where this was written.
