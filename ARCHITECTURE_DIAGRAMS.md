# Transaction Database Architecture & Flow Diagrams

## 1. Transaction Flow Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                       TRANSACTION LIFECYCLE                         │
└─────────────────────────────────────────────────────────────────────┘

                              START
                                │
                                ▼
                    ┌───────────────────────┐
                    │  BEGIN TRANSACTION    │
                    └───────────────────────┘
                                │
                                ▼
                    ┌───────────────────────┐
                    │  ACQUIRE LOCKS        │
                    │  (If needed)          │
                    └───────────────────────┘
                                │
                                ▼
                    ┌───────────────────────┐
                    │  EXECUTE OPERATIONS   │
                    │  (ADD/DELETE/UPDATE)  │
                    └───────────────────────┘
                                │
                    ┌───────────┴───────────┐
                    │                       │
              ERROR? │                       │ OK?
                    │                       │
                    ▼                       ▼
        ┌──────────────────┐    ┌──────────────────┐
        │  ROLLBACK        │    │  VERIFY RESULTS  │
        │  - Undo changes  │    │  (Optional)      │
        │  - Release locks │    └──────────────────┘
        └──────────────────┘             │
                    │                    ▼
                    │      ┌──────────────────┐
                    │      │   COMMIT         │
                    │      │   - Write to log │
                    │      │   - Release lock │
                    │      └──────────────────┘
                    │                    │
                    │                    ▼
                    │      ┌──────────────────┐
                    │      │  DURABLE         │
                    │      │  (Persisted)     │
                    │      └──────────────────┘
                    │                    │
                    └────────┬───────────┘
                             │
                             ▼
                         COMPLETE
```

---

## 2. CRUD Operations Flow

```
┌─────────────────────────────────────────────────────────────────────┐
│                      CRUD OPERATIONS                                 │
└─────────────────────────────────────────────────────────────────────┘

CREATE (INSERT)
─────────────────────────────────────────────────────────────────
  Input: Row or batch of rows
    │
    ├─→ Validate data
    │
    ├─→ Check constraints (unique IDs, etc)
    │
    ├─→ Insert into table
    │     ├─ Update in-memory index
    │     ├─ Append to transaction log
    │     ├─ Update vector index
    │
    ├─→ Commit transaction
    │
    └─→ Output: Success/Error

READ (SELECT)
─────────────────────────────────────────────────────────────────
  Input: Query or filter
    │
    ├─→ Vector search query?
    │     ├─ Use vector index (fast)
    │     └─ Approximate nearest neighbors
    │
    ├─→ Filtering query?
    │     ├─ Parse WHERE clause
    │     ├─ Scan filtered rows
    │
    ├─→ Build result set
    │
    ├─→ Apply LIMIT/OFFSET
    │
    └─→ Output: DataFrame/Rows

UPDATE (DELETE + INSERT)
─────────────────────────────────────────────────────────────────
  Input: ID/Filter + New data
    │
    ├─→ Transaction START
    │
    ├─→ STEP 1: Delete
    │     ├─ Find rows to delete
    │     ├─ Remove from index
    │     ├─ Mark for removal
    │
    ├─→ STEP 2: Insert
    │     ├─ Insert new row
    │     ├─ Update index
    │
    ├─→ All ok?
    │     ├─ YES → COMMIT (both succeed)
    │     ├─ NO  → ROLLBACK (both undo)
    │
    └─→ Output: Updated rows

DELETE (REMOVE)
─────────────────────────────────────────────────────────────────
  Input: ID or Filter
    │
    ├─→ Transaction START
    │
    ├─→ Find matching rows
    │
    ├─→ Remove from index
    │
    ├─→ Mark for deletion
    │
    ├─→ Commit
    │
    └─→ Output: Count deleted
```

---

## 3. Data Flow in Your RAG Application

```
┌─────────────────────────────────────────────────────────────────────┐
│          YOUR FASTAPI + LANCEDB ARCHITECTURE                        │
└─────────────────────────────────────────────────────────────────────┘

USER UPLOADS PDF
       │
       ▼
┌──────────────────────┐
│ POST /upload         │
│ FastAPI Endpoint     │
└──────────────────────┘
       │
       ▼
┌──────────────────────┐
│ RAGStore.ingest_pdf()│
│ - Convert PDF        │
│ - Chunk document     │
│ - Generate vectors   │
└──────────────────────┘
       │
       ▼
┌──────────────────────┐
│ Transaction: INSERT  │
│ ATOMIC OPERATION     │
├──────────────────────┤
│ table.add(rows)      │
│ - 100+ chunks        │
│ - Each with vector   │
│ - All at once        │
│ - Single transaction │
└──────────────────────┘
       │
       ▼
LanceDB VECTOR DATABASE
├─ In-memory Index
│  └─ Vector search index
├─ Persistent Storage
│  └─ Parquet files
└─ Metadata
   ├─ Document names
   ├─ Page numbers
   └─ Headings


USER ASKS QUESTION
       │
       ▼
┌──────────────────────┐
│ POST /ask            │
│ FastAPI Endpoint     │
└──────────────────────┘
       │
       ▼
┌──────────────────────┐
│ embed_query()        │
│ Convert to vector    │
└──────────────────────┘
       │
       ▼
┌──────────────────────┐
│ Transaction: SEARCH  │
│ READ-ONLY OPERATION  │
├──────────────────────┤
│ table.search()       │
│ .where(filters)      │
│ .to_pandas()         │
│ - Use vector index   │
│ - Find similar docs  │
│ - Top K results      │
└──────────────────────┘
       │
       ▼
┌──────────────────────┐
│ answer_question()    │
│ LLM + Context        │
└──────────────────────┘
       │
       ▼
USER GETS ANSWER + SOURCES
```

---

## 4. Concurrency & Locking Model

```
┌─────────────────────────────────────────────────────────────────────┐
│                   TRANSACTION ISOLATION                              │
└─────────────────────────────────────────────────────────────────────┘

SCENARIO: 2 Users, 1 Database

User 1: Inserting 100 chunks       User 2: Searching
─────────────────────────────       ──────────────────
Time  Transaction                   Transaction
─────────────────────────────────────────────────────
 0.0s │
      ├─ BEGIN INSERT
      ├─ LOCK (write)
 0.1s │                             ├─ BEGIN SEARCH
      │                             ├─ WAIT (lock)
      ├─ Add 100 rows               ├─ BLOCKED...
 0.2s │                             │
      ├─ COMMIT                     │
      ├─ UNLOCK                     │
 0.3s │                             ├─ LOCK ACQUIRED
      │                             ├─ Read consistent
      │                             ├─ vector search
 0.4s │                             ├─ COMMIT
      ▼                             ▼

Result: User 2 sees committed data only (READ COMMITTED)
        No dirty reads
        No lost updates


MULTIPLE SEARCHES (Concurrent reads - OK!)
──────────────────────────────────────────

User 1: Search           User 2: Search           User 3: Search
───────────────          ───────────────          ───────────────
BEGIN SEARCH             BEGIN SEARCH             BEGIN SEARCH
  │                        │                        │
  ├─ Read index            ├─ Read index            ├─ Read index
  │ (Shared)               │ (Shared)               │ (Shared)
  │                        │                        │
  ├─ Vector search         ├─ Vector search        ├─ Vector search
  │                        │                        │
  ├─ COMMIT                ├─ COMMIT               ├─ COMMIT

✓ All 3 searches run CONCURRENTLY (no locks needed)
✓ Excellent performance for read-heavy workloads
```

---

## 5. Data Structure After Operations

```
┌─────────────────────────────────────────────────────────────────────┐
│          DATABASE STATE AFTER VARIOUS OPERATIONS                    │
└─────────────────────────────────────────────────────────────────────┘

AFTER: table.add(3 rows)
──────────────────────────
LanceDB Table
┌─────────────────────────────────────────┐
│ id              │ document  │ text      │
├─────────────────┼───────────┼───────────┤
│ doc1.pdf:0      │ doc1.pdf  │ Intro...  │
│ doc1.pdf:1      │ doc1.pdf  │ Methods...│
│ doc1.pdf:2      │ doc1.pdf  │ Results...│
└─────────────────────────────────────────┘

Indices:
┌─ Vector Index
│  ├─ Approximate nearest neighbor search
│  └─ Enables fast similarity search
├─ Document Index (optional)
│  └─ Fast lookup by document name
└─ ID Index (optional)
   └─ Fast lookup by ID


AFTER: table.delete("document = 'doc1.pdf'")
────────────────────────────────────────────
LanceDB Table (EMPTY)
┌─────────────────────────────────────────┐
│ id              │ document  │ text      │
├─────────────────┼───────────┼───────────┤
│ (no rows)       │           │           │
└─────────────────────────────────────────┘

Result:
├─ All rows removed
├─ Indices updated
├─ Space reclaimed
└─ Fully durable


AFTER: Search for similar vectors
──────────────────────────────────

Memory:
┌─ Vector Index (in-memory)
│  └─ Used for fast search
├─ Query Vector [0.1, 0.2, 0.3]
└─ Similarity scores calculated

Output:
┌──────────────────────────────────┐
│ Row  │ Score  │ Distance        │
├──────┼────────┼─────────────────┤
│ 0    │ 0.95   │ 0.05 (cosine)   │
│ 2    │ 0.87   │ 0.13            │
│ 1    │ 0.72   │ 0.28            │
└──────────────────────────────────┘
(Top K=3, sorted by score)
```

---

## 6. Transaction State Machine

```
┌─────────────────────────────────────────────────────────────────────┐
│              TRANSACTION STATES & TRANSITIONS                        │
└─────────────────────────────────────────────────────────────────────┘

                          IDLE (Initial)
                                │
                                │ User calls table.add()
                                │ or table.delete()
                                ▼
                            ACTIVE
                              │
                ┌─────────────┴─────────────┐
                │                           │
           Operations                   Operations
           Executing...                 Executing...
                │                           │
                ▼                           ▼
        EXECUTING PHASE              EXECUTING PHASE
            (Locked)                      (Locked)
                │                           │
           ┌────┴────┐                 ┌────┴────┐
           │          │                 │          │
         ERROR?    SUCCESS?            ERROR?   SUCCESS?
           │          │                 │          │
           ▼          ▼                 ▼          ▼
       ABORTED    PREPARED           ABORTED    PREPARED
         │          │                 │          │
         ▼          ▼                 ▼          ▼
    ROLLBACK     COMMIT          ROLLBACK     COMMIT
         │          │                 │          │
         └──────┬───┘                 └──────┬───┘
                │                            │
                ▼                            ▼
          COMPLETED                    COMPLETED
                │                            │
                └───────────┬────────────────┘
                            │
                            ▼
                        IDLE (Ready for next)


State Descriptions:
─────────────────
IDLE          → Ready to accept new transactions
ACTIVE        → Transaction started
EXECUTING     → Operations being performed (locks held)
PREPARED      → Operations done, ready to commit
COMMITTED     → Changes persisted
ABORTED       → Rolled back, no changes
COMPLETED     → Ready for new transactions
```

---

## 7. Lock Hierarchy & Conflicts

```
┌─────────────────────────────────────────────────────────────────────┐
│                      LOCK TYPES & CONFLICTS                         │
└─────────────────────────────────────────────────────────────────────┘

Lock Types:
───────────
1. READ LOCK (Shared)
   - Multiple readers can hold simultaneously
   - Prevents writers
   - Used for: search(), to_pandas()

2. WRITE LOCK (Exclusive)
   - Only one writer at a time
   - Prevents all readers and other writers
   - Used for: add(), delete()


Lock Compatibility Matrix:
──────────────────────────
              │ No Lock │ Read Lock │ Write Lock │
──────────────┼─────────┼───────────┼────────────┤
No Lock       │   ✓     │     ✓     │      ✓     │
Read Lock     │   ✓     │     ✓     │      ✗ WAIT│
Write Lock    │   ✓     │     ✗ WAIT│      ✗ WAIT│


Example Scenarios:
──────────────────

Scenario 1: Multiple Readers (OK!)
User 1: search()     User 2: search()     User 3: search()
  ├─ Read Lock       ├─ Read Lock         ├─ Read Lock
  └─ ✓ Concurrent    └─ ✓ Concurrent      └─ ✓ Concurrent

Scenario 2: Reader + Writer (Waits)
User 1: search()     User 2: add()
  ├─ Read Lock       ├─ Needs Write Lock
  │                  └─ WAITS...
  └─ Release         ├─ Lock Acquired
                     ├─ Inserts data
                     └─ Release

Scenario 3: Multiple Writers (Serialized)
User 1: add()        User 2: add()
  ├─ Write Lock      ├─ Needs Write Lock
  │                  └─ WAITS...
  └─ Commit          ├─ Lock Acquired
     Release         ├─ Inserts data
                     └─ Commit, Release
```

---

## 8. Data Persistence & Durability

```
┌─────────────────────────────────────────────────────────────────────┐
│              DATA PERSISTENCE LAYERS                                 │
└─────────────────────────────────────────────────────────────────────┘

Memory Layers:
──────────────
Application
    │
    ▼
In-Memory Index (Vector Search)
    └─ Fast lookups
    └─ Approximate nearest neighbor
    └─ Lost if crash
    │
    ▼
Write Ahead Log (WAL)
    └─ Temporary transaction log
    └─ Survives crash (can replay)
    │
    ▼
Persistent Storage (Disk):
Parquet Files
├─ Column-oriented format
├─ Highly compressed
├─ Durable storage
└─ Survives crashes/power loss


Durability Guarantee Timeline:
──────────────────────────────

User calls: table.add(rows)
    │
    ▼
 0s   Data in memory
      ├─ Indexed in RAM
      └─ Not yet persistent
    │
    ▼
 0.1s Data in WAL
      ├─ Written to log file
      ├─ Can survive a crash now
      └─ Can replay on restart
    │
    ▼
 1s   Data in Parquet
      ├─ Written to column file
      ├─ Fully durable
      └─ Survives power loss
    │
    ▼
1.1s  Commit returns
      └─ Function returns to user
      └─ ✓ Fully persisted

POWER LOSS AT 0.5s:
└─ WAL exists, can replay
└─ Recovers automatically

POWER LOSS AT 1.2s:
└─ Already in Parquet
└─ ✓ Data is safe
```

---

## 9. Your Application Flow (Complete)

```
┌─────────────────────────────────────────────────────────────────────┐
│          COMPLETE REQUEST/RESPONSE FLOW WITH TRANSACTIONS           │
└─────────────────────────────────────────────────────────────────────┘

REQUEST 1: Upload PDF
──────────────────────
  Client: POST /upload [file.pdf]
       │
       ▼
  FastAPI receives file
       │
       ▼
  RAGStore.ingest_pdf()
  ┌─────────────────────────────────────┐
  │ 1. Convert PDF to text              │
  │    └─ Uses Docling                  │
  │                                      │
  │ 2. Split into chunks (hybrid)       │
  │    └─ 100+ chunks per PDF           │
  │                                      │
  │ 3. Generate embeddings              │
  │    └─ Each chunk → 384-dim vector   │
  │                                      │
  │ 4. Build rows list                  │
  │    ├─ id: "file.pdf:0"              │
  │    ├─ document: "file.pdf"          │
  │    ├─ text: "chunk text"            │
  │    ├─ vector: [0.1, 0.2, ...]       │
  │    └─ page, headings: metadata      │
  └─────────────────────────────────────┘
       │
       ▼
  Transaction: INSERT
  ┌─────────────────────────────────────┐
  │ table.add(rows)  ← ATOMIC!          │
  │                                      │
  │ All 100+ chunks inserted together   │
  │ Single transaction:                 │
  │   ├─ All succeed together           │
  │   └─ All fail together (rollback)   │
  └─────────────────────────────────────┘
       │
       ▼
  Response: 200 OK
  └─ {"document": "file.pdf", 
       "chunks": 125,
       "reused": false,
       "message": "..."}


REQUEST 2: Ask Question
──────────────────────────
  Client: POST /ask {"question": "What is RAG?"}
       │
       ▼
  Embed question
  └─ "What is RAG?" → [0.2, 0.3, ...] (384-dim)
       │
       ▼
  Transaction: SEARCH
  ┌─────────────────────────────────────┐
  │ table.search(query_vector)          │
  │   .where("document = current_doc")  │
  │   .distance_type("cosine")          │
  │   .limit(5)                         │
  │   .to_pandas()                      │
  │                                      │
  │ Uses vector index for fast search   │
  │ Top 5 most similar chunks returned  │
  │ Filtered to current document        │
  └─────────────────────────────────────┘
       │
       ▼
  LLM: answer_question()
  ├─ Format context from top 5
  ├─ Run Qwen LLM
  └─ Generate answer
       │
       ▼
  Response: 200 OK
  └─ {"answer": "RAG is...",
       "sources": [{...}, {...}]}
```

---

## Summary of Transaction Types in Your App

| Operation | Type | Atomicity | Locks | Speed |
|-----------|------|-----------|-------|-------|
| Ingest PDF | Write | ✅ Atomic | Exclusive | 1-5s |
| Search | Read | ✅ Consistent | Shared | 1-100ms |
| Delete Doc | Write | ✅ Atomic | Exclusive | 100ms |
| Count | Read | ✅ Consistent | Shared | 10ms |
| Update | Write | ✅ Atomic | Exclusive | 1-5s |

All operations are transactional with ACID guarantees! ✅
