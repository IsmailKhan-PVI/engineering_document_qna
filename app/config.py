from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
LANCEDB_DIR = DATA_DIR / "lancedb"

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
LANCEDB_DIR.mkdir(parents=True, exist_ok=True)

EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "BAAI/bge-m3")
QWEN_MODEL = os.getenv("QWEN_MODEL", "Qwen/Qwen3-4B-Instruct-2507")
QWEN_QUANTIZATION = os.getenv("QWEN_QUANTIZATION", "auto").lower()  # auto | 4bit | 8bit | none
EMBEDDING_DEVICE = os.getenv("EMBEDDING_DEVICE", "cpu")
TOP_K = int(os.getenv("TOP_K", "5"))
MAX_NEW_TOKENS = int(os.getenv("MAX_NEW_TOKENS", "512"))
RERANK_ENABLED = os.getenv("RERANK_ENABLED", "true").lower() in ("1", "true", "yes")
RERANKER_MODEL = os.getenv("RERANKER_MODEL", "BAAI/bge-reranker-v2-m3")
RERANKER_DEVICE = os.getenv("RERANKER_DEVICE", "cpu")
RETRIEVE_K = int(os.getenv("RETRIEVE_K", "50"))
TABLE_NAME = "document_chunks"
INDEX_MANIFEST = DATA_DIR / "document_index.json"
