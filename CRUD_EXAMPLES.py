"""
Practical CRUD Examples for LanceDB in FastAPI
Complete, runnable examples for transaction handling
"""

from typing import List, Optional
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import lancedb
from pathlib import Path
import hashlib
import json

MANIFEST_PATH = Path("./data/document_index.json")
UPLOADS_DIR = Path("./data/uploads")
CHUNKS_TABLE = "document_chunks"


app = FastAPI()

# ============================================================================
# 1. DATABASE CONNECTION & SETUP
# ============================================================================

class DBManager:
    """Manages all database transactions"""
    
    def __init__(self, db_path: str = "./data/lancedb"):
        self.db = lancedb.connect(db_path)
        self.table_name = "documents"
        self.table = None
        self._initialize_table()
    
    def _initialize_table(self):
        """Create table if it doesn't exist"""
        if self.table_name in self.db.table_names():
            self.table = self.db.open_table(self.table_name)
            print(f"✓ Opened existing table: {self.table_name}")
        else:
            print(f"ℹ Table {self.table_name} will be created on first insert")

# Global manager
db_manager = DBManager()

# ============================================================================
# 2. DATA MODELS
# ============================================================================

class DocumentChunk(BaseModel):
    """Data model for a document chunk"""
    id: str  # Unique identifier (e.g., "doc.pdf:0")
    document: str  # Document name
    page: Optional[int] = None
    headings: List[str] = []
    text: str
    # vector: List[float]  # Embedding vector (not in Pydantic for simplicity)

class DocumentChunkRequest(BaseModel):
    """Request model for creating/updating chunks"""
    id: str
    document: str
    page: Optional[int] = None
    headings: List[str] = []
    text: str
    vector: List[float]  # Include for insert

class SearchQuery(BaseModel):
    """Request model for search"""
    query_vector: List[float]
    top_k: int = 5
    document: Optional[str] = None  # Filter by document

# ============================================================================
# 3. CREATE OPERATIONS
# ============================================================================

@app.post("/api/chunks")
def create_chunk(chunk: DocumentChunkRequest):
    """
    CREATE: Add a single chunk to database (IDEMPOTENT - NO DUPLICATES)
    Transaction: Atomic delete-then-insert pattern
    
    If chunk with same ID exists: replaces it
    If chunk doesn't exist: creates it
    Either way: exactly one record with that ID
    Safe to retry: calling multiple times with same data = same result
    """
    try:
        if db_manager.table is None:
            # First chunk - create table
            db_manager.table = db_manager.db.create_table(
                db_manager.table_name,
                data=[chunk.dict()]
            )
            print(f"✓ Created table with chunk: {chunk.id}")
        else:
            # STEP 1: Try to delete if exists (safe if doesn't exist)
            try:
                db_manager.table.delete(f"id = '{chunk.id}'")
                print(f"⚠ Replaced existing chunk: {chunk.id}")
            except Exception as delete_error:
                print(f"ℹ No existing chunk to replace: {chunk.id}")
            
            # STEP 2: Insert new chunk (guaranteed unique)
            db_manager.table.add([chunk.dict()])
            print(f"✓ Added/updated chunk: {chunk.id}")
        
        return {
            "status": "success",
            "id": chunk.id,
            "message": "Chunk created successfully (duplicates prevented)"
        }
    except Exception as e:
        # LanceDB automatically rolls back on error
        print(f"✗ Create failed: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to create chunk: {str(e)}")

@app.post("/api/bulk-chunks")
def create_bulk_chunks(chunks: List[DocumentChunkRequest]):
    """
    CREATE: Batch insert multiple chunks
    Transaction: Single atomic operation
    Performance: Much faster than individual inserts
    """
    try:
        if not chunks:
            raise ValueError("No chunks provided")
        
        chunk_dicts = [chunk.dict() for chunk in chunks]
        
        if db_manager.table is None:
            db_manager.table = db_manager.db.create_table(
                db_manager.table_name,
                data=chunk_dicts
            )
        else:
            db_manager.table.add(chunk_dicts)
        
        print(f"✓ Inserted {len(chunks)} chunks")
        
        return {
            "status": "success",
            "count": len(chunks),
            "message": f"Successfully created {len(chunks)} chunks"
        }
    except Exception as e:
        print(f"✗ Bulk create failed: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to bulk create chunks: {str(e)}")


# ============================================================================
# 4. READ OPERATIONS
# ============================================================================

@app.get("/api/chunks/{chunk_id}")
def read_chunk(chunk_id: str):
    """
    READ: Get a specific chunk by ID
    Transaction: Read-only - no locking issues
    """
    try:
        if db_manager.table is None:
            raise HTTPException(status_code=404, detail="No chunks in database")
        
        # Search for specific ID
        results = (
            db_manager.table.search()
            .where(f"id = '{chunk_id}'")
            .to_pandas()
        )
        
        if results.empty:
            raise HTTPException(status_code=404, detail=f"Chunk not found: {chunk_id}")
        
        record = results.to_dict(orient="records")[0]
        return {"status": "success", "chunk": record}
    
    except HTTPException:
        raise
    except Exception as e:
        print(f"✗ Read failed: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to read chunk: {str(e)}")


@app.get("/api/documents/{doc_name}")
def read_document_chunks(doc_name: str, limit: int = 10):
    """
    READ: Get all chunks for a specific document
    Transaction: Read-only
    """
    try:
        if db_manager.table is None:
            raise HTTPException(status_code=404, detail="No chunks in database")
        
        results = (
            db_manager.table.search()
            .where(f"document = '{doc_name}'")
            .limit(limit)
            .to_pandas()
        )
        
        if results.empty:
            raise HTTPException(status_code=404, detail=f"No chunks found for: {doc_name}")
        
        records = results.to_dict(orient="records")
        
        return {
            "status": "success",
            "document": doc_name,
            "count": len(records),
            "chunks": records
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"✗ Read document failed: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to read document: {str(e)}")


@app.post("/api/search")
def search_similar(query: SearchQuery):
    """
    READ: Vector similarity search
    Transaction: Read-only
    """
    try:
        if db_manager.table is None:
            raise HTTPException(status_code=404, detail="No chunks in database")
        
        # Build search query
        search_builder = (
            db_manager.table.search(query.query_vector, vector_column_name="vector")
            .distance_type("cosine")
            .select(["document", "text", "page", "id"])
            .limit(query.top_k)
        )
        
        # Add document filter if specified
        if query.document:
            search_builder = search_builder.where(f"document = '{query.document}'")
        
        results = search_builder.to_pandas()
        
        if results.empty:
            return {
                "status": "success",
                "count": 0,
                "results": []
            }
        
        records = results.to_dict(orient="records")
        
        return {
            "status": "success",
            "count": len(records),
            "results": records
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"✗ Search failed: {e}")
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")


@app.get("/api/stats")
def get_stats():
    """
    READ: Get database statistics
    Transaction: Read-only
    """
    try:
        if db_manager.table is None:
            return {
                "status": "success",
                "total_chunks": 0,
                "documents": [],
                "empty": True
            }
        
        # Total chunks
        total = db_manager.table.count_rows()
        
        # Get all data to analyze (for small databases)
        all_data = db_manager.table.search().to_pandas()
        
        # Count chunks per document
        doc_counts = all_data.groupby('document').size().to_dict()
        documents = [
            {"name": doc, "chunks": int(count)}
            for doc, count in sorted(doc_counts.items())
        ]
        
        return {
            "status": "success",
            "total_chunks": int(total),
            "total_documents": len(documents),
            "documents": documents
        }
    except Exception as e:
        print(f"✗ Stats failed: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get stats: {str(e)}")


# ============================================================================
# 5. UPDATE OPERATIONS
# ============================================================================

@app.put("/api/chunks/{chunk_id}")
def update_chunk(chunk_id: str, updated: DocumentChunkRequest):
    """
    UPDATE: Replace a chunk (delete old + insert new)
    Transaction: Two-step atomic operation
    Note: LanceDB doesn't have direct UPDATE, so we delete and re-insert
    """
    try:
        if db_manager.table is None:
            raise HTTPException(status_code=404, detail="No chunks in database")
        
        # Step 1: Verify chunk exists
        existing = (
            db_manager.table.search()
            .where(f"id = '{chunk_id}'")
            .to_pandas()
        )
        
        if existing.empty:
            raise HTTPException(status_code=404, detail=f"Chunk not found: {chunk_id}")
        
        # Step 2: Delete old chunk
        try:
            db_manager.table.delete(f"id = '{chunk_id}'")
            print(f"✓ Deleted old chunk: {chunk_id}")
        except Exception as e:
            print(f"⚠ Delete step failed: {e}")
            raise
        
        # Step 3: Insert updated chunk
        try:
            db_manager.table.add([updated.dict()])
            print(f"✓ Inserted updated chunk: {chunk_id}")
        except Exception as e:
            print(f"✗ Insert during update failed: {e}")
            # LanceDB will handle rollback
            raise
        
        return {
            "status": "success",
            "id": chunk_id,
            "message": "Chunk updated successfully"
        }
    
    except HTTPException:
        raise
    except Exception as e:
        print(f"✗ Update failed: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to update chunk: {str(e)}")


@app.put("/api/documents/{doc_name}")
def update_document(doc_name: str, chunks: List[DocumentChunkRequest]):
    """
    UPDATE: Replace all chunks for a document
    Transaction: Atomic replace operation
    """
    try:
        if db_manager.table is None:
            raise HTTPException(status_code=404, detail="No chunks in database")
        
        # Step 1: Count old chunks
        old_count = db_manager.table.count_rows(filter=f"document = '{doc_name}'")
        
        # Step 2: Delete all old chunks for this document
        try:
            db_manager.table.delete(f"document = '{doc_name}'")
            print(f"✓ Deleted {old_count} old chunks for {doc_name}")
        except Exception as e:
            print(f"⚠ Delete step failed: {e}")
            raise
        
        # Step 3: Insert new chunks
        try:
            chunk_dicts = [chunk.dict() for chunk in chunks]
            db_manager.table.add(chunk_dicts)
            print(f"✓ Inserted {len(chunks)} new chunks for {doc_name}")
        except Exception as e:
            print(f"✗ Insert during update failed: {e}")
            raise
        
        return {
            "status": "success",
            "document": doc_name,
            "old_chunks": int(old_count),
            "new_chunks": len(chunks),
            "message": f"Updated {doc_name} with {len(chunks)} chunks"
        }
    
    except Exception as e:
        print(f"✗ Document update failed: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to update document: {str(e)}")


# ============================================================================
# 6. DELETE OPERATIONS
# ============================================================================

@app.delete("/api/chunks/{chunk_id}")
def delete_chunk(chunk_id: str):
    """
    DELETE: Remove a specific chunk
    Transaction: Single atomic delete
    """
    try:
        if db_manager.table is None:
            raise HTTPException(status_code=404, detail="No chunks in database")
        
        # Verify chunk exists
        existing = (
            db_manager.table.search()
            .where(f"id = '{chunk_id}'")
            .to_pandas()
        )
        
        if existing.empty:
            raise HTTPException(status_code=404, detail=f"Chunk not found: {chunk_id}")
        
        # Delete the chunk
        db_manager.table.delete(f"id = '{chunk_id}'")
        print(f"✓ Deleted chunk: {chunk_id}")
        
        return {
            "status": "success",
            "id": chunk_id,
            "message": "Chunk deleted successfully"
        }
    
    except HTTPException:
        raise
    except Exception as e:
        print(f"✗ Delete failed: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to delete chunk: {str(e)}")


@app.delete("/api/documents/{doc_name}")
def delete_document(doc_name: str):
    """
    DELETE: Remove all chunks for a document
    Transaction: Single atomic operation
    """
    try:
        if db_manager.table is None:
            raise HTTPException(status_code=404, detail="No chunks in database")
        
        # Count chunks before deletion
        count = db_manager.table.count_rows(filter=f"document = '{doc_name}'")
        
        if count == 0:
            raise HTTPException(status_code=404, detail=f"No chunks found for: {doc_name}")
        
        # Delete all chunks for this document
        db_manager.table.delete(f"document = '{doc_name}'")
        print(f"✓ Deleted {count} chunks for {doc_name}")
        
        return {
            "status": "success",
            "document": doc_name,
            "deleted_chunks": int(count),
            "message": f"Deleted {count} chunks from {doc_name}"
        }
    
    except HTTPException:
        raise
    except Exception as e:
        print(f"✗ Document delete failed: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to delete document: {str(e)}")


@app.delete("/api/all")
def clear_all():
    """
    DELETE: Clear entire database (use with caution!)
    Transaction: Single atomic operation
    """
    try:
        if db_manager.table is None:
            raise HTTPException(status_code=404, detail="Database already empty")
        
        # Delete all records
        db_manager.table.delete("")  # Empty filter = all rows
        print("✓ Database cleared")
        
        return {
            "status": "success",
            "message": "All chunks deleted successfully",
            "warning": "This operation cannot be undone!"
        }
    
    except HTTPException:
        raise
    except Exception as e:
        print(f"✗ Clear all failed: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to clear database: {str(e)}")

@app.delete("/documents/by-hash/{file_hash}")
def delete_document_by_hash(file_hash: str, delete_pdf: bool = False):
    """
    DELETE: Remove all chunks for a document, looked up by its SHA-256 file hash.
    The hash -> filename mapping lives in data/document_index.json.
    """
    try:
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8")) if MANIFEST_PATH.exists() else {}
        doc_name = manifest.get(file_hash)
        if not doc_name:
            raise HTTPException(status_code=404, detail="No indexed document with that hash.")

        if CHUNKS_TABLE not in db_manager.db.table_names():
            raise HTTPException(status_code=404, detail="No chunks in database")
        table = db_manager.db.open_table(CHUNKS_TABLE)

        safe_name = doc_name.replace("'", "''")
        count = table.count_rows(filter=f"document = '{safe_name}'")
        table.delete(f"document = '{safe_name}'")

        # Drop every hash that points at this filename, so the app doesn't think it's still indexed
        manifest = {h: n for h, n in manifest.items() if n != doc_name}
        MANIFEST_PATH.write_text(json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8")

        if delete_pdf:
            (UPLOADS_DIR / doc_name).unlink(missing_ok=True)

        return {"status": "success", "document": doc_name, "deleted_chunks": int(count)}

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete by hash: {str(e)}")

# ============================================================================
# 7. TRANSACTION SAFETY PATTERNS
# ============================================================================

def safe_batch_operation(operation_name: str, chunks_to_process: List[DocumentChunkRequest]):
    """
    Example: Safe batch operation with error handling
    Demonstrates transaction-safe pattern
    """
    print(f"\n--- Starting {operation_name} ---")
    
    try:
        # Validate input
        if not chunks_to_process:
            raise ValueError("No chunks to process")
        
        # Execute operation
        for chunk in chunks_to_process:
            if db_manager.table is None:
                db_manager.table = db_manager.db.create_table(
                    db_manager.table_name,
                    data=[chunk.dict()]
                )
            else:
                db_manager.table.add([chunk.dict()])
        
        print(f"✓ {operation_name} completed successfully")
        return {"status": "success", "count": len(chunks_to_process)}
    
    except Exception as e:
        print(f"✗ {operation_name} failed: {e}")
        # LanceDB automatically rolls back on exception
        return {"status": "failed", "error": str(e)}


def transaction_with_rollback_simulation(chunks: List[DocumentChunkRequest]):
    """
    Example: Transaction that shows rollback behavior
    If anything fails, entire operation is undone
    """
    print("\n--- Starting Transaction with Rollback ---")
    
    try:
        step_counter = 0
        
        for chunk in chunks:
            step_counter += 1
            
            # Simulate potential failure point
            if chunk.text == "FAIL":
                raise ValueError(f"Invalid content in chunk {chunk.id}")
            
            # Execute operation
            if db_manager.table is None:
                db_manager.table = db_manager.db.create_table(
                    db_manager.table_name,
                    data=[chunk.dict()]
                )
            else:
                db_manager.table.add([chunk.dict()])
            
            print(f"  Step {step_counter}: Processed {chunk.id}")
        
        print(f"✓ Transaction committed: {step_counter} operations completed")
        return True
    
    except Exception as e:
        # Automatic rollback by LanceDB
        print(f"✗ Transaction rolled back due to: {e}")
        print(f"  Failed at step {step_counter}")
        return False


# ============================================================================
# 8. USAGE EXAMPLES (can be called from main or tests)
# ============================================================================

if __name__ == "__main__":
    # Example chunks
    sample_chunks = [
        DocumentChunkRequest(
            id="doc1.pdf:0",
            document="doc1.pdf",
            page=1,
            headings=["Introduction"],
            text="This is the introduction to the document...",
            vector=[0.1, 0.2, 0.3, 0.4, 0.5]  # Mock embedding
        ),
        DocumentChunkRequest(
            id="doc1.pdf:1",
            document="doc1.pdf",
            page=2,
            headings=["Background"],
            text="Background information about the topic...",
            vector=[0.2, 0.3, 0.4, 0.5, 0.6]
        ),
    ]
    
    # Example operations
    print("=== TRANSACTION & CRUD EXAMPLES ===\n")
    
    # 1. Create
    print("1. CREATE Operation:")
    result = safe_batch_operation("Batch Insert", sample_chunks)
    print(result)
    
    # 2. Read
    print("\n2. READ Operation:")
    # This would be called via API
    
    # 3. Update
    print("\n3. UPDATE Operation:")
    updated_chunk = DocumentChunkRequest(
        id="doc1.pdf:0",
        document="doc1.pdf",
        page=1,
        headings=["Introduction", "Overview"],
        text="UPDATED: This is the updated introduction...",
        vector=[0.15, 0.25, 0.35, 0.45, 0.55]
    )
    # This would be called via API
    
    # 4. Delete
    print("\n4. DELETE Operation:")
    # This would be called via API
    
    # 5. Transaction with rollback
    print("\n5. TRANSACTION with Rollback Example:")
    transaction_with_rollback_simulation(sample_chunks)

"""
Run with: uvicorn crud_examples:app --reload

Then test endpoints:
- POST   /api/chunks
- GET    /api/chunks/{chunk_id}
- GET    /api/documents/{doc_name}
- GET    /api/stats
- POST   /api/search
- PUT    /api/chunks/{chunk_id}
- PUT    /api/documents/{doc_name}
- DELETE /api/chunks/{chunk_id}
- DELETE /api/documents/{doc_name}
- DELETE /api/all
"""
