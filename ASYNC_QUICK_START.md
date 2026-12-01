# Quick Start: Async PDF Upload

## TL;DR - The Problem Solved

**Before**: Upload a large PDF, app blocks for 5-30 seconds, user sees loading spinner
**After**: Upload returns instantly, PDF processes in background, user can close browser or continue working

## Get Started in 30 Seconds

### 1. Start the Server
```bash
conda activate ragOnFastApi
cd engineering_rag_fastapi
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### 2. Upload a PDF
```bash
# Save this to upload.sh or upload.bat
curl -F "file=@document.pdf" http://localhost:8000/upload-async

# Response (instant!):
# {
#   "job_id": "550e8400-e29b-41d4-a716-446655440000",
#   "status": "pending",
#   "message": "PDF upload queued for processing. Use /job/550e8400-e29b-41d4-a716-446655440000 to check status."
# }
```

### 3. Check Status (anytime, anywhere)
```bash
curl http://localhost:8000/job/550e8400-e29b-41d4-a716-446655440000

# Initial response:
# { "status": "pending", ... }

# After a moment:
# { "status": "running", "started_at": "2026-11-23T..." ... }

# When done:
# { "status": "completed", "result": { "document": "...", "chunks": 42 }, ... }
```

## Common Scenarios

### Scenario 1: Upload and Forget
```bash
# Upload PDF and close terminal immediately
JOB_ID=$(curl -s -F "file=@large-document.pdf" http://localhost:8000/upload-async | jq -r '.job_id')

# Check back later (even after closing terminal)
curl http://localhost:8000/job/$JOB_ID

# Result will be there!
```

### Scenario 2: Monitor Upload Progress
```bash
# Upload
JOB_ID=$(curl -s -F "file=@document.pdf" http://localhost:8000/upload-async | jq -r '.job_id')

# Poll every 2 seconds
while true; do
  STATUS=$(curl -s http://localhost:8000/job/$JOB_ID | jq -r '.status')
  echo "Status: $STATUS"
  
  if [ "$STATUS" = "completed" ] || [ "$STATUS" = "failed" ]; then
    break
  fi
  
  sleep 2
done

# View full result
curl http://localhost:8000/job/$JOB_ID | jq '.result'
```

### Scenario 3: Batch Upload Multiple PDFs
```bash
# Upload all PDFs and collect job IDs
JOB_IDS=()
for file in *.pdf; do
  ID=$(curl -s -F "file=@$file" http://localhost:8000/upload-async | jq -r '.job_id')
  JOB_IDS+=($ID)
  echo "Uploaded $file: $ID"
done

# Wait for all to complete
echo "Waiting for all jobs..."
for id in "${JOB_IDS[@]}"; do
  while true; do
    STATUS=$(curl -s http://localhost:8000/job/$id | jq -r '.status')
    [ "$STATUS" = "completed" ] && break
    sleep 1
  done
  echo "Job $id completed"
done

echo "All uploads done!"
```

### Scenario 4: Check if PDF is Already Indexed
```bash
# Upload returns immediately with job_id
curl -F "file=@document.pdf" http://localhost:8000/upload-async

# Wait for completion
curl http://localhost:8000/job/<job_id>

# Check result for "reused" flag
# If reused=true, PDF was already indexed (no duplicate processing!)
```

## JavaScript / Frontend

### Simple Usage
```javascript
// Make sure async-uploader.js is loaded
// <script src="/static/async-uploader.js"></script>

const uploader = new AsyncUploader();

// Get file from input
const file = document.getElementById('fileInput').files[0];

// Upload and wait for completion
uploader.uploadAndWait(file, (status) => {
  console.log(`Status: ${status.status}`);
  // Update UI with status
  if (status.status === 'running') {
    console.log('Processing PDF...');
  }
}).then(result => {
  console.log('Done!', result.result);
  // Show result to user
}).catch(error => {
  console.error('Upload failed:', error.message);
});
```

### HTML Form Example
```html
<form id="uploadForm">
  <input type="file" id="fileInput" accept=".pdf" required>
  <button type="submit">Upload PDF</button>
</form>

<div id="progress" style="display: none;">
  <div id="progressBar" style="width: 100%; background: #ddd;">
    <div id="progressFill" style="width: 0%; background: green; height: 20px;"></div>
  </div>
  <p id="status"></p>
  <button id="cancelBtn">Cancel</button>
</div>

<script src="/static/async-uploader.js"></script>
<script>
  const uploader = new AsyncUploader();
  
  document.getElementById('uploadForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const file = document.getElementById('fileInput').files[0];
    
    document.getElementById('uploadForm').style.display = 'none';
    document.getElementById('progress').style.display = 'block';
    
    try {
      const result = await uploader.uploadAndWait(file, (status) => {
        document.getElementById('status').textContent = `Status: ${status.status}`;
        
        const widths = {
          'pending': 20,
          'running': 50,
          'completed': 100
        };
        document.getElementById('progressFill').style.width = (widths[status.status] || 20) + '%';
      });
      
      alert('Upload complete! ' + result.result.chunks + ' chunks indexed.');
    } catch (error) {
      alert('Upload failed: ' + error.message);
    }
  });
</script>
```

## Status Values Explained

| Status | Meaning | What's Happening |
|--------|---------|-----------------|
| `pending` | Waiting in queue | Job created, waiting for worker thread |
| `running` | Currently processing | Worker is converting PDF, chunking, embedding |
| `completed` | Done successfully | Result available in `result` field |
| `failed` | Error occurred | Check `error` field for details |

## Response Structure

### Upload Response
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "pending",
  "message": "PDF upload queued for processing. Use /job/550e8400-e29b-41d4-a716-446655440000 to check status."
}
```

### Status Response (while pending)
```json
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

### Status Response (completed)
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "completed",
  "job_type": "ingest_pdf",
  "created_at": "2026-11-23T12:40:23.630+05:30",
  "started_at": "2026-11-23T12:40:24.100+05:30",
  "completed_at": "2026-11-23T12:40:45.250+05:30",
  "result": {
    "document": "document.pdf",
    "chunks": 42,
    "reused": false,
    "message": "PDF extracted, chunked, embedded, and saved to LanceDB."
  },
  "error": null
}
```

## Troubleshooting

### "Job not found" error
- Job ID might be wrong (copy-paste check)
- Or the SQLite database was cleared
- Try re-uploading the PDF

### "Upload still pending after 5 minutes"
- Check server logs: `uvicorn app.main:app`
- Large PDFs (500+ pages) can take time
- Server might have crashed (check worker threads)

### "Failed: PDF file is corrupted"
- Uploaded file might be incomplete
- Try re-uploading
- Test with a different PDF

### Need to cancel a job?
```bash
curl -X POST http://localhost:8000/job/<job_id>/cancel

# Note: Can only cancel pending jobs, not running ones
```

## Performance Tips

1. **Batch uploads**: Upload multiple PDFs, they process in parallel (4 at a time)
2. **Large PDFs**: Really large PDFs (1000+ pages) take time, that's normal
3. **Network**: Upload only takes seconds, all processing is on server
4. **Polling**: Check status every 2-5 seconds (don't hammer the server)

## API Reference

### POST /upload-async
Upload a PDF asynchronously
```bash
curl -F "file=@document.pdf" http://localhost:8000/upload-async
```

**Response**: `UploadJobResponse` with job_id

### GET /job/{job_id}
Check job status
```bash
curl http://localhost:8000/job/550e8400-e29b-41d4-a716-446655440000
```

**Response**: `JobStatusResponse` with current status and result

### POST /job/{job_id}/cancel
Cancel a pending job
```bash
curl -X POST http://localhost:8000/job/550e8400-e29b-41d4-a716-446655440000/cancel
```

**Response**: `JobCancelResponse` with success status

## Original Endpoints (Still Work!)

- **POST /upload** - Synchronous upload (blocks until complete)
- **GET /ask** - Ask questions (works as before)
- **GET /health** - Health check
- **GET /current-document** - Get current PDF name

## Learn More

- Full documentation: See `BACKGROUND_JOBS_GUIDE.md`
- Run tests: `python test_async_upload.py`
- Architecture: See `ASYNC_IMPLEMENTATION_SUMMARY.md`

---

**Happy async processing!** 🚀
