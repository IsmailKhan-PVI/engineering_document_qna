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
from .models import (
    AskRequest, AskResponse, IngestResponse, Source, 
    UploadJobResponse, JobStatusResponse, JobCancelResponse
)
from .rag import RAGStore
from .llm import answer_question
from .task_queue import get_task_queue
from .tasks import ingest_pdf_task

logger = logging.getLogger(__name__)

app = FastAPI(title="Engineering Document RAG", version="0.1.0")
app.mount("/static", StaticFiles(directory=Path(__file__).resolve().parent.parent / "static"), name="static")

rag = RAGStore()
query_logger = QueryLogger(QUERY_LOG_DB) if QUERY_LOGGING_ENABLED else None
task_queue = get_task_queue()


@app.get("/")
def index():
    return FileResponse(Path(__file__).resolve().parent.parent / "static" / "index.html")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/upload", response_model=IngestResponse)
async def upload_pdf(file: UploadFile = File(...)):
    """Synchronous upload endpoint (backward compatible)."""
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


@app.post("/upload-async", response_model=UploadJobResponse)
async def upload_pdf_async(file: UploadFile = File(...)):
    """
    Asynchronous upload endpoint. Returns immediately with a job ID.
    Use /job/{job_id} to check status while the PDF is being processed in the background.
    """
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    safe_name = Path(file.filename).name
    destination = UPLOAD_DIR / safe_name

    # Save the file
    with destination.open("wb") as output:
        while chunk := await file.read(1024 * 1024):
            output.write(chunk)

    # Submit ingestion task to background queue
    # Create a closure that captures the pdf path
    def ingest_task():
        return ingest_pdf_task(str(destination), rag)
    
    job_id = task_queue.submit_job(
        job_type="ingest_pdf",
        func=ingest_task,
        input_data={"filename": safe_name},
    )

    return UploadJobResponse(
        job_id=job_id,
        status="pending",
        message=f"PDF upload queued for processing. Use /job/{job_id} to check status.",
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


@app.get("/job/{job_id}", response_model=JobStatusResponse)
def get_job_status(job_id: str):
    """
    Get the status of a background job.
    
    - Pending: Job is waiting to be processed
    - Running: Job is currently processing
    - Completed: Job finished successfully (result field contains the response)
    - Failed: Job encountered an error (error field contains details)
    """
    status = task_queue.get_job_status(job_id)
    if not status:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found.")
    
    # Convert result to IngestResponse if job_type is ingest_pdf and result exists
    result = None
    if status.get("result") and status["job_type"] == "ingest_pdf":
        try:
            result = IngestResponse(**status["result"])
        except Exception:
            pass
    
    return JobStatusResponse(
        job_id=status["job_id"],
        status=status["status"],
        job_type=status["job_type"],
        created_at=status.get("created_at"),
        started_at=status.get("started_at"),
        completed_at=status.get("completed_at"),
        result=result,
        error=status.get("error"),
    )


@app.post("/job/{job_id}/cancel", response_model=JobCancelResponse)
def cancel_job(job_id: str):
    """
    Cancel a pending or running job.
    
    Returns success=True if cancelled, False if job was already completed/failed or not found.
    """
    cancelled = task_queue.cancel_job(job_id)
    return JobCancelResponse(
        job_id=job_id,
        cancelled=cancelled,
        message="Job cancelled successfully." if cancelled else "Could not cancel job (may be completed or not found).",
    )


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
