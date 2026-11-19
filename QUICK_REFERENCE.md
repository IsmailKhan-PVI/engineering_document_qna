# Transaction Database CRUD Quick Reference

## 🚀 Quick Start

### Setup
```python
import lancedb
from pathlib import Path

# Connect to database
db = lancedb.connect("./data/lancedb")

# Open or create table
table = db.open_table("documents") or db.create_table("documents", data=[])
```

---

## 📝 CRUD Operations Cheat Sheet

### CREATE - Insert Data

```python
# Single row
table.add([{
    "id": "doc.pdf:0",
    "document": "doc.pdf",
    "text": "content",
    "vector": [0.1, 0.2, ...],
}])

# Multiple rows (PREFERRED - much faster)
table.add([
    {"id": "doc1:0", "document": "doc1.pdf", "text": "...", "vector": [...]},
    {"id": "doc1:1", "document": "doc1.pdf", "text": "...", "vector": [...]},
])

# Check if succeeded
if table.count_rows() > 0:
    print("✓ Insert succeeded")
```

---

### READ - Query Data

```python
# Vector similarity search
results = (
    table.search([0.1, 0.2, 0.3])  # Query vector
    .distance_type("cosine")
    .select(["document", "text", "page"])
    .limit(5)  # Top 5 results
    .to_pandas()
)

# Filtering
results = table.search().where("document = 'doc.pdf'").to_pandas()

# Multiple filters
results = table.search().where(
    "document = 'doc.pdf' AND page >= 1 AND page <= 10"
).to_pandas()

# Get all data
all_data = table.search().to_pandas()

# Count rows
count = table.count_rows()
count_filtered = table.count_rows(filter="document = 'doc.pdf'")
```

---

### UPDATE - Modify Data

```python
# Method: Delete + Re-insert (LanceDB doesn't have direct UPDATE)
# Step 1: Delete old row
table.delete("id = 'doc.pdf:0'")

# Step 2: Insert updated row
table.add([{
    "id": "doc.pdf:0",
    "document": "doc.pdf",
    "text": "UPDATED content",
    "vector": [0.2, 0.3, ...],
}])

# Replace entire document
table.delete("document = 'old.pdf'")
table.add(new_rows)
```

---

### DELETE - Remove Data

```python
# Delete single row by ID
table.delete("id = 'doc.pdf:0'")

# Delete multiple rows by filter
table.delete("document = 'old_file.pdf'")

# Delete with condition
table.delete("page > 100")

# Delete all (dangerous!)
table.delete("")

# Verify deletion
count = table.count_rows(filter="document = 'old.pdf'")
print(f"Remaining rows: {count}")
```

---

## 🔄 Transaction Patterns

### Safe Insert (with verification)
```python
before = table.count_rows()
table.add(rows)
after = table.count_rows()

if after == before + len(rows):
    print("✓ Insertion verified")
else:
    print("✗ Insertion failed")
```

### Safe Update (atomic replace)
```python
# Atomic: either both succeed or both fail
try:
    table.delete("document = 'old.pdf'")
    table.add(new_rows)
    print("✓ Update succeeded")
except Exception as e:
    print(f"✗ Update failed and rolled back: {e}")
```

### Batch Insert (optimal performance)
```python
# Process in chunks (e.g., 1000 rows at a time)
batch_size = 1000
for i in range(0, len(all_rows), batch_size):
    batch = all_rows[i:i + batch_size]
    table.add(batch)
```

### Idempotent Insert (safe to retry)
```python
# Delete if exists, then insert (no duplicates)
table.delete("id = 'row_id'")
table.add([new_row])
```

### Thread-Safe Operations
```python
from threading import Lock

class SafeStore:
    def __init__(self, table):
        self.table = table
        self.lock = Lock()
    
    def insert(self, row):
        with self.lock:  # Serialize writes
            self.table.add([row])
    
    def search(self, vector):
        return self.table.search(vector).to_pandas()  # Can run concurrent
```

---

## ✅ Best Practices Checklist

- ✅ **Batch inserts** instead of one-by-one
- ✅ **Filter early** in queries to reduce data transfer
- ✅ **Verify operations** with count or search
- ✅ **Handle exceptions** explicitly with try-catch
- ✅ **Use idempotent patterns** for safe retries
- ✅ **Serialize writes** with locks for thread safety
- ✅ **Escape user input** to prevent SQL injection
- ✅ **Small transactions** that complete quickly
- ✅ **Monitor performance** (batch size, query time)

---

## ❌ Anti-Patterns to Avoid

```python
# ❌ DON'T: One insert per row (1000x slower)
for row in rows:
    table.add([row])

# ✅ DO: Batch insert
table.add(rows)

---

# ❌ DON'T: Silently ignore errors
try:
    table.add(rows)
except:
    pass

# ✅ DO: Handle errors explicitly
try:
    table.add(rows)
except Exception as e:
    logger.error(f"Insert failed: {e}")
    return False

---

# ❌ DON'T: Assume success without checking
table.add(rows)
# Worked? No idea...

# ✅ DO: Verify operations
table.add(rows)
if table.count_rows() > 0:
    return True

---

# ❌ DON'T: Use user input directly
user_id = request.query_params['id']
results = table.search().where(f"id = '{user_id}'").to_pandas()
# Vulnerable to SQL injection!

# ✅ DO: Escape or parameterize
user_id = request.query_params['id']
safe_id = user_id.replace("'", "''")
results = table.search().where(f"id = '{safe_id}'").to_pandas()
```

---

## 🔍 Debugging Commands

```python
# Check if table exists
if "documents" in db.table_names():
    print("Table exists")

# Get table info
print(f"Total rows: {table.count_rows()}")

# View schema
print(table.schema)

# See sample data
print(table.search().limit(5).to_pandas())

# Count by document
all_data = table.search().to_pandas()
print(all_data.groupby('document').size())

# Find rows with specific ID
results = table.search().where("id = 'doc.pdf:0'").to_pandas()
print(results)
```

---

## 🎯 Common Operations

### Rename/Replace Document
```python
old_name = "old.pdf"
new_name = "new.pdf"

# Get all data for old document
old_data = table.search().where(f"document = '{old_name}'").to_pandas()

# Delete old document
table.delete(f"document = '{old_name}'")

# Update document name and re-insert
updated_data = old_data.copy()
updated_data['document'] = new_name
table.add(updated_data.to_dict(orient='records'))
```

### Merge Documents
```python
doc1_rows = table.search().where("document = 'doc1.pdf'").to_pandas()
doc2_rows = table.search().where("document = 'doc2.pdf'").to_pandas()

# Combine data
combined = pd.concat([doc1_rows, doc2_rows])

# Delete old documents
table.delete("document = 'doc1.pdf'")
table.delete("document = 'doc2.pdf'")

# Insert merged document
table.add(combined.to_dict(orient='records'))
```

### Pagination
```python
top_k = 10
offset = 0

# Get page 1
page1 = table.search().limit(top_k).offset(offset).to_pandas()

# Get page 2
offset += top_k
page2 = table.search().limit(top_k).offset(offset).to_pandas()
```

### Conditional Insert
```python
def insert_if_new(table, row):
    # Check if exists
    existing = table.search().where(f"id = '{row['id']}'").to_pandas()
    
    if existing.empty:
        table.add([row])
        return True
    else:
        return False
```

---

## 📊 Performance Guidelines

| Operation | Batch Size | Speed | Notes |
|-----------|-----------|-------|-------|
| Insert | 1-10 | Slow | Avoid |
| Insert | 100 | Good | Acceptable |
| Insert | 1000 | Excellent | Recommended |
| Insert | 10000 | Excellent | May use more memory |
| Search | - | Very Fast | Scales to billions of vectors |
| Delete | - | Fast | Builds new index immediately |

---

## 🛡️ Error Messages

| Error | Cause | Solution |
|-------|-------|----------|
| `Table not found` | Table doesn't exist | Create it first with `db.create_table()` |
| `Column not found` | Querying non-existent column | Use `.select()` on existing columns |
| `Vector dimension mismatch` | Query vector size ≠ stored vectors | Ensure consistent embedding size |
| `Constraint violation` | Duplicate ID or other constraint | Use idempotent insert pattern |
| `Transaction failed` | Concurrency or resource issue | Retry with backoff |

---

## 🚦 Transaction States

```
START TRANSACTION
       ↓
   EXECUTE OPS
       ↓
   ERROR? ──→ ROLLBACK ──→ FAILED
       │
       NO
       ↓
   COMMIT ──→ SUCCESS
       ↓
   DURABLE (persisted to disk)
```

---

## Example: Complete CRUD Flow

```python
from lancedb import connect
from pathlib import Path

# 1. SETUP
db = connect("./data/lancedb")
table = db.create_table("docs", data=[])

# 2. CREATE
rows = [
    {"id": "doc1:0", "document": "doc1.pdf", "text": "Hello", "vector": [0.1, 0.2]},
    {"id": "doc1:1", "document": "doc1.pdf", "text": "World", "vector": [0.2, 0.3]},
]
table.add(rows)
print(f"✓ Created: {table.count_rows()} rows")

# 3. READ
results = table.search().where("document = 'doc1.pdf'").to_pandas()
print(f"✓ Read: {len(results)} rows")

# 4. UPDATE
table.delete("id = 'doc1:0'")
table.add([{"id": "doc1:0", "document": "doc1.pdf", "text": "Updated", "vector": [0.15, 0.25]}])
print(f"✓ Updated: {table.count_rows()} rows")

# 5. DELETE
table.delete("document = 'doc1.pdf'")
print(f"✓ Deleted: {table.count_rows()} rows remaining")
```

---

## Resources

- Full Guide: [TRANSACTION_GUIDE.md](./TRANSACTION_GUIDE.md)
- Patterns & Best Practices: [TRANSACTION_PATTERNS.md](./TRANSACTION_PATTERNS.md)
- Code Examples: [CRUD_EXAMPLES.py](./CRUD_EXAMPLES.py)
- LanceDB Docs: https://lancedb.com/docs/
