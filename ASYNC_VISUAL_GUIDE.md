# Async Job Processing - Visual Guide

## Comparison: Before vs After

### BEFORE: Synchronous Upload
```
User                          Server
  │
  ├─ POST /upload ───────────>│
  │  (send PDF)                │ Processing...
  │                            │ - Convert PDF
  │                            │ - Chunk document
  │                            │ - Generate embeddings
  │                            │ [WAITING... 15 seconds]
  │                            │
  │<─── 200 OK ───────────────┤
  │   (finally!)               │ Done!
  │
  Problem: User sees loading spinner for 15+ seconds
  Problem: If browser closes, processing stops
```

### AFTER: Asynchronous Upload
```
User                          Server                  Worker Threads
  │
  ├─ POST /upload-async ─────>│
  │  (send PDF)                │ ✓ Save file (100ms)
  │                            │ ✓ Create job record
  │                            │ ✓ Queue job
  │<─── 200 OK ───────────────┤
  │  (instant!)                │ ✓ Return job_id
  │  job_id = "123..."         │
  │                            │ ├─────────────────────>│
  │                            │ │ Process PDF          │
  │ [Close browser - no problem] │ │ - Convert           │
  │                            │ │ - Chunk             │
  │ [Later: check status]      │ │ - Embed             │
  │                            │ │                     │
  ├─ GET /job/123... ────────>│ │ [WORKING...]        │
  │                            │ │                     │
  │<─ {status: running} ───────┤ │                     │
  │                            │ │ [DONE!] ────────────┤
  │ [Wait 2 seconds]           │ │
  │                            │ │
  ├─ GET /job/123... ────────>│ │
  │                            │ │
  │<─ {status: completed, ─────┤
  │    result: {...}}          │
  │
  Benefit: Instant response, background processing, browser can close
```

## Request/Response Flow

### Upload Request
```
POST /upload-async
Content-Type: multipart/form-data

file: <PDF binary data>

RESPONSE (< 100ms):
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "pending",
  "message": "PDF upload queued for processing. Use /job/550e8400-e29b-41d4-a716-446655440000 to check status."
}
```

### Status Check (while pending)
```
GET /job/550e8400-e29b-41d4-a716-446655440000

RESPONSE:
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "pending",
  "job_type": "ingest_pdf",
  "created_at": "2026-11-23T12:40:23.630+05:30",
  "started_at": null,
  "completed_at": null,
  "result": null,
  "error": null
}
```

### Status Check (while running)
```
GET /job/550e8400-e29b-41d4-a716-446655440000

RESPONSE:
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "running",
  "job_type": "ingest_pdf",
  "created_at": "2026-11-23T12:40:23.630+05:30",
  "started_at": "2026-11-23T12:40:24.100+05:30",
  "completed_at": null,
  "result": null,
  "error": null
}
```

### Status Check (completed)
```
GET /job/550e8400-e29b-41d4-a716-446655440000

RESPONSE:
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "completed",
  "job_type": "ingest_pdf",
  "created_at": "2026-11-23T12:40:23.630+05:30",
  "started_at": "2026-11-23T12:40:24.100+05:30",
  "completed_at": "2026-11-23T12:40:45.250+05:30",
  "result": {
    "document": "14_Hardin_County_Rhudes_Creek_Solar_Final_Geotech_Report.pdf",
    "chunks": 1248,
    "reused": false,
    "message": "PDF extracted, chunked, embedded, and saved to LanceDB."
  },
  "error": null
}
```

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        FastAPI Application                      │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │                      HTTP Endpoints                         │ │
│  ├────────────────────────────────────────────────────────────┤ │
│  │  POST /upload-async     → Returns job_id instantly         │ │
│  │  GET /job/{id}          → Check job status                 │ │
│  │  POST /job/{id}/cancel  → Cancel pending job               │ │
│  │  POST /upload           → Original sync endpoint (unchanged)│ │
│  │  GET /ask               → Query documents (unchanged)       │ │
│  │  GET /health            → Health check (unchanged)          │ │
│  └────────────────────────────────────────────────────────────┘ │
│                            │                                      │
│                            ▼                                      │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │                    TaskQueue Manager                        │ │
│  ├────────────────────────────────────────────────────────────┤ │
│  │  - Manages 4 worker threads                                │ │
│  │  - Queue: job_id, function pairs                           │ │
│  │  - Database: SQLite job_results table                      │ │
│  │  - Updates job status: pending→running→completed/failed    │ │
│  └────────────────────────────────────────────────────────────┘ │
│       │              │              │              │             │
│       ▼              ▼              ▼              ▼             │
│  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐           │
│  │ Worker1 │  │ Worker2 │  │ Worker3 │  │ Worker4 │           │
│  │ Thread  │  │ Thread  │  │ Thread  │  │ Thread  │           │
│  └─────────┘  └─────────┘  └─────────┘  └─────────┘           │
│       │              │              │              │             │
│       └──────────────┴──────────────┴──────────────┘             │
│                     │                                             │
│                     ▼                                             │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │            Shared RAGStore Instance                        │ │
│  ├────────────────────────────────────────────────────────────┤ │
│  │  - PDF conversion (Docling)                                │ │
│  │  - Chunking (HybridChunker)                                │ │
│  │  - Embedding (BGE-M3)                                      │ │
│  │  - LanceDB storage                                         │ │
│  └────────────────────────────────────────────────────────────┘ │
│                                                                   │
└─────────────────────────────────────────────────────────────────┘
              │                        │
              ▼                        ▼
         File System              SQLite Database
      data/uploads/            data/jobs.db
        *.pdf files             job_results
                                apscheduler_jobs*
                                (*if using APScheduler)
```

## Job State Machine

```
                    ┌─────────┐
                    │ CREATED │
                    └────┬────┘
                         │
                         ▼
                    ┌─────────┐
                    │ PENDING │  ◄─── Waiting in queue
                    └────┬────┘
                         │  (Worker picks up job)
                         ▼
                    ┌─────────┐
                    │ RUNNING │  ◄─── Processing PDF
                    └──┬──┬───┘
                       │  │
         (Success)      │  └─ (Error)
              │         │      │
              ▼         ▼      ▼
         ┌────────┐  ┌──────┐
         │COMPLETE│  │FAILED│
         └────────┘  └──────┘
              │         │
              └─────┬───┘
                    ▼
           Result stored in DB
```

## Data Flow: PDF Upload to Query

```
1. User uploads PDF
   │
   ├─► POST /upload-async
   │   │
   │   └─► Save file to data/uploads/
   │   │
   │   └─► Create JobResult record (status=pending)
   │   │
   │   └─► Queue job
   │   │
   │   └─► Return job_id immediately
   │
   ├─► Client stores job_id
   │
   └─► User can close browser
       └─► Server continues!

2. Worker processes job
   │
   ├─► Pick job from queue
   │   │
   │   └─► Update status = running
   │
   ├─► Convert PDF (Docling)
   │   │
   │   └─► Extract text, structure
   │
   ├─► Chunk document (HybridChunker)
   │   │
   │   └─► Break into ~1248 chunks
   │
   ├─► Generate embeddings (BGE-M3)
   │   │
   │   └─► Vector representation
   │
   ├─► Store in LanceDB
   │   │
   │   └─► Enable semantic search
   │
   └─► Update status = completed
       │
       └─► Store result in job_results table

3. User checks status
   │
   ├─► GET /job/{job_id}
   │   │
   │   └─► Query job_results table
   │       │
   │       └─► Return current status + result
   │
   └─► If completed:
       │
       ├─► Use GET /ask to query document
       │   │
       │   └─► Retrieve from LanceDB
       │       │
       │       └─► Generate answer
       │
       └─► Document is ready for search!
```

## Worker Thread Lifecycle

```
Application Startup
      │
      ▼
TaskQueue.__init__()
      │
      ├─► Create SQLite database (jobs.db)
      │   │
      │   └─► Create job_results table
      │
      ├─► Create Queue object
      │   │
      │   └─► Empty initially
      │
      └─► Start 4 worker threads
          │
          └─► Each thread runs _worker_loop()

                _worker_loop():
                │
                ├─► Wait for job in queue (timeout=1s)
                │   │
                │   └─► If no job, loop again
                │
                ├─► Get (job_id, function) from queue
                │   │
                │   └─► Remove from queue
                │
                └─► _execute_job(job_id, function)
                    │
                    ├─► Update status = running
                    │   │
                    │   └─► Save to DB
                    │
                    ├─► Execute function()
                    │   │
                    │   └─► Get result
                    │
                    ├─► Update status = completed
                    │   │
                    │   ├─► Save result to DB
                    │   │
                    │   └─► Save completion timestamp
                    │
                    └─► On error:
                        │
                        ├─► Update status = failed
                        │   │
                        │   ├─► Save error message
                        │   │
                        │   └─► Log details
                        │
                        └─► Loop back to waiting

Application Shutdown
      │
      ▼
TaskQueue.shutdown()
      │
      ├─► Set running = False
      │   │
      │   └─► Signal workers to stop
      │
      ├─► Wait for workers to finish
      │   │
      │   └─► (timeout: 5 seconds each)
      │
      └─► Graceful shutdown complete
```

## Performance Timeline

For a typical 500-page PDF:

```
Time  │ Action                              │ Duration
──────┼─────────────────────────────────────┼──────────
0ms   │ User submits PDF                    │
50ms  │ File saved to disk                  │
100ms │ ◄─── RESPONSE WITH JOB_ID ◄────────│ < 100ms ✅
      │ User can close browser NOW          │
150ms │ Worker picks up job                 │
200ms │ Docling: Convert PDF to text        │ ~2 seconds
2200ms│ HybridChunker: Create chunks        │ ~1 second
3200ms│ BGE-M3: Generate embeddings         │ ~3 seconds (GPU accelerated)
6200ms│ LanceDB: Store vectors              │ ~0.5 seconds
6700ms│ ◄─── JOB COMPLETED ◄────────────────│ Total: 6.7 seconds
      │ Client polls and sees result        │
```

Timeline shows:
- Upload response: < 100ms (essentially instant)
- Total processing: ~6-7 seconds for 500-page PDF
- Large PDFs (1000 pages): ~15-20 seconds
- Tiny PDFs: ~2-3 seconds

## Concurrency Example

```
Time │ Worker 1          │ Worker 2          │ Worker 3          │ Worker 4
─────┼─────────────────┼─────────────────┼─────────────────┼─────────────
0s   │ Idle            │ Idle            │ Idle            │ Idle
1s   │ PDF-A starts    │ Idle            │ Idle            │ Idle
2s   │ PDF-A processing│ PDF-B starts    │ Idle            │ Idle
3s   │ PDF-A processing│ PDF-B processing│ PDF-C starts    │ Idle
4s   │ PDF-A processing│ PDF-B processing│ PDF-C processing│ PDF-D starts
5s   │ PDF-A done      │ PDF-B processing│ PDF-C processing│ PDF-D processing
6s   │ PDF-E starts    │ PDF-B done      │ PDF-C processing│ PDF-D processing
...  │ ...             │ ...             │ ...             │ ...
─────┼─────────────────┼─────────────────┼─────────────────┼─────────────

4 PDFs processing in parallel!
Maximum throughput: 4 PDFs at a time
```

---

For detailed examples and usage, see [ASYNC_QUICK_START.md](ASYNC_QUICK_START.md)
