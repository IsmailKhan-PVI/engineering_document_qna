"""
Background job definitions for async processing.
"""

import logging
from pathlib import Path
from typing import Dict, Any

logger = logging.getLogger(__name__)


def ingest_pdf_task(pdf_path: str, rag_store=None) -> Dict[str, Any]:
    """
    Background task to ingest a PDF file.
    
    Args:
        pdf_path: Path to the PDF file
        rag_store: Optional RAGStore instance (injected by task executor)
    
    Returns:
        Dict with ingestion results
    """
    # Import here to avoid circular imports
    if rag_store is None:
        from .rag import RAGStore
        rag_store = RAGStore()
    
    logger.info(f"Starting PDF ingestion for {pdf_path}")
    
    pdf_path_obj = Path(pdf_path)
    if not pdf_path_obj.exists():
        raise FileNotFoundError(f"PDF file not found: {pdf_path}")
    
    try:
        count, reused, active_document = rag_store.ingest_pdf(pdf_path_obj)
        
        result = {
            "document": active_document,
            "chunks": count,
            "reused": reused,
            "message": (
                "Identical PDF already indexed. Reusing existing chunks and embeddings; "
                "no reprocessing was performed."
                if reused
                else "PDF extracted, chunked, embedded, and saved to LanceDB."
            ),
        }
        
        logger.info(f"PDF ingestion completed for {pdf_path}: {count} chunks, reused={reused}")
        return result
        
    except Exception as exc:
        logger.exception(f"PDF ingestion failed for {pdf_path}")
        raise
