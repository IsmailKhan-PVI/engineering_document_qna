from pathlib import Path
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .config import UPLOAD_DIR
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
        count = rag.ingest_pdf(destination)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {exc}") from exc

    return IngestResponse(
        document=safe_name,
        chunks=count,
        message="PDF extracted, chunked, embedded, and saved to LanceDB.",
    )


@app.get("/current-document")
def current_document():
    return {"document": rag.current_document}


@app.post("/ask", response_model=AskResponse)
def ask(request: AskRequest):
    if not rag.current_document:
        raise HTTPException(status_code=404, detail="No current PDF. Upload a PDF first.")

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
