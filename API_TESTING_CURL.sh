#!/bin/bash
# CURL TESTING GUIDE FOR CRUD_EXAMPLES.py
# Test all API endpoints with curl commands

# ============================================================================
# 1. SETUP - Start the API Server
# ============================================================================
# In a terminal, run:
# uvicorn CRUD_EXAMPLES:app --reload
# 
# Server will be running at: http://localhost:8000
# API Docs available at: http://localhost:8000/docs
# ============================================================================


# ============================================================================
# HEALTH CHECK
# ============================================================================

echo "=== Testing API Health ==="
curl -X GET http://localhost:8000/api/stats


# ============================================================================
# 1. CREATE OPERATIONS
# ============================================================================

echo -e "\n\n=== CREATE: Add Single Chunk ==="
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


echo -e "\n\n=== CREATE: Add Bulk Chunks (Multiple at once) ==="
curl -X POST http://localhost:8000/api/bulk-chunks \
  -H "Content-Type: application/json" \
  -d '[
    {
      "id": "doc1.pdf:1",
      "document": "doc1.pdf",
      "page": 2,
      "headings": ["Background", "History"],
      "text": "Background information about neural networks and deep learning.",
      "vector": [0.15, 0.25, 0.35, 0.45, 0.55, 0.65, 0.75, 0.85, 0.95, 1.05]
    },
    {
      "id": "doc1.pdf:2",
      "document": "doc1.pdf",
      "page": 3,
      "headings": ["Methods"],
      "text": "The methods section describes our experimental approach and techniques.",
      "vector": [0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1]
    },
    {
      "id": "doc1.pdf:3",
      "document": "doc1.pdf",
      "page": 4,
      "headings": ["Results"],
      "text": "Results show that our model achieved 95% accuracy on the test set.",
      "vector": [0.25, 0.35, 0.45, 0.55, 0.65, 0.75, 0.85, 0.95, 1.05, 1.15]
    }
  ]'


echo -e "\n\n=== CREATE: Add Another Document ==="
curl -X POST http://localhost:8000/api/bulk-chunks \
  -H "Content-Type: application/json" \
  -d '[
    {
      "id": "doc2.pdf:0",
      "document": "doc2.pdf",
      "page": 1,
      "headings": ["Introduction"],
      "text": "Introduction to natural language processing and transformers.",
      "vector": [0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2]
    },
    {
      "id": "doc2.pdf:1",
      "document": "doc2.pdf",
      "page": 2,
      "headings": ["Architecture"],
      "text": "BERT architecture uses bidirectional attention and transformer layers.",
      "vector": [0.35, 0.45, 0.55, 0.65, 0.75, 0.85, 0.95, 1.05, 1.15, 1.25]
    }
  ]'


# ============================================================================
# 2. READ OPERATIONS
# ============================================================================

echo -e "\n\n=== READ: Get Statistics ==="
curl -X GET http://localhost:8000/api/stats


echo -e "\n\n=== READ: Get Specific Chunk by ID ==="
curl -X GET http://localhost:8000/api/chunks/doc1.pdf:0


echo -e "\n\n=== READ: Get All Chunks for a Document ==="
curl -X GET "http://localhost:8000/api/documents/doc1.pdf?limit=10"


echo -e "\n\n=== READ: Get All Chunks for Another Document ==="
curl -X GET "http://localhost:8000/api/documents/doc2.pdf?limit=10"


echo -e "\n\n=== READ: Vector Similarity Search ==="
curl -X POST http://localhost:8000/api/search \
  -H "Content-Type: application/json" \
  -d '{
    "query_vector": [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0],
    "top_k": 5,
    "document": "doc1.pdf"
  }'


echo -e "\n\n=== READ: Vector Search Across All Documents ==="
curl -X POST http://localhost:8000/api/search \
  -H "Content-Type: application/json" \
  -d '{
    "query_vector": [0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1],
    "top_k": 3
  }'


# ============================================================================
# 3. UPDATE OPERATIONS
# ============================================================================

echo -e "\n\n=== UPDATE: Update Single Chunk ==="
curl -X PUT http://localhost:8000/api/chunks/doc1.pdf:0 \
  -H "Content-Type: application/json" \
  -d '{
    "id": "doc1.pdf:0",
    "document": "doc1.pdf",
    "page": 1,
    "headings": ["Introduction", "Overview"],
    "text": "UPDATED: This is the updated introduction with new content about machine learning fundamentals.",
    "vector": [0.12, 0.22, 0.32, 0.42, 0.52, 0.62, 0.72, 0.82, 0.92, 1.02]
  }'


echo -e "\n\n=== UPDATE: Replace All Chunks in a Document ==="
curl -X PUT http://localhost:8000/api/documents/doc1.pdf \
  -H "Content-Type: application/json" \
  -d '[
    {
      "id": "doc1.pdf:0",
      "document": "doc1.pdf",
      "page": 1,
      "headings": ["Introduction"],
      "text": "REPLACED: New introduction for updated document.",
      "vector": [0.11, 0.21, 0.31, 0.41, 0.51, 0.61, 0.71, 0.81, 0.91, 1.01]
    },
    {
      "id": "doc1.pdf:1",
      "document": "doc1.pdf",
      "page": 2,
      "headings": ["Section 1"],
      "text": "REPLACED: New content for section 1.",
      "vector": [0.12, 0.22, 0.32, 0.42, 0.52, 0.62, 0.72, 0.82, 0.92, 1.02]
    }
  ]'


# ============================================================================
# 4. DELETE OPERATIONS
# ============================================================================

echo -e "\n\n=== DELETE: Delete Single Chunk ==="
curl -X DELETE http://localhost:8000/api/chunks/doc1.pdf:3


echo -e "\n\n=== DELETE: Delete All Chunks in a Document ==="
curl -X DELETE http://localhost:8000/api/documents/doc2.pdf


echo -e "\n\n=== DELETE: Clear Entire Database (Caution!) ==="
curl -X DELETE http://localhost:8000/api/all


# ============================================================================
# VERIFICATION - Run After Each Operation
# ============================================================================

echo -e "\n\n=== VERIFY: Get Updated Statistics ==="
curl -X GET http://localhost:8000/api/stats


# ============================================================================
# QUICK TEST SEQUENCE
# ============================================================================
# Run this sequence to test the entire flow:
#
# 1. Create chunks:
#    curl -X POST http://localhost:8000/api/bulk-chunks ...
#
# 2. Verify creation:
#    curl -X GET http://localhost:8000/api/stats
#
# 3. Search:
#    curl -X POST http://localhost:8000/api/search ...
#
# 4. Update:
#    curl -X PUT http://localhost:8000/api/chunks/{id} ...
#
# 5. Verify update:
#    curl -X GET http://localhost:8000/api/chunks/{id}
#
# 6. Delete:
#    curl -X DELETE http://localhost:8000/api/chunks/{id}
#
# 7. Verify deletion:
#    curl -X GET http://localhost:8000/api/stats
#
# ============================================================================
