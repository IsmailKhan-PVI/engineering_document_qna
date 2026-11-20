# Query Logging Architecture

## System Flow Diagram

```
User Request
    |
    v
+-------------------+
|   FastAPI /ask    |
|   Endpoint        |
+-------------------+
    |
    +-----> RAG Search & LLM Inference
    |           |
    |           v
    |       Generate Answer
    |           |
    |           v
    |       Return Response
    |           |
    +----<------+
    |
    v
+-------------------+
|  Capture Metrics  |
| - Query text      |
| - Document name   |
| - Top_k param     |
| - Response time   |
| - Sources count   |
| - Answer length   |
| - Success status  |
+-------------------+
    |
    v
+-------------------+
| QueryLogger.      |
| log_query()       |
+-------------------+
    |
    v
+-------------------+
|  SQLite Database  |
|  user_queries     |
|  table            |
+-------------------+
```

## Analytics API Layer

```
┌─────────────────────────────────────────────────────────────┐
│                   Analytics REST API                        │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  GET /analytics/summary                                     │
│  └─> Aggregate statistics (total, success rate, avg time)   │
│                                                              │
│  GET /analytics/recent-queries?limit=10                     │
│  └─> Latest N queries with full details                     │
│                                                              │
│  GET /analytics/document-queries?document=<name>            │
│  └─> All queries filtered by document                       │
│                                                              │
│  POST /analytics/export?output_filename=queries.json        │
│  └─> Export all queries to JSON file                        │
│                                                              │
└─────────────────────────────────────────────────────────────┘
            |
            v
┌─────────────────────────────────────────────────────────────┐
│          SQLite Database (data/query_logs.db)               │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  TABLE: user_queries                                        │
│  ├─ id (PRIMARY KEY)                                        │
│  ├─ timestamp                                               │
│  ├─ query                                                   │
│  ├─ document                                                │
│  ├─ top_k                                                   │
│  ├─ num_sources_retrieved                                   │
│  ├─ answer_length                                           │
│  ├─ success                                                 │
│  ├─ error_message                                           │
│  └─ response_time_ms                                        │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

## Module Organization

```
app/
├── main.py
│   ├── Imports QueryLogger
│   ├── Initializes query_logger instance
│   ├── POST /ask
│   │   ├─ Measure execution time
│   │   ├─ Execute query
│   │   ├─ Capture response metadata
│   │   └─ Log via QueryLogger.log_query()
│   │
│   ├── GET /analytics/summary
│   ├── GET /analytics/recent-queries
│   ├── GET /analytics/document-queries
│   └── POST /analytics/export
│
├── logging_module.py
│   └── QueryLogger class
│       ├─ __init__(db_path)
│       ├─ _init_db()
│       ├─ log_query(...)
│       ├─ get_query_summary()
│       ├─ get_recent_queries(limit)
│       ├─ get_queries_by_document(doc)
│       └─ export_to_json(path)
│
└── config.py
    ├── QUERY_LOG_DB = data/query_logs.db
    └── QUERY_LOGGING_ENABLED = true
```

## Data Flow

```
Step 1: User makes request
    POST /ask
    {
        "question": "What is the architecture?",
        "top_k": 5
    }

Step 2: Endpoint captures metadata
    start_time = time.time()
    response = process_query(request)
    response_time = time.time() - start_time

Step 3: Log to database
    QueryLogger.log_query(
        query="What is the architecture?",
        document="architecture.pdf",
        top_k=5,
        num_sources=5,
        answer_length=523,
        success=True,
        response_time_ms=2345.67
    )

Step 4: SQLite stores record
    INSERT INTO user_queries VALUES (
        5,
        "2026-11-20T14:31:55",
        "What is the architecture?",
        "architecture.pdf",
        5,
        5,
        523,
        1,
        NULL,
        2345.67
    )

Step 5: Analytics endpoints query database
    SELECT ... FROM user_queries
    WHERE <filter conditions>
```

## Configuration

```
Environment Variables:
├─ QUERY_LOGGING_ENABLED (default: true)
│  └─ Controls whether logging is active
│
├─ UPLOAD_DIR (from config.py)
│  └─ Used for exporting JSON files
│
└─ DATA_DIR (from config.py)
   └─ Location of query_logs.db
```

## Processing Flow for /ask Endpoint

```
┌─────────────────────────────────────────┐
│ POST /ask                               │
│ {question, top_k}                       │
└──────────────┬──────────────────────────┘
               │
               v
┌──────────────────────────────────┐
│ start_time = time.time()         │
│ success = False                  │
│ error_message = None             │
└──────────────┬───────────────────┘
               │
               v
        ╔══════════════╗
        ║ TRY BLOCK    ║
        ╚══════╤═══════╝
               │
               ├─> Validate document exists
               │
               ├─> Perform RAG search
               │
               ├─> Rerank candidates (if enabled)
               │
               ├─> Run LLM inference
               │
               ├─> success = True
               │
               v
        ╔══════════════╗
        ║ FINALLY BLOCK║
        ╚══════╤═══════╝
               │
               ├─> response_time_ms = (time.time() - start_time) * 1000
               │
               ├─> IF query_logger:
               │       query_logger.log_query(
               │           query=request.question,
               │           document=rag.current_document,
               │           top_k=request.top_k,
               │           num_sources=len(sources),
               │           answer_length=len(answer),
               │           success=success,
               │           error_message=error_message,
               │           response_time_ms=response_time_ms
               │       )
               │
               v
        ┌──────────────┐
        │Return Response
        └──────────────┘
```

## Analytics Query Types

```
Aggregation Queries
├─ Total query count
├─ Success rate
├─ Document count
├─ Average response time
└─ Unique queries

Document-Based Queries
├─ Queries per document
├─ Success rate by document
└─ Average response time by document

Performance Analysis
├─ Top slow queries
├─ Top fast queries
└─ Performance trends

Quality Metrics
├─ Answer length distribution
├─ Sources retrieved
├─ Error patterns
└─ Failure rate by error type
```

## External Analysis Integration

```
┌────────────────────────────────┐
│   FastAPI Application          │
└────────┬───────────────────────┘
         │
         ├─> SQLite (query_logs.db)
         │
         └─> JSON Export (/analytics/export)
                    │
                    v
         ┌──────────────────────┐
         │ Python Analysis      │
         ├──────────────────────┤
         │ - Pandas DataFrame   │
         │ - Matplotlib Charts  │
         │ - Statistical Tests  │
         │ - ML Classification  │
         └──────────────────────┘
                    │
                    v
         ┌──────────────────────┐
         │ Reports/Dashboards   │
         ├──────────────────────┤
         │ - Question types     │
         │ - Performance trends │
         │ - User behavior      │
         │ - Quality metrics    │
         └──────────────────────┘
```

## Error Handling

```
Query Processing
       │
       ├─ HTTPException → error_message = detail
       ├─ Exception → error_message = str(e)
       │
       v
In FINALLY block:
       ├─ Always log, even if error occurred
       ├─ Logging doesn't interfere with error handling
       └─ Exception is re-raised after logging
```

## Performance Characteristics

```
Logging Operation: O(1)
├─ Single INSERT statement
├─ No complex joins
└─ Fire-and-forget design

Query Operations:
├─ get_query_summary() → O(n) where n = total queries
├─ get_recent_queries(k) → O(k log n)
├─ get_queries_by_document() → O(m) where m = queries for doc
└─ export_to_json() → O(n)

Storage:
├─ Per query: ~1KB
├─ 1,000 queries: ~1MB
├─ 1,000,000 queries: ~1GB
└─ Database is self-contained in data/query_logs.db
```

## Security Considerations

```
✓ No sensitive data stored
✓ User queries logged but isolated to SQLite
✓ Database file is local, not shared
✓ No external API calls
✓ Queries can be cleared by deleting data/query_logs.db
```

## Configuration Checklist

```
□ QUERY_LOGGING_ENABLED set (or use default: true)
□ data/ directory exists and is writable
□ Python has sqlite3 module (included by default)
□ FastAPI is running
□ No breaking changes to existing endpoints
```
