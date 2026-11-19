# 🧪 API TESTING - QUICK REFERENCE CARD

## ⚡ 30-Second Setup

```bash
# Terminal 1: Start API Server
cd C:\Users\IsmailKhan\work\Dailywork\261006\engineering_rag_fastapi
uvicorn CRUD_EXAMPLES:app --reload
# Server runs at: http://localhost:8000
```

```bash
# Terminal 2: Run Tests
# Test health check
curl -X GET http://localhost:8000/api/stats
```

---

## 📡 All Endpoints (Copy-Paste Ready)

### Health Check
```bash
curl -X GET http://localhost:8000/api/stats
```

### Create Single
```bash
curl -X POST http://localhost:8000/api/chunks \
  -H "Content-Type: application/json" \
  -d '{"id":"doc:0","document":"doc.pdf","page":1,"headings":[],"text":"content","vector":[0.1,0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.9,1.0]}'
```

### Create Bulk (Multiple at once)
```bash
curl -X POST http://localhost:8000/api/bulk-chunks \
  -H "Content-Type: application/json" \
  -d '[
    {"id":"doc:0","document":"doc.pdf","page":1,"headings":[],"text":"content 1","vector":[0.1,0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.9,1.0]},
    {"id":"doc:1","document":"doc.pdf","page":2,"headings":[],"text":"content 2","vector":[0.15,0.25,0.35,0.45,0.55,0.65,0.75,0.85,0.95,1.05]}
  ]'
```

### Read Stats
```bash
curl -X GET http://localhost:8000/api/stats
```

### Read Specific Chunk
```bash
curl -X GET http://localhost:8000/api/chunks/doc:0
```

### Read Document
```bash
curl -X GET http://localhost:8000/api/documents/doc.pdf
```

### Search (Vector)
```bash
curl -X POST http://localhost:8000/api/search \
  -H "Content-Type: application/json" \
  -d '{"query_vector":[0.1,0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.9,1.0],"top_k":5,"document":"doc.pdf"}'
```

### Update Chunk
```bash
curl -X PUT http://localhost:8000/api/chunks/doc:0 \
  -H "Content-Type: application/json" \
  -d '{"id":"doc:0","document":"doc.pdf","page":1,"headings":[],"text":"updated content","vector":[0.1,0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.9,1.0]}'
```

### Update Document
```bash
curl -X PUT http://localhost:8000/api/documents/doc.pdf \
  -H "Content-Type: application/json" \
  -d '[{"id":"doc:0","document":"doc.pdf","page":1,"headings":[],"text":"new content","vector":[0.1,0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.9,1.0]}]'
```

### Delete Chunk
```bash
curl -X DELETE http://localhost:8000/api/chunks/doc:0
```

### Delete Document
```bash
curl -X DELETE http://localhost:8000/api/documents/doc.pdf
```

### Delete All
```bash
curl -X DELETE http://localhost:8000/api/all
```

---

## 🎯 Test Sequences

### Full CRUD in 60 seconds
```bash
# 1. Create
curl -X POST http://localhost:8000/api/bulk-chunks \
  -H "Content-Type: application/json" \
  -d '[{"id":"t:0","document":"test.pdf","page":1,"headings":[],"text":"test","vector":[0.1,0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.9,1.0]}]'

# 2. Read
curl -X GET http://localhost:8000/api/stats

# 3. Update
curl -X PUT http://localhost:8000/api/chunks/t:0 \
  -H "Content-Type: application/json" \
  -d '{"id":"t:0","document":"test.pdf","page":1,"headings":[],"text":"updated","vector":[0.1,0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.9,1.0]}'

# 4. Delete
curl -X DELETE http://localhost:8000/api/chunks/t:0

# 5. Verify
curl -X GET http://localhost:8000/api/stats
```

---

## 🔗 Resources

| Resource | URL |
|----------|-----|
| Swagger UI | http://localhost:8000/docs |
| ReDoc | http://localhost:8000/redoc |
| Testing Guide | See API_TESTING_GUIDE.md |
| Bash Script | See API_TESTING_CURL.sh |
| Batch Script | See API_TESTING_CURL.bat |

---

## 💾 Save This Command Set

Create file: `quick_test.sh`
```bash
#!/bin/bash
BASE="http://localhost:8000"

echo "=== Stats ==="
curl -X GET $BASE/api/stats

echo -e "\n=== Create ==="
curl -X POST $BASE/api/bulk-chunks \
  -H "Content-Type: application/json" \
  -d '[{"id":"q:0","document":"quick.pdf","page":1,"headings":[],"text":"quick test","vector":[0.1,0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.9,1.0]}]'

echo -e "\n=== Read ==="
curl -X GET $BASE/api/documents/quick.pdf

echo -e "\n=== Search ==="
curl -X POST $BASE/api/search \
  -H "Content-Type: application/json" \
  -d '{"query_vector":[0.1,0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.9,1.0],"top_k":1}'

echo -e "\n=== Final Stats ==="
curl -X GET $BASE/api/stats
```

Run with:
```bash
chmod +x quick_test.sh
./quick_test.sh
```

---

## 🪟 PowerShell Version

```powershell
$uri = "http://localhost:8000/api/stats"
$response = Invoke-WebRequest -Uri $uri -Method Get
$response.Content | ConvertFrom-Json | ConvertTo-Json -Depth 10
```

---

## 📌 Important Notes

✅ **Server must be running**: `uvicorn CRUD_EXAMPLES:app --reload`
✅ **Use different terminal**: Run curl commands in separate terminal
✅ **Vector size**: Example uses 10 dimensions, adjust as needed
✅ **Batch insert**: 100x faster than one-by-one
✅ **Atomic operations**: All create/delete/update are atomic (transaction safe)

---

## ✨ Quick Troubleshooting

| Issue | Solution |
|-------|----------|
| Connection refused | Check server is running on correct port |
| JSON parse error | Ensure JSON is valid (check quotes) |
| 404 Not Found | Check chunk ID or document name exists |
| 422 Validation error | Missing required fields in JSON |
| Slow responses | Might be loading models, wait and retry |

---

**Ready to test? Start the server, then copy-paste any command above!** 🚀
