from pathlib import Path
import time
import logging
from fastapi import FastAPI, File, HTTPException, UploadFile, Header, Depends
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from typing import Optional

from .config import (
    UPLOAD_DIR, RERANK_ENABLED, RETRIEVE_K, QUERY_LOG_DB, QUERY_LOGGING_ENABLED,
    ADMIN_ENDPOINTS_ENABLED, ADMIN_API_KEY
)
from .security import auth
from .logging_module import QueryLogger
from .reranker import rerank
from .models import AskRequest, AskResponse, IngestResponse, Source
from .rag import RAGStore
from .llm import answer_question

logger = logging.getLogger(__name__)

app = FastAPI(title="Engineering Document RAG", version="0.1.0")
app.mount("/static", StaticFiles(directory=Path(__file__).resolve().parent.parent / "static"), name="static")

rag = RAGStore()
query_logger = QueryLogger(QUERY_LOG_DB) if QUERY_LOGGING_ENABLED else None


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
    start_time = time.time()
    success = False
    error_message = None
    num_sources = 0
    answer_length = 0

    try:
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

        num_sources = len(sources)
        answer_length = len(answer) if answer else 0
        success = True

        response = AskResponse(
            answer=answer,
            sources=[Source(**source) for source in sources],
        )

    except HTTPException as e:
        error_message = e.detail
        raise
    except Exception as e:
        error_message = str(e)
        raise
    finally:
        response_time_ms = (time.time() - start_time) * 1000
        if query_logger:
            query_logger.log_query(
                query=request.question,
                document=rag.current_document,
                top_k=request.top_k,
                num_sources=num_sources,
                answer_length=answer_length,
                success=success,
                error_message=error_message,
                response_time_ms=response_time_ms,
            )

    return response


@app.get("/analytics/summary")
def get_analytics_summary(x_admin_key: Optional[str] = Header(None)):
    """Return summary statistics about logged queries.
    
    Requires admin API key via X-Admin-Key header.
    """
    auth.verify_admin_key(x_admin_key)
    
    if not query_logger:
        raise HTTPException(status_code=503, detail="Query logging is disabled.")
    return query_logger.get_query_summary()


@app.get("/analytics/recent-queries")
def get_recent_queries(limit: int = 10, x_admin_key: Optional[str] = Header(None)):
    """Return the most recent logged queries.

    Requires admin API key via X-Admin-Key header.
    
    Args:
        limit: Maximum number of queries to return (default: 10, max: 100)
        x_admin_key: Admin API key for authentication
    """
    auth.verify_admin_key(x_admin_key)
    
    if not query_logger:
        raise HTTPException(status_code=503, detail="Query logging is disabled.")
    
    limit = min(limit, 100)  # Cap at 100 for performance
    return {"queries": query_logger.get_recent_queries(limit)}


@app.get("/analytics/document-queries")
def get_document_queries(document: str, x_admin_key: Optional[str] = Header(None)):
    """Return all queries for a specific document.

    Requires admin API key via X-Admin-Key header.
    
    Args:
        document: The document filename
        x_admin_key: Admin API key for authentication
    """
    auth.verify_admin_key(x_admin_key)
    
    if not query_logger:
        raise HTTPException(status_code=503, detail="Query logging is disabled.")
    
    return {"document": document, "queries": query_logger.get_queries_by_document(document)}


@app.post("/analytics/export")
def export_query_logs(output_filename: str = "query_logs.json", x_admin_key: Optional[str] = Header(None)):
    """Export all logged queries to a JSON file.
    
    Requires admin API key via X-Admin-Key header.
    
    Args:
        output_filename: Name of the output file
        x_admin_key: Admin API key for authentication
    """
    auth.verify_admin_key(x_admin_key)
    
    if not query_logger:
        raise HTTPException(status_code=503, detail="Query logging is disabled.")
    
    output_path = UPLOAD_DIR.parent / output_filename
    query_logger.export_to_json(output_path)
    return {"message": f"Queries exported to {output_path}", "file": str(output_path)}
