from pathlib import Path
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .config import UPLOAD_DIR, RERANK_ENABLED, RETRIEVE_K
from .reranker import rerank
from .models import AskRequest, AskResponse, IngestResponse, Source
from .rag import RAGStore
from .llm import answer_question

app = FastAPI(title="Engineering Document RAG", version="0.1.0")
app.mount("/static", StaticFiles(directory=Path(__file__).resolve().parent.parent / "static"), name="static")

rag = RAGStore()


@app.get("/")
def index():
    return FileResponse(Path(__file__).resolve().parent.parent / "static" / "index.html")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/upload", response_model=IngestResponse)
async def upload_pdf(file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    safe_name = Path(file.filename).name
    destination = UPLOAD_DIR / safe_name

    with destination.open("wb") as output:
        while chunk := await file.read(1024 * 1024):
            output.write(chunk)

    try:
        count, reused, active_document = rag.ingest_pdf(destination)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {exc}") from exc

    if reused:
        message = "Identical PDF already indexed. Reusing existing chunks and embeddings; no reprocessing was performed."
    else:
        message = "PDF extracted, chunked, embedded, and saved to LanceDB."

    return IngestResponse(
        document=active_document,
        chunks=count,
        reused=reused,
        message=message,
    )


@app.get("/pdf/{filename}")
def get_pdf(filename: str):
    path = UPLOAD_DIR / Path(filename).name
    if path.suffix.lower() != ".pdf" or not path.is_file():
        raise HTTPException(status_code=404, detail="PDF not found.")
    return FileResponse(path, media_type="application/pdf", content_disposition_type="inline")


@app.get("/current-document")
def current_document():
    return {"document": rag.current_document}


# @app.get("/documents")
# def documents():
#     """Return every currently indexed PDF and its metadata."""
#     return {"documents": rag.list_documents()}


@app.post("/ask", response_model=AskResponse)
def ask(request: AskRequest):
    if not rag.current_document:
        raise HTTPException(status_code=404, detail="No current PDF. Upload a PDF first.")

    if RERANK_ENABLED:
        candidates = rag.search(request.question, max(RETRIEVE_K, request.top_k), rag.current_document)
        try:
            sources = rerank(request.question, candidates, request.top_k)
        except Exception as exc:
            raise HTTPException(status_code=500, detail=f"Reranking failed: {exc}") from exc
    else:
        sources = rag.search(request.question, request.top_k, rag.current_document)
    if not sources:
        raise HTTPException(status_code=404, detail=f"No searchable content found in the current document: {rag.current_document}")

    try:
        answer = answer_question(request.question, sources)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Qwen inference failed: {exc}") from exc

    return AskResponse(
        answer=answer,
        sources=[Source(**source) for source in sources],
    )
