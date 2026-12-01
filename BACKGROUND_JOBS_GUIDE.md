# Background Job Processing Guide

## Overview

The application now supports background job processing using **APScheduler with SQLite**. This allows:

- **Asynchronous PDF uploads** that complete in seconds while processing happens on the server
- **Continue working** while PDFs are being indexed (users can close the browser)
- **Job status tracking** to monitor progress
- **Job cancellation** to stop processing if needed

## Architecture

```
User Upload
    ↓
/upload-async endpoint
    ↓
Save PDF to disk
    ↓
Submit job to TaskQueue (SQLite + APScheduler)
    ↓
Return job_id immediately (user gets instant feedback)
    ↓
Background worker processes ingest_pdf_task
    ↓
Update job status in database
```

## Endpoints

### 1. Upload PDF Asynchronously
**Endpoint**: `POST /upload-async`

**Request**:
```bash
curl -F "file=@document.pdf" http://localhost:8000/upload-async
```

**Response** (immediate):
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "pending",
  "message": "PDF upload queued for processing. Use /job/550e8400-e29b-41d4-a716-446655440000 to check status."
}
```

**Benefits**:
- Returns in milliseconds (just saves file and submits job)
- User can close browser immediately
- Processing continues on server

### 2. Check Job Status
**Endpoint**: `GET /job/{job_id}`

**Request**:
```bash
curl http://localhost:8000/job/550e8400-e29b-41d4-a716-446655440000
```

**Response** (pending):
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "pending",
  "job_type": "ingest_pdf",
  "created_at": "2024-11-23T12:40:23.630+05:30",
  "started_at": null,
  "completed_at": null,
  "result": null,
  "error": null
}
```

**Response** (running):
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "running",
  "job_type": "ingest_pdf",
  "created_at": "2024-11-23T12:40:23.630+05:30",
  "started_at": "2024-11-23T12:40:24.100+05:30",
  "completed_at": null,
  "result": null,
  "error": null
}
```

**Response** (completed):
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "completed",
  "job_type": "ingest_pdf",
  "created_at": "2024-11-23T12:40:23.630+05:30",
  "started_at": "2024-11-23T12:40:24.100+05:30",
  "completed_at": "2024-11-23T12:40:45.250+05:30",
  "result": {
    "document": "document.pdf",
    "chunks": 42,
    "reused": false,
    "message": "PDF extracted, chunked, embedded, and saved to LanceDB."
  },
  "error": null
}
```

**Response** (failed):
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "failed",
  "job_type": "ingest_pdf",
  "created_at": "2024-11-23T12:40:23.630+05:30",
  "started_at": "2024-11-23T12:40:24.100+05:30",
  "completed_at": "2024-11-23T12:40:45.250+05:30",
  "result": null,
  "error": "PDF file is corrupted or not supported"
}
```

**Job Status Values**:
- `pending` - Waiting in queue to be processed
- `running` - Currently processing
- `completed` - Finished successfully (check `result` field)
- `failed` - Encountered error (check `error` field)

### 3. Cancel a Job
**Endpoint**: `POST /job/{job_id}/cancel`

**Request**:
```bash
curl -X POST http://localhost:8000/job/550e8400-e29b-41d4-a716-446655440000/cancel
```

**Response** (success):
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "cancelled": true,
  "message": "Job cancelled successfully."
}
```

**Response** (already finished):
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "cancelled": false,
  "message": "Could not cancel job (may be completed or not found)."
}
```

### 4. Synchronous Upload (Legacy)
**Endpoint**: `POST /upload`

The original `/upload` endpoint is still available for backward compatibility. It blocks until processing completes (not recommended for large files).

## Usage Patterns

### Pattern 1: Fire-and-Forget with Polling

```javascript
// Upload PDF asynchronously
const response = await fetch('/upload-async', {
  method: 'POST',
  body: formData
});
const { job_id } = await response.json();
console.log('Upload started:', job_id);

// Poll status every 2 seconds
const pollInterval = setInterval(async () => {
  const statusResponse = await fetch(`/job/${job_id}`);
  const status = await statusResponse.json();
  
  console.log(`Job status: ${status.status}`);
  
  if (status.status === 'completed') {
    clearInterval(pollInterval);
    console.log('Upload complete!', status.result);
  } else if (status.status === 'failed') {
    clearInterval(pollInterval);
    console.error('Upload failed!', status.error);
  }
}, 2000);
```

### Pattern 2: Check Status Once

```bash
# Submit job
JOB_ID=$(curl -s -F "file=@document.pdf" http://localhost:8000/upload-async | jq -r '.job_id')

# Wait 10 seconds (assuming PDF processing takes ~5-10 seconds)
sleep 10

# Check final status
curl http://localhost:8000/job/$JOB_ID
```

### Pattern 3: User Closes Browser (Works!)

```javascript
// User uploads PDF
const response = await fetch('/upload-async', { method: 'POST', body: formData });
const { job_id } = await response.json();

// Save job_id to localStorage
localStorage.setItem('lastUploadJobId', job_id);

// User closes browser or navigates away - no problem!
// Server continues processing in background

// When user returns later, resume checking:
const savedJobId = localStorage.getItem('lastUploadJobId');
const statusResponse = await fetch(`/job/${savedJobId}`);
const status = await statusResponse.json();
// Status will show completion if processing finished
```

## Configuration

The background task queue is automatically initialized when the app starts.

**Storage**:
- Job data: `data/jobs.db` (SQLite database)
- Job state: `data/lancedb/apscheduler_jobs` table

**Concurrency**:
- Default: 4 worker threads
- Maximum jobs running simultaneously: 4
- Edit in `app/task_queue.py` if needed

## Monitoring

### View Active Jobs

```bash
# Using sqlite3 CLI
sqlite3 data/jobs.db "SELECT job_id, status, job_type FROM job_results ORDER BY created_at DESC LIMIT 10;"
```

### View Job Logs

```bash
# Check application logs (stdout)
# Look for lines like:
# - "Job {job_id} started"
# - "Job {job_id} completed successfully"
# - "Job {job_id} failed with error: ..."
```

## Extending for More Async Tasks

To add new background tasks:

1. **Create task function** in `app/tasks.py`:
```python
def my_new_task(params) -> Dict[str, Any]:
    # Do work...
    return {"result": "data"}
```

2. **Add endpoint** in `app/main.py`:
```python
@app.post("/my-async-operation")
async def my_operation():
    job_id = task_queue.submit_job(
        job_type="my_task",
        func=lambda: my_new_task(params),
        input_data={"param1": value1}
    )
    return {"job_id": job_id, "status": "pending"}
```

3. **Check status** using existing `/job/{job_id}` endpoint

## Comparison: Sync vs Async Upload

| Aspect | Sync (`/upload`) | Async (`/upload-async`) |
|--------|-----------------|------------------------|
| Response Time | Slow (5-30s for large PDFs) | Fast (< 100ms) |
| Browser Close | Cancels processing | Processing continues ✅ |
| User Experience | Blocks, spinner needed | Instant feedback |
| Polling | Not needed | Optional status check |
| Error Feedback | Immediate in response | In `/job/{id}` status |
| Recommendation | Small files only | **Recommended for all** |

## Troubleshooting

### Job stuck in "running" state?
Check logs for errors. If truly hung, restart the application (jobs database persists).

### "Job not found" error?
- Job ID might be mistyped
- Job database might be cleared
- Try viewing `/job/{id}` again

### Need to clear all jobs?
```bash
rm data/jobs.db
# Restart application - new database will be created
```

### High concurrency needed?
Edit `app/task_queue.py`, line ~50:
```python
executors={
    "default": ThreadPoolExecutor(max_workers=8)  # Increase from 4 to 8
}
```

## Performance Notes

- **SQLite backend**: Suitable for up to ~100 concurrent jobs per hour
- **For higher throughput**: Consider upgrading to Redis + Celery (see requirements-prod.txt)
- **Worker threads**: Each worker can process one job at a time
- **Memory**: Job database stays small (<10MB) with auto-cleanup

## Migration from Sync to Async UI

The existing `static/index.html` works with sync `/upload`. To enhance it:

1. **Change form submit** to POST to `/upload-async`
2. **Show job_id** to user
3. **Poll `/job/{job_id}`** while showing progress
4. **Enable document preview** only when job completes

See updated `QUICK_TEST_COMMANDS.md` for curl examples.
