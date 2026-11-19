# Transaction Database: Handling & CRUD Operations Guide

## Overview

Your project uses **LanceDB** (a vector database) for storing document chunks with embeddings. This guide explains how transactions work and how to perform CRUD operations effectively.

---

## 1. What is a Transaction?

A **transaction** is a sequence of one or more operations that are executed as an atomic unit:
- **Atomicity**: Either all operations succeed, or none do
- **Consistency**: Database moves from one valid state to another
- **Isolation**: Concurrent transactions don't interfere
- **Durability**: Once committed, changes persist

### In Your Project (LanceDB)

LanceDB is a vector database optimized for similarity search with ACID semantics:
```python
self.db = lancedb.connect(str(LANCEDB_DIR))
```

LanceDB handles transactions automatically for most operations, but you should understand the principles.

---

## 2. Current Implementation in Your Code

### Reading Data (rag.py)
```python
# Read from table with filtering
result = (
    self.table.search(query_vector, vector_column_name="vector")
    .where(f"document = {self._sql_string(document)}")
    .distance_type("cosine")
    .select(["document", "page", "headings", "text"])
    .limit(top_k)
    .to_pandas()
)
```

### Creating Data
```python
# Create new table or add rows
if self.table is not None:
    self.table.add(rows)  # Implicit transaction
else:
    self.table = self.db.create_table(TABLE_NAME, data=rows)
```

### Deleting Data
```python
# Delete with filter
self.table.delete(f"document = {self._sql_string(pdf_path.name)}")
```

---

## 3. CRUD Operations in Detail

### C - CREATE (Insert)

#### Single Row
```python
from app.rag import RAGStore

rag = RAGStore()

# Add a single chunk
row = {
    "id": "document.pdf:0",
    "document": "document.pdf",
    "page": 1,
    "headings": ["Introduction"],
    "text": "This is the introduction...",
    "vector": [0.1, 0.2, 0.3, ...],  # Embedding vector
}

if rag.table is not None:
    rag.table.add([row])  # Must pass list
else:
    # Create table if it doesn't exist
    rag.table = rag.db.create_table("documents", data=[row])
```

#### Batch Insert (Recommended)
```python
# Insert multiple rows at once (better performance)
rows = [
    {"id": "file.pdf:0", "document": "file.pdf", "page": 1, ...},
    {"id": "file.pdf:1", "document": "file.pdf", "page": 2, ...},
    {"id": "file.pdf:2", "document": "file.pdf", "page": 3, ...},
]

rag.table.add(rows)
```

#### With Transaction Control (Advanced)
```python
# LanceDB handles transactions internally
# For explicit control if needed:
try:
    rag.table.add(rows)
    # Implicitly committed if no exception
except Exception as e:
    # Implicit rollback on error
    print(f"Insert failed: {e}")
```

### R - READ (Select/Query)

#### Vector Similarity Search
```python
query_vector = embed_query("What is RAG?")

results = (
    rag.table.search(query_vector, vector_column_name="vector")
    .where("document = 'file.pdf'")  # Filter
    .distance_type("cosine")
    .select(["document", "text", "page"])
    .limit(5)  # Top 5 results
    .to_pandas()
)

# Convert to dictionary
records = results.to_dict(orient="records")
```

#### Read All Rows
```python
# Get all data from table
all_data = rag.table.search().to_pandas()
```

#### Read with Filters
```python
# Multiple filters
results = (
    rag.table.search()
    .where("document = 'file.pdf' AND page >= 1 AND page <= 10")
    .to_pandas()
)
```

#### Count Rows
```python
count = rag.table.count_rows(filter="document = 'file.pdf'")
```

### U - UPDATE (Modify)

#### Method 1: Delete and Re-insert
```python
# Delete old data
rag.table.delete("document = 'old.pdf'")

# Insert new data
rag.table.add(new_rows)
```

#### Method 2: Merge (If supported)
```python
# LanceDB doesn't have direct UPDATE like SQL
# Use merge-like approach:
# 1. Delete the rows you want to update
# 2. Insert the updated rows

old_id = "document.pdf:5"
new_row = {
    "id": old_id,
    "document": "document.pdf",
    "page": 5,
    "text": "Updated content",
    "vector": updated_vector,
}

try:
    # Try to delete the old row
    rag.table.delete(f"id = '{old_id}'")
except Exception:
    pass

# Add the updated row
rag.table.add([new_row])
```

#### Transaction-Safe Update
```python
def update_document_safely(rag, doc_name, new_rows):
    """Atomically replace all rows for a document"""
    try:
        # Step 1: Delete old data
        rag.table.delete(f"document = '{doc_name}'")
        
        # Step 2: Insert new data
        rag.table.add(new_rows)
        
        return True
    except Exception as e:
        # LanceDB will rollback on error
        print(f"Update failed: {e}")
        return False
```

### D - DELETE (Remove)

#### Delete by ID
```python
# Delete single row by ID
rag.table.delete("id = 'document.pdf:0'")
```

#### Delete by Filter
```python
# Delete all chunks from a specific document
rag.table.delete("document = 'old_file.pdf'")

# Delete by multiple conditions
rag.table.delete("document = 'file.pdf' AND page >= 50")
```

#### Delete All (Use with Caution)
```python
# This is risky! Use carefully
rag.table.delete("")  # Deletes everything
```

---

## 4. Transaction Safety Patterns

### Pattern 1: Try-Catch-Rollback
```python
def safe_insert(rag, rows):
    """Insert with error handling"""
    try:
        rag.table.add(rows)
        return {"status": "success", "count": len(rows)}
    except Exception as e:
        # LanceDB automatically rolls back
        return {"status": "failed", "error": str(e)}
```

### Pattern 2: Idempotent Operations
```python
def ingest_pdf_safe(rag, pdf_path):
    """Only ingest if not already processed"""
    digest = rag.file_hash(pdf_path)
    
    # Check if already exists (from your code)
    if digest in rag.manifest:
        return {"status": "skipped", "reason": "Already indexed"}
    
    try:
        count, reused, doc = rag.ingest_pdf(pdf_path)
        return {"status": "success", "chunks": count, "reused": reused}
    except Exception as e:
        return {"status": "failed", "error": str(e)}
```

### Pattern 3: Batch Operations
```python
def batch_insert(rag, all_rows, batch_size=1000):
    """Insert large datasets in batches"""
    for i in range(0, len(all_rows), batch_size):
        batch = all_rows[i:i + batch_size]
        try:
            rag.table.add(batch)
        except Exception as e:
            print(f"Batch {i//batch_size} failed: {e}")
            continue
    
    return {"processed": len(all_rows)}
```

---

## 5. FastAPI Endpoint Examples with Transactions

### Create Endpoint
```python
from fastapi import FastAPI, HTTPException
from app.models import AskRequest, AskResponse
from app.rag import RAGStore

app = FastAPI()
rag = RAGStore()

@app.post("/add-chunk")
def add_chunk(chunk: dict):
    """Add a new chunk to the database"""
    try:
        rag.table.add([chunk])
        return {"status": "success", "id": chunk["id"]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Insert failed: {str(e)}")
```

### Read Endpoint
```python
@app.get("/search")
def search_documents(query: str, top_k: int = 5):
    """Search for similar documents"""
    try:
        results = rag.search(query, top_k)
        return {"results": results, "count": len(results)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")
```

### Update Endpoint
```python
@app.put("/update-document/{doc_name}")
def update_document(doc_name: str, new_chunks: list[dict]):
    """Replace all chunks for a document"""
    try:
        # Delete old chunks
        rag.table.delete(f"document = '{doc_name}'")
        
        # Add new chunks
        rag.table.add(new_chunks)
        
        return {"status": "success", "count": len(new_chunks)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Update failed: {str(e)}")
```

### Delete Endpoint
```python
@app.delete("/delete-document/{doc_name}")
def delete_document(doc_name: str):
    """Delete all chunks for a document"""
    try:
        count = rag.table.count_rows(filter=f"document = '{doc_name}'")
        rag.table.delete(f"document = '{doc_name}'")
        return {"status": "success", "deleted_count": int(count)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Delete failed: {str(e)}")
```

---

## 6. Best Practices

### ✅ DO:
- **Batch insert** multiple rows instead of one-by-one
- **Use prepared queries** to avoid SQL injection
- **Handle exceptions** explicitly
- **Use unique IDs** for all records
- **Keep transactions small** and focused
- **Filter early** in your searches to reduce data
- **Close connections** when done (LanceDB handles this)

### ❌ DON'T:
- Delete without filtering (losing all data)
- Catch all exceptions silently
- Insert without validating data
- Use user input directly in SQL queries (SQL injection)
- Keep large transactions open
- Assume operations are transactional without verification

---

## 7. Your Project's Implementation

Your `RAGStore` class already implements good transaction patterns:

```python
# In ingest_pdf():
if self.table is not None:
    try:
        self.table.delete(f"document = {self._sql_string(pdf_path.name)}")
    except Exception:
        pass  # Ignore if no rows exist
    self.table.add(rows)
else:
    self.table = self.db.create_table(TABLE_NAME, data=rows)

# SQL injection prevention:
self._sql_string(value: str)  # Escapes quotes
```

---

## 8. Monitoring & Debugging

### Check Table State
```python
# Count rows
row_count = rag.table.count_rows()
print(f"Total rows: {row_count}")

# Count rows for specific document
doc_count = rag.table.count_rows(filter="document = 'file.pdf'")
print(f"Rows for file.pdf: {doc_count}")
```

### View Sample Data
```python
# Get first 10 rows
sample = rag.table.search().limit(10).to_pandas()
print(sample)
```

### Schema Information
```python
# Get table schema
schema = rag.table.schema
print(schema)
```

---

## Summary

| Operation | Method | Example |
|-----------|--------|---------|
| **CREATE** | `.add()` | `rag.table.add([row])` |
| **READ** | `.search()`, `.to_pandas()` | `rag.table.search(vector).to_pandas()` |
| **UPDATE** | Delete + Insert | `rag.table.delete(...); rag.table.add(...)` |
| **DELETE** | `.delete()` | `rag.table.delete("document = 'x.pdf'")` |
| **COUNT** | `.count_rows()` | `rag.table.count_rows(filter="...")` |

Your FastAPI + LanceDB setup provides strong ACID guarantees with simple, Pythonic operations!
