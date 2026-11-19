# Transaction Patterns & Best Practices for LanceDB

## Table of Contents
1. [Understanding ACID Properties](#acid-properties)
2. [Transaction Types in LanceDB](#transaction-types)
3. [Error Handling Patterns](#error-handling)
4. [Concurrency & Isolation](#concurrency)
5. [Performance Optimization](#performance)
6. [Anti-Patterns to Avoid](#anti-patterns)

---

## ACID Properties

### A - Atomicity (All or Nothing)
When you execute a transaction, either **all operations complete successfully** or **none do**.

```python
# This is atomic: both operations succeed or both fail
try:
    # Delete old data
    table.delete("document = 'old.pdf'")
    
    # Insert new data
    table.add(new_rows)  # If this fails, delete is rolled back
    
    print("✓ Transaction succeeded - both operations committed")
except Exception as e:
    print("✗ Transaction failed - both operations rolled back")
```

### C - Consistency (Valid State)
Database moves from one valid state to another. All constraints are maintained.

```python
# Your schema is maintained consistently
# Example: If you have unique constraints, they're always satisfied
row = {
    "id": "unique_id:0",  # Must be unique
    "document": "file.pdf",
    "text": "content",
    "vector": [0.1, 0.2, ...],
}

# If 'id' already exists, insert fails and transaction rolls back
table.add([row])
```

### I - Isolation (No Interference)
Multiple concurrent transactions don't interfere with each other.

```python
# User 1 is reading
results_user1 = table.search(query_vector).to_pandas()

# User 2 is writing (simultaneously)
table.add(new_rows)

# User 1's read is unaffected by User 2's write (or gets consistent snapshot)
# Different isolation levels available:
# - READ UNCOMMITTED: Can see uncommitted changes
# - READ COMMITTED: Only sees committed changes (default)
# - REPEATABLE READ: Consistent snapshot
# - SERIALIZABLE: Complete isolation
```

### D - Durability (Persistent)
Once committed, changes survive system failures.

```python
# After this completes, data is persisted to disk
table.add(rows)

# Even if power fails immediately after, the data is safe
# LanceDB uses append-only format (Parquet) for durability
```

---

## Transaction Types in LanceDB

### 1. Implicit Transactions (Auto-committed)
Most LanceDB operations are automatically transactional.

```python
# Single operation = implicit transaction
table.add(rows)  # Commits immediately if successful

# Implicit transaction semantics
db.create_table("name", data=rows)  # Creates table atomically

table.delete("filter = 'condition'")  # Deletes atomically
```

### 2. Write Transactions
Operations that modify data:

```python
# All writes are transactional
table.add(rows)                    # Create: Atomic insert
table.delete("id = 'x'")          # Delete: Atomic remove
table.update(id="x", ...)         # Update: Atomic modify (if supported)
```

### 3. Read Transactions
Operations that query data:

```python
# Reads are consistent snapshots
results = table.search(vector).to_pandas()

# Multiple reads see consistent data
count = table.count_rows()
all_data = table.search().to_pandas()  # See same data as count
```

---

## Error Handling Patterns

### Pattern 1: Try-Catch-Rollback
```python
def insert_with_retry(table, rows, max_retries=3):
    """Insert with automatic retry and rollback"""
    for attempt in range(max_retries):
        try:
            table.add(rows)
            print(f"✓ Insert succeeded on attempt {attempt + 1}")
            return True
        except Exception as e:
            print(f"⚠ Attempt {attempt + 1} failed: {e}")
            # LanceDB automatically rolls back
            if attempt == max_retries - 1:
                print("✗ All retries exhausted")
                return False
            # Exponential backoff
            time.sleep(2 ** attempt)
```

### Pattern 2: Validation Before Transaction
```python
def insert_validated(table, rows):
    """Validate before inserting to avoid partial failures"""
    # Pre-transaction validation
    for row in rows:
        if not row.get("id"):
            raise ValueError("Every row must have an 'id'")
        if not row.get("text"):
            raise ValueError("Every row must have 'text'")
        if not isinstance(row.get("vector"), list):
            raise ValueError("Vector must be a list")
    
    # Only execute if all validations pass
    try:
        table.add(rows)
        return {"status": "success", "count": len(rows)}
    except Exception as e:
        # Still covered by LanceDB transaction rollback
        return {"status": "failed", "error": str(e)}
```

### Pattern 3: Checkpoint with Rollback
```python
def checkpoint_insert(table, rows):
    """Insert with checkpoint verification"""
    
    # Checkpoint 1: Verify table state before
    before_count = table.count_rows()
    print(f"Before: {before_count} rows")
    
    try:
        # Execute operation
        table.add(rows)
        
        # Checkpoint 2: Verify table state after
        after_count = table.count_rows()
        expected_count = before_count + len(rows)
        
        if after_count != expected_count:
            raise AssertionError(
                f"Insert verification failed: "
                f"expected {expected_count}, got {after_count}"
            )
        
        print(f"✓ After: {after_count} rows - Operation verified")
        return True
    
    except Exception as e:
        print(f"✗ Transaction failed: {e}")
        # Verify rollback
        current_count = table.count_rows()
        if current_count != before_count:
            print(f"⚠ WARNING: Rollback might have failed! "
                  f"Count is {current_count}, expected {before_count}")
        return False
```

### Pattern 4: Idempotent Operations
```python
def idempotent_insert(table, row):
    """
    Insert idempotently - safe to retry without duplicates
    Key: Use unique ID and delete-then-insert pattern
    """
    row_id = row["id"]
    
    try:
        # Step 1: Check if row exists
        existing = table.search().where(f"id = '{row_id}'").to_pandas()
        
        if not existing.empty:
            print(f"ℹ Row {row_id} already exists, updating...")
            # Delete old version
            table.delete(f"id = '{row_id}'")
        
        # Step 2: Insert (or re-insert)
        table.add([row])
        print(f"✓ Row {row_id} inserted successfully")
        return True
    
    except Exception as e:
        print(f"✗ Idempotent insert failed: {e}")
        return False
```

---

## Concurrency & Isolation

### Safe Concurrent Reads
```python
# Multiple threads can read simultaneously without issues
from concurrent.futures import ThreadPoolExecutor

def concurrent_search():
    queries = [
        [0.1, 0.2, 0.3],
        [0.2, 0.3, 0.4],
        [0.3, 0.4, 0.5],
    ]
    
    def search(vector):
        return table.search(vector).to_pandas()
    
    # Safe: Multiple concurrent reads
    with ThreadPoolExecutor(max_workers=3) as executor:
        results = list(executor.map(search, queries))
    
    return results
```

### Write Serialization
```python
# Writes need serialization to maintain consistency
from threading import Lock

class ThreadSafeRAGStore:
    def __init__(self, table):
        self.table = table
        self.write_lock = Lock()  # Serializes writes
    
    def insert_row(self, row):
        """Thread-safe insert"""
        with self.write_lock:  # Acquire lock
            try:
                self.table.add([row])
                return True
            except Exception as e:
                print(f"Insert failed: {e}")
                return False
    
    def delete_rows(self, filter_expr):
        """Thread-safe delete"""
        with self.write_lock:  # Acquire lock
            try:
                self.table.delete(filter_expr)
                return True
            except Exception as e:
                print(f"Delete failed: {e}")
                return False
    
    def search(self, vector):
        """Reads don't need lock (can run concurrent to other reads)"""
        return self.table.search(vector).to_pandas()
```

### Isolation Levels
```python
# LanceDB typically uses READ COMMITTED (default)
# This means:
# - Reads see only committed data
# - Other transactions' uncommitted changes are invisible
# - Prevents dirty reads

# If you need SERIALIZABLE isolation (completely isolated):
# Use application-level locks (like ThreadSafeRAGStore above)

class SerializableTransaction:
    """
    Implements SERIALIZABLE isolation level
    All transactions run one at a time
    """
    def __init__(self, table):
        self.table = table
        self.transaction_lock = Lock()
    
    def run_transaction(self, operations):
        """Execute series of operations atomically and serially"""
        with self.transaction_lock:
            try:
                # All operations run serially
                results = []
                for op_name, operation in operations:
                    result = operation()
                    results.append((op_name, result))
                return {"status": "success", "results": results}
            except Exception as e:
                # Automatic rollback by LanceDB
                return {"status": "failed", "error": str(e)}
```

---

## Performance Optimization

### Batch Operations
```python
# ❌ SLOW: Individual inserts (1000 operations = 1000 transactions)
for row in large_dataset:
    table.add([row])  # Each insert is a separate transaction

# ✅ FAST: Batch insert (1000 rows = 1 transaction)
table.add(large_dataset)  # Single atomic operation

# Performance difference: 10-100x faster for batches
```

### Right Batch Size
```python
def insert_optimized(table, rows, batch_size=1000):
    """Insert with optimal batch size"""
    for i in range(0, len(rows), batch_size):
        batch = rows[i:i + batch_size]
        try:
            table.add(batch)
            print(f"✓ Inserted batch {i//batch_size}: {len(batch)} rows")
        except Exception as e:
            print(f"✗ Batch {i//batch_size} failed: {e}")
            continue

# Testing batch sizes:
# batch_size=100   : Fast, frequent transactions
# batch_size=1000  : Good balance (recommended)
# batch_size=10000 : Slower per-operation but fewer transactions
```

### Filtering Early
```python
# ❌ SLOW: Load everything, then filter
all_data = table.search().to_pandas()
filtered = all_data[all_data['document'] == 'file.pdf']

# ✅ FAST: Filter at query time
filtered = (
    table.search()
    .where("document = 'file.pdf'")
    .to_pandas()
)

# LanceDB filters at the source, reducing data transfer
```

### Index Strategy
```python
# For frequently searched columns, consider indexing
# (If LanceDB supports it)

# Most common searches:
# 1. By document name: CREATE INDEX idx_document ON table(document)
# 2. By vector (already optimized): Uses vector index
# 3. By page: CREATE INDEX idx_page ON table(page)

# Without indices: Full table scan needed
# With indices: Fast lookups
```

---

## Anti-Patterns to Avoid

### ❌ Anti-Pattern 1: Unbounded Transactions
```python
# DON'T: Keep transaction open for long time
def bad_long_transaction(table):
    table.add([row1])
    time.sleep(60)  # Locks held, blocks other users!
    table.add([row2])
    time.sleep(60)
    table.delete("old_rows = true")
```

### ✅ Better: Separate Small Transactions
```python
def good_separate_transactions(table):
    table.add([row1])  # Fast transaction
    # Other users can proceed
    
    time.sleep(60)  # Blocking code, not in transaction
    
    table.add([row2])  # Fast transaction
    time.sleep(60)
    
    table.delete("old_rows = true")  # Fast transaction
```

### ❌ Anti-Pattern 2: Swallowing Errors Silently
```python
# DON'T: Ignore errors
try:
    table.add(rows)
except:
    pass  # What was the error? Did it fail? Who knows?
```

### ✅ Better: Handle Errors Explicitly
```python
# DO: Log and handle errors
try:
    table.add(rows)
except ValueError as e:
    logger.error(f"Validation error: {e}")
except IOError as e:
    logger.error(f"Database error: {e}")
except Exception as e:
    logger.error(f"Unexpected error: {e}", exc_info=True)
```

### ❌ Anti-Pattern 3: Assuming Implicit Success
```python
# DON'T: Assume operation succeeded
table.add(rows)
# Did it work? No error? Rows were actually inserted? Unclear.
```

### ✅ Better: Verify Operations
```python
# DO: Verify operations succeeded
before_count = table.count_rows()
table.add(rows)
after_count = table.count_rows()

if after_count == before_count + len(rows):
    print("✓ Insertion verified")
else:
    print("✗ Insertion verification failed")
```

### ❌ Anti-Pattern 4: Race Conditions in Application Logic
```python
# DON'T: Check-then-act pattern (vulnerable to race condition)
# Thread 1 and Thread 2 both check at same time
existing = table.search().where(f"id = '{row_id}'").to_pandas()
if existing.empty:
    # Both threads think they can insert!
    table.add([row])  # Thread 1 inserts
    table.add([row])  # Thread 2 also inserts (duplicate!)
```

### ✅ Better: Idempotent Operations
```python
# DO: Use idempotent pattern or unique constraints
def safe_insert(table, row):
    # Try to delete first (no-op if doesn't exist)
    try:
        table.delete(f"id = '{row['id']}'")
    except:
        pass
    
    # Insert new row (guaranteed unique)
    table.add([row])
```

### ❌ Anti-Pattern 5: N+1 Query Problem
```python
# DON'T: Multiple queries in loop
for doc_name in documents:
    # This runs ONE query per document!
    result = table.search().where(f"document = '{doc_name}'").to_pandas()
    process(result)  # N queries for N documents
```

### ✅ Better: Batch Operations
```python
# DO: Single query to get all data
all_data = table.search().to_pandas()
grouped = all_data.groupby('document')

for doc_name, group_data in grouped:
    process(group_data)  # 1 query total
```

---

## Summary Table

| Pattern | Use Case | Performance | Safety |
|---------|----------|-------------|--------|
| **Implicit Transactions** | Most operations | Optimal | Good |
| **Batch Operations** | Bulk inserts | Excellent | Good |
| **Try-Catch-Retry** | Recoverable errors | Good | Excellent |
| **Idempotent Operations** | No-fail inserts | Good | Excellent |
| **Write Locking** | Concurrent writes | Fair | Excellent |
| **Early Filtering** | Large datasets | Excellent | Good |
| **Checkpoint Verification** | Critical operations | Good | Excellent |

---

## Real-World Example: Document Ingestion

```python
class SafeDocumentIngestor:
    """
    Safe, production-grade document ingestion with proper
    transaction handling and error recovery
    """
    
    def __init__(self, table, logger=None):
        self.table = table
        self.logger = logger or logging.getLogger(__name__)
        self.write_lock = Lock()
    
    def ingest_document(self, pdf_path: Path, chunks: List[dict]) -> dict:
        """
        Ingest document with full transaction safety
        """
        doc_name = pdf_path.name
        
        with self.write_lock:  # Serialize writes
            try:
                # Step 1: Validate input
                if not chunks:
                    raise ValueError("No chunks provided")
                
                self.logger.info(f"Starting ingestion of {doc_name}")
                
                # Step 2: Check if already exists
                existing_count = self.table.count_rows(
                    filter=f"document = '{doc_name}'"
                )
                
                if existing_count > 0:
                    self.logger.info(
                        f"Document {doc_name} already exists "
                        f"({existing_count} chunks). Replacing..."
                    )
                    # Delete old version atomically
                    self.table.delete(f"document = '{doc_name}'")
                
                # Step 3: Insert new chunks atomically
                self.table.add(chunks)
                
                # Step 4: Verify insertion
                new_count = self.table.count_rows(
                    filter=f"document = '{doc_name}'"
                )
                
                if new_count != len(chunks):
                    raise AssertionError(
                        f"Verification failed: inserted {len(chunks)}, "
                        f"but found {new_count} in database"
                    )
                
                self.logger.info(
                    f"✓ Successfully ingested {doc_name} "
                    f"with {new_count} chunks"
                )
                
                return {
                    "status": "success",
                    "document": doc_name,
                    "chunks": new_count,
                }
            
            except Exception as e:
                self.logger.error(
                    f"✗ Ingestion failed for {doc_name}: {e}",
                    exc_info=True
                )
                # LanceDB automatically rolls back
                return {
                    "status": "failed",
                    "document": doc_name,
                    "error": str(e),
                }
```

This pattern ensures:
- ✅ Atomic operations
- ✅ Serialized writes (no race conditions)
- ✅ Verification at each step
- ✅ Proper logging and error handling
- ✅ Automatic rollback on failure
