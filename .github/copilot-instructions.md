# Copilot Instructions

Local RAG app over PDFs: FastAPI → Docling (`DocumentConverter` + `HybridChunker`) → BGE-M3 embeddings → LanceDB → Qwen3 generation.

## Run / build / test

```powershell
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload      # UI at /, Swagger at /docs, health at /health
```

- There is no test suite, linter, or build config. Manual testing uses `API_TESTING_CURL.bat|.sh` and `QUICK_TEST_COMMANDS.md`.
- First run downloads HF models (BGE-M3, Qwen); both are lazy-loaded on first use via `lru_cache`.
- Config is read from environment variables in `app/config.py` (see `.env.example`: `EMBEDDING_MODEL`, `QWEN_MODEL`, `EMBEDDING_DEVICE`, `TOP_K`, `MAX_NEW_TOKENS`). `.env` is not auto-loaded.

## Architecture

- `app/main.py` – routes (`/upload`, `/ask`, `/current-document`, `/health`, static UI from `static/index.html`). A single module-level `RAGStore` instance holds all state.
- `app/rag.py` – `RAGStore`: ingestion, dedup, and search against the LanceDB table `document_chunks` (`data/lancedb`).
- `app/embeddings.py` – SentenceTransformer wrapper; vectors are normalized, search uses cosine distance (`score = 1 - _distance`).
- `app/reranker.py` – cross-encoder rerank (`BAAI/bge-reranker-v2-m3`). `/ask` retrieves `RETRIEVE_K` (50) candidates, reranks, keeps `top_k`; `score` becomes the rerank score and the vector similarity moves to `vector_score`. Disable with `RERANK_ENABLED=false`.
- `app/llm.py` – builds the context prompt from sources and runs Qwen. On CUDA it loads onto GPU 0, 4-bit (bitsandbytes) when VRAM < 10 GB (`QWEN_QUANTIZATION=auto|4bit|8bit|none`); otherwise CPU. `requirements.txt` pins the CUDA torch build (`+cu130` via `--extra-index-url`), not the default CPU wheel. Embedding/reranker stay on CPU so they don't compete for VRAM.
- `app/models.py` – Pydantic request/response models.
- `GET /pdf/{filename}` serves uploaded PDFs inline. `static/index.html` has an inline "Document viewer" card (PDF.js vendored in `static/vendor/`, no CDN) that shows the current document on load/upload; clicking a source card jumps it to the cited page and highlights the chunk's `boxes`.
- Chunk rows carry `boxes` (JSON string of `{page,l,t,r,b}` as 0–1 fractions, top-left origin) built from Docling `chunk.meta.doc_items[*].prov`; `page` is the first box's page. `RAGStore.__init__` adds an empty `boxes` column to older tables, so documents indexed before this must be re-indexed to get highlights.

## Key conventions

- **Single "current document" model**: `/ask` only searches chunks of `rag.current_document` (most recently uploaded/indexed PDF, restored at startup from `data/document_index.json` / upload mtimes). Search filters with `document = '<filename>'`; use `RAGStore._sql_string` to escape filenames in LanceDB filter expressions.
- **Dedup by content**: `data/document_index.json` maps SHA-256 of PDF → filename. Re-uploading identical content reuses existing chunks, deletes the duplicate upload, and returns `reused=True`. Uploading a changed file with the same filename deletes the old chunks first.
- Chunk rows: `id` (`<filename>:<i>`), `document`, `page`, `headings`, `text` (contextualized via `chunker.contextualize`), `vector`. Page/headings are extracted defensively from `chunk.meta`.
- Uploads are stored by `Path(file.filename).name` in `data/uploads`; only `.pdf` accepted. Errors map to `HTTPException` (400/404/500).
- `/documents` endpoint is intentionally commented out in `main.py`.
- The many root-level `*.md` guides and `CRUD_EXAMPLES.py` (transaction/CRUD docs) are reference material and don't describe code in `app/`.
