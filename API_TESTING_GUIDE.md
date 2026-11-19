# 🔍 CURL TESTING GUIDE - CRUD API Endpoints

## 📋 Table of Contents
1. [Setup & Prerequisites](#setup)
2. [API Endpoints Overview](#endpoints)
3. [CREATE Operations](#create)
4. [READ Operations](#read)
5. [UPDATE Operations](#update)
6. [DELETE Operations](#delete)
7. [Quick Test Sequences](#sequences)
8. [Error Testing](#errors)

---

## 🚀 Setup & Prerequisites {#setup}

### 1. Start the API Server
```bash
# Navigate to your project directory
cd C:\Users\IsmailKhan\work\Dailywork\261006\engineering_rag_fastapi

# Start the FastAPI server
uvicorn CRUD_EXAMPLES:app --reload
```

**Output:**
```
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
INFO:     Application startup complete
```

### 2. Access the API
- **Main API**: http://localhost:8000
- **Auto Documentation**: http://localhost:8000/docs
- **Alternative Docs**: http://localhost:8000/redoc

### 3. Tools Needed
```bash
# Check if curl is installed
curl --version

# If not installed on Windows, install via:
# 1. Using Chocolatey: choco install curl
# 2. Or use PowerShell: Invoke-WebRequest (see PowerShell section below)
# 3. Or download from: https://curl.se/download.html
```

---

## 📡 API Endpoints Overview {#endpoints}

| Method | Endpoint | Purpose |
|--------|----------|---------|
| **POST** | `/api/chunks` | Create single chunk |
| **POST** | `/api/bulk-chunks` | Create multiple chunks |
| **GET** | `/api/chunks/{chunk_id}` | Read specific chunk |
| **GET** | `/api/documents/{doc_name}` | Read all chunks for document |
| **GET** | `/api/stats` | Get database statistics |
| **POST** | `/api/search` | Vector similarity search |
| **PUT** | `/api/chunks/{chunk_id}` | Update single chunk |
| **PUT** | `/api/documents/{doc_name}` | Replace all chunks in document |
| **DELETE** | `/api/chunks/{chunk_id}` | Delete single chunk |
| **DELETE** | `/api/documents/{doc_name}` | Delete all chunks in document |
| **DELETE** | `/api/all` | Clear entire database |

---

## ➕ CREATE Operations {#create}

### 1. Create Single Chunk

```bash
curl -X POST http://localhost:8000/api/chunks \
  -H "Content-Type: application/json" \
  -d '{
    "id": "doc1.pdf:0",
    "document": "doc1.pdf",
    "page": 1,
    "headings": ["Introduction"],
    "text": "This is the introduction to the document about machine learning.",
    "vector": [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
  }'
```

**Expected Response (200 OK):**
```json
{
  "status": "success",
  "id": "doc1.pdf:0",
  "message": "Chunk created successfully"
}
```

---

### 2. Create Multiple Chunks (Batch Insert) ⭐ RECOMMENDED

```bash
curl -X POST http://localhost:8000/api/bulk-chunks \
  -H "Content-Type: application/json" \
  -d '[
    {
      "id": "doc1.pdf:0",
      "document": "doc1.pdf",
      "page": 1,
      "headings": ["Introduction"],
      "text": "Introduction to neural networks.",
      "vector": [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
    },
    {
      "id": "doc1.pdf:1",
      "document": "doc1.pdf",
      "page": 2,
      "headings": ["Background"],
      "text": "Background on deep learning.",
      "vector": [0.15, 0.25, 0.35, 0.45, 0.55, 0.65, 0.75, 0.85, 0.95, 1.05]
    },
    {
      "id": "doc1.pdf:2",
      "document": "doc1.pdf",
      "page": 3,
      "headings": ["Methods"],
      "text": "Experimental methodology used.",
      "vector": [0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1]
    }
  ]'
```

**Expected Response (200 OK):**
```json
{
  "status": "success",
  "count": 3,
  "message": "Successfully created 3 chunks"
}
```

**Why use batch?**
- 100x faster than creating one-by-one
- Single atomic transaction
- All succeed or all fail together

---

### 3. Create Second Document

```bash
curl -X POST http://localhost:8000/api/bulk-chunks \
  -H "Content-Type: application/json" \
  -d '[
    {
      "id": "doc2.pdf:0",
      "document": "doc2.pdf",
      "page": 1,
      "headings": ["Introduction"],
      "text": "Natural language processing basics.",
      "vector": [0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2]
    },
    {
      "id": "doc2.pdf:1",
      "document": "doc2.pdf",
      "page": 2,
      "headings": ["Architecture"],
      "text": "BERT transformer architecture.",
      "vector": [0.35, 0.45, 0.55, 0.65, 0.75, 0.85, 0.95, 1.05, 1.15, 1.25]
    }
  ]'
```

---

## 🔍 READ Operations {#read}

### 1. Get Database Statistics

```bash
curl -X GET http://localhost:8000/api/stats
```

**Expected Response (200 OK):**
```json
{
  "status": "success",
  "total_chunks": 5,
  "total_documents": 2,
  "documents": [
    {"name": "doc1.pdf", "chunks": 3},
    {"name": "doc2.pdf", "chunks": 2}
  ]
}
```

---

### 2. Get Specific Chunk by ID

```bash
curl -X GET http://localhost:8000/api/chunks/doc1.pdf:0
```

**Expected Response (200 OK):**
```json
{
  "status": "success",
  "chunk": {
    "id": "doc1.pdf:0",
    "document": "doc1.pdf",
    "page": 1,
    "headings": ["Introduction"],
    "text": "Introduction to neural networks."
  }
}
```

**Get different chunk:**
```bash
curl -X GET http://localhost:8000/api/chunks/doc1.pdf:2
```

---

### 3. Get All Chunks for a Document

```bash
curl -X GET "http://localhost:8000/api/documents/doc1.pdf?limit=10"
```

**Expected Response (200 OK):**
```json
{
  "status": "success",
  "document": "doc1.pdf",
  "count": 3,
  "chunks": [
    {"id": "doc1.pdf:0", "document": "doc1.pdf", "page": 1, ...},
    {"id": "doc1.pdf:1", "document": "doc1.pdf", "page": 2, ...},
    {"id": "doc1.pdf:2", "document": "doc1.pdf", "page": 3, ...}
  ]
}
```

**With different limit:**
```bash
# Get only first 2 chunks
curl -X GET "http://localhost:8000/api/documents/doc1.pdf?limit=2"
```

---

### 4. Vector Similarity Search (Search within document)

```bash
curl -X POST http://localhost:8000/api/search \
  -H "Content-Type: application/json" \
  -d '{
    "query_vector": [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0],
    "top_k": 5,
    "document": "doc1.pdf"
  }'
```

**Expected Response (200 OK):**
```json
{
  "status": "success",
  "count": 3,
  "results": [
    {
      "document": "doc1.pdf",
      "id": "doc1.pdf:0",
      "text": "Introduction to neural networks.",
      "page": 1
    },
    {
      "document": "doc1.pdf",
      "id": "doc1.pdf:1",
      "text": "Background on deep learning.",
      "page": 2
    },
    {
      "document": "doc1.pdf",
      "id": "doc1.pdf:2",
      "text": "Experimental methodology used.",
      "page": 3
    }
  ]
}
```

---

### 5. Vector Search Across All Documents

```bash
curl -X POST http://localhost:8000/api/search \
  -H "Content-Type: application/json" \
  -d '{
    "query_vector": [0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1],
    "top_k": 3
  }'
```

**Without document filter, searches all documents:**
```json
{
  "status": "success",
  "count": 3,
  "results": [
    {"document": "doc1.pdf", "text": "...", ...},
    {"document": "doc1.pdf", "text": "...", ...},
    {"document": "doc2.pdf", "text": "...", ...}
  ]
}
```

---

## ✏️ UPDATE Operations {#update}

### 1. Update Single Chunk

```bash
curl -X PUT http://localhost:8000/api/chunks/doc1.pdf:0 \
  -H "Content-Type: application/json" \
  -d '{
    "id": "doc1.pdf:0",
    "document": "doc1.pdf",
    "page": 1,
    "headings": ["Introduction", "Overview"],
    "text": "UPDATED: New introduction content with more details.",
    "vector": [0.12, 0.22, 0.32, 0.42, 0.52, 0.62, 0.72, 0.82, 0.92, 1.02]
  }'
```

**Expected Response (200 OK):**
```json
{
  "status": "success",
  "id": "doc1.pdf:0",
  "message": "Chunk updated successfully"
}
```

**Verify update:**
```bash
curl -X GET http://localhost:8000/api/chunks/doc1.pdf:0
```

---

### 2. Replace All Chunks in a Document (Atomic)

```bash
curl -X PUT http://localhost:8000/api/documents/doc1.pdf \
  -H "Content-Type: application/json" \
  -d '[
    {
      "id": "doc1.pdf:0",
      "document": "doc1.pdf",
      "page": 1,
      "headings": ["Introduction"],
      "text": "REPLACED: Completely new introduction.",
      "vector": [0.11, 0.21, 0.31, 0.41, 0.51, 0.61, 0.71, 0.81, 0.91, 1.01]
    },
    {
      "id": "doc1.pdf:1",
      "document": "doc1.pdf",
      "page": 2,
      "headings": ["Section 1"],
      "text": "REPLACED: New section 1 content.",
      "vector": [0.12, 0.22, 0.32, 0.42, 0.52, 0.62, 0.72, 0.82, 0.92, 1.02]
    }
  ]'
```

**Expected Response (200 OK):**
```json
{
  "status": "success",
  "document": "doc1.pdf",
  "old_chunks": 3,
  "new_chunks": 2,
  "message": "Updated doc1.pdf with 2 chunks"
}
```

**Verify:**
```bash
# Should now have only 2 chunks instead of 3
curl -X GET http://localhost:8000/api/stats
```

---

## 🗑️ DELETE Operations {#delete}

### 1. Delete Single Chunk

```bash
curl -X DELETE http://localhost:8000/api/chunks/doc1.pdf:2
```

**Expected Response (200 OK):**
```json
{
  "status": "success",
  "id": "doc1.pdf:2",
  "message": "Chunk deleted successfully"
}
```

**Verify deletion:**
```bash
curl -X GET http://localhost:8000/api/chunks/doc1.pdf:2
# Should return 404 Not Found
```

---

### 2. Delete All Chunks in a Document

```bash
curl -X DELETE http://localhost:8000/api/documents/doc2.pdf
```

**Expected Response (200 OK):**
```json
{
  "status": "success",
  "document": "doc2.pdf",
  "deleted_chunks": 2,
  "message": "Deleted 2 chunks from doc2.pdf"
}
```

**Verify:**
```bash
curl -X GET http://localhost:8000/api/stats
# doc2.pdf should be gone
```

---

### 3. Clear Entire Database (Use with Caution!)

```bash
curl -X DELETE http://localhost:8000/api/all
```

**Expected Response (200 OK):**
```json
{
  "status": "success",
  "message": "All chunks deleted successfully",
  "warning": "This operation cannot be undone!"
}
```

**Verify:**
```bash
curl -X GET http://localhost:8000/api/stats
# Should show 0 chunks
```

---

## 🔄 Quick Test Sequences {#sequences}

### Sequence 1: Full CRUD Workflow

```bash
# 1. Create data
echo "1. Creating chunks..."
curl -X POST http://localhost:8000/api/bulk-chunks \
  -H "Content-Type: application/json" \
  -d '[{"id":"test:0","document":"test.pdf","page":1,"headings":[],"text":"Test content","vector":[0.1,0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.9,1.0]}]'

# 2. Verify creation
echo -e "\n2. Checking stats..."
curl -X GET http://localhost:8000/api/stats

# 3. Read specific chunk
echo -e "\n3. Reading chunk..."
curl -X GET http://localhost:8000/api/chunks/test:0

# 4. Update chunk
echo -e "\n4. Updating chunk..."
curl -X PUT http://localhost:8000/api/chunks/test:0 \
  -H "Content-Type: application/json" \
  -d '{"id":"test:0","document":"test.pdf","page":1,"headings":[],"text":"Updated content","vector":[0.1,0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.9,1.0]}'

# 5. Delete chunk
echo -e "\n5. Deleting chunk..."
curl -X DELETE http://localhost:8000/api/chunks/test:0

# 6. Verify deletion
echo -e "\n6. Final stats..."
curl -X GET http://localhost:8000/api/stats
```

---

### Sequence 2: Search Testing

```bash
# 1. Add test data
curl -X POST http://localhost:8000/api/bulk-chunks \
  -H "Content-Type: application/json" \
  -d '[
    {"id":"s1","document":"search.pdf","page":1,"headings":[],"text":"Machine learning is cool","vector":[0.1,0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.9,1.0]},
    {"id":"s2","document":"search.pdf","page":2,"headings":[],"text":"Deep learning networks","vector":[0.15,0.25,0.35,0.45,0.55,0.65,0.75,0.85,0.95,1.05]},
    {"id":"s3","document":"search.pdf","page":3,"headings":[],"text":"Neural network architecture","vector":[0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.9,1.0,1.1]}
  ]'

# 2. Search with query vector
echo -e "\n1. Searching..."
curl -X POST http://localhost:8000/api/search \
  -H "Content-Type: application/json" \
  -d '{"query_vector":[0.1,0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.9,1.0],"top_k":2}'

# 3. Get all for document
echo -e "\n2. Getting all chunks..."
curl -X GET http://localhost:8000/api/documents/search.pdf

# 4. Stats
echo -e "\n3. Stats..."
curl -X GET http://localhost:8000/api/stats
```

---

## ⚠️ Error Testing & Expected Responses {#errors}

### 404 - Chunk Not Found

```bash
curl -X GET http://localhost:8000/api/chunks/nonexistent:id
```

**Response (404 Not Found):**
```json
{
  "detail": "Chunk not found: nonexistent:id"
}
```

---

### 404 - Document Not Found

```bash
curl -X DELETE http://localhost:8000/api/documents/nonexistent.pdf
```

**Response (404 Not Found):**
```json
{
  "detail": "No chunks found for: nonexistent.pdf"
}
```

---

### 500 - Validation Error

```bash
# Missing required field
curl -X POST http://localhost:8000/api/chunks \
  -H "Content-Type: application/json" \
  -d '{"id": "test:0"}'  # Missing other required fields
```

**Response (422 Validation Error):**
```json
{
  "detail": [
    {
      "loc": ["body", "document"],
      "msg": "field required",
      "type": "value_error.missing"
    }
  ]
}
```

---

## 💻 PowerShell Alternative (Windows)

If curl is not available, use PowerShell:

### GET Request
```powershell
$uri = "http://localhost:8000/api/stats"
$response = Invoke-WebRequest -Uri $uri -Method Get
$response.Content | ConvertFrom-Json | ConvertTo-Json -Depth 10
```

### POST Request
```powershell
$uri = "http://localhost:8000/api/chunks"
$body = @{
    id = "doc1.pdf:0"
    document = "doc1.pdf"
    page = 1
    headings = @("Introduction")
    text = "Introduction text"
    vector = @(0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0)
} | ConvertTo-Json

$response = Invoke-WebRequest -Uri $uri -Method Post `
    -Headers @{"Content-Type" = "application/json"} `
    -Body $body

$response.Content | ConvertFrom-Json | ConvertTo-Json -Depth 10
```

### DELETE Request
```powershell
$uri = "http://localhost:8000/api/chunks/doc1.pdf:0"
$response = Invoke-WebRequest -Uri $uri -Method Delete
$response.Content | ConvertFrom-Json | ConvertTo-Json -Depth 10
```

---

## 🎯 Tips & Tricks

### 1. Pretty Print JSON Responses
```bash
# Using jq (if installed)
curl -X GET http://localhost:8000/api/stats | jq .

# Or using Python
curl -X GET http://localhost:8000/api/stats | python -m json.tool
```

### 2. Save Response to File
```bash
curl -X GET http://localhost:8000/api/stats > response.json
```

### 3. Test with Authentication (if added later)
```bash
curl -X GET http://localhost:8000/api/stats \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### 4. Timing Request
```bash
curl -w "Total time: %{time_total}s\n" \
  -X GET http://localhost:8000/api/stats
```

### 5. Only Show Response Headers
```bash
curl -i -X GET http://localhost:8000/api/stats
```

---

## 📊 Testing Checklist

- [ ] Server is running on http://localhost:8000
- [ ] Can access http://localhost:8000/docs (Swagger UI)
- [ ] POST /api/bulk-chunks works
- [ ] GET /api/stats works and shows data
- [ ] GET /api/chunks/{id} works
- [ ] GET /api/documents/{name} works
- [ ] POST /api/search works
- [ ] PUT /api/chunks/{id} works
- [ ] PUT /api/documents/{name} works
- [ ] DELETE /api/chunks/{id} works
- [ ] DELETE /api/documents/{name} works
- [ ] DELETE /api/all works
- [ ] Error handling works (404, 422, etc)

---

## 📚 Additional Resources

- **OpenAPI/Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **curl Documentation**: https://curl.se/docs/
- **FastAPI Docs**: https://fastapi.tiangolo.com/

---

**Happy Testing!** 🚀
