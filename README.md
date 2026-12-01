# Engineering Document RAG — FastAPI

Local RAG application using FastAPI, Docling HybridChunker, BGE-M3, LanceDB and Qwen3.

## Architecture

PDF -> Docling -> HybridChunker -> BGE-M3 -> LanceDB -> vector search -> Qwen3

## 1. Create environment

Windows PowerShell:

```powershell
conda create -n engineering-rag python=3.11
conda activate engineering-rag
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

The pinned direct dependencies reflect the Windows `ragOnFastApi` Conda
environment. Transitive dependencies are resolved by pip, so this is not a
complete lockfile. The PyTorch packages target CUDA 13; GPU inference requires
a compatible NVIDIA GPU and driver. CPU-only or other platforms may require
different PyTorch wheels.

## 2. Run

```powershell
uvicorn app.main:app --reload
```

Open:

- http://127.0.0.1:8000/
- http://127.0.0.1:8000/docs

## 3. Use

1. Select a PDF.
2. Click **Upload & Index**.
3. Docling extracts the PDF.
4. HybridChunker creates structure-aware chunks.
5. BGE-M3 creates embeddings.
6. Chunks and metadata are saved in `data/lancedb`.
7. Ask a question.
8. The application embeds the question, retrieves the nearest chunks, and sends those chunks to Qwen.

## API

### POST /upload

Multipart upload:

```bash
curl -X POST http://127.0.0.1:8000/upload -F "file=@report.pdf"
```

### POST /ask

```json
{
  "question": "What is the rated AC power of the BESS?",
  "top_k": 5
}
```

## Notes

BGE-M3 is configured for CPU by default. Qwen uses `device_map="auto"`, so Transformers can place it on available hardware.

For a 12 GB GPU, keeping the embedding model on CPU is intentional so the embedding model and generation model do not compete for VRAM.

The first run downloads the Hugging Face models.

## Next improvements

- Background ingestion jobs for large PDFs
- Document list/delete endpoints
- Per-document filtering
- Reranking
- Streaming Qwen responses
- Chat history
- Hybrid BM25 + vector retrieval
- Better source citations and PDF page links
- Authentication
- Docker deployment
