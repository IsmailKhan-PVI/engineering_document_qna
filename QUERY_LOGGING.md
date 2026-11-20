# Query Logging & Analytics

This document describes the query logging and analytics features of the Engineering Document RAG application.

## Overview

Query logging automatically captures information about every user question (`/ask` endpoint), enabling post-hoc analysis of question types, patterns, and system performance. All queries are persisted to a SQLite database (`data/query_logs.db`) for later analysis.

## Configuration

### Enable/Disable Logging

Query logging is **enabled by default**. To disable it, set the environment variable:

```bash
QUERY_LOGGING_ENABLED=false
```

The database file location is configured in `app/config.py` as `QUERY_LOG_DB = DATA_DIR / "query_logs.db"`.

## Logged Data

Each query is logged with the following fields:

| Field | Type | Description |
|-------|------|-------------|
| `id` | INTEGER | Auto-incrementing primary key |
| `timestamp` | TEXT | ISO 8601 UTC timestamp when the query was processed |
| `query` | TEXT | The user's question/query text |
| `document` | TEXT | The filename of the PDF currently being searched (nullable) |
| `top_k` | INTEGER | Number of top results requested by the user (nullable) |
| `num_sources_retrieved` | INTEGER | Number of sources actually returned to the user |
| `answer_length` | INTEGER | Character length of the generated answer |
| `success` | BOOLEAN | Whether the query was processed successfully (1 = true, 0 = false) |
| `error_message` | TEXT | Error message if the query failed (nullable) |
| `response_time_ms` | REAL | Time taken to process the query in milliseconds |

## Analytics Endpoints

The application provides four REST API endpoints for accessing logged query data:

### 1. Summary Statistics

**Endpoint:** `GET /analytics/summary`

Returns aggregated statistics about all logged queries.

**Response Example:**
```json
{
  "total_queries": 42,
  "successful_queries": 40,
  "failed_queries": 2,
  "unique_documents": 3,
  "unique_queries": 35,
  "avg_response_time_ms": 2345.67
}
```

**Usage:**
```bash
curl http://localhost:8000/analytics/summary
```

### 2. Recent Queries

**Endpoint:** `GET /analytics/recent-queries?limit=10`

Returns the most recent logged queries.

**Parameters:**
- `limit` (integer, optional, default=10, max=100): Number of queries to return

**Response Example:**
```json
{
  "queries": [
    {
      "id": 42,
      "timestamp": "2026-11-20T14:31:55.512",
      "query": "What is the architecture of this system?",
      "document": "architecture.pdf",
      "top_k": 5,
      "num_sources_retrieved": 5,
      "answer_length": 523,
      "success": 1,
      "error_message": null,
      "response_time_ms": 2345.67
    },
    ...
  ]
}
```

**Usage:**
```bash
curl "http://localhost:8000/analytics/recent-queries?limit=20"
```

### 3. Document-Specific Queries

**Endpoint:** `GET /analytics/document-queries?document=<filename>`

Returns all queries for a specific document, ordered by most recent first.

**Parameters:**
- `document` (string, required): The document filename to filter by

**Response Example:**
```json
{
  "document": "architecture.pdf",
  "queries": [
    {
      "id": 42,
      "timestamp": "2026-11-20T14:31:55.512",
      "query": "What is the architecture of this system?",
      "document": "architecture.pdf",
      "top_k": 5,
      "num_sources_retrieved": 5,
      "answer_length": 523,
      "success": 1,
      "error_message": null,
      "response_time_ms": 2345.67
    },
    ...
  ]
}
```

**Usage:**
```bash
curl "http://localhost:8000/analytics/document-queries?document=architecture.pdf"
```

### 4. Export Queries to JSON

**Endpoint:** `POST /analytics/export?output_filename=query_logs.json`

Exports all logged queries to a JSON file for external analysis.

**Parameters:**
- `output_filename` (string, optional, default="query_logs.json"): Name of the output file (saved in `data/` directory)

**Response Example:**
```json
{
  "message": "Queries exported to data/query_logs.json",
  "file": "C:\\Users\\IsmailKhan\\work\\Dailywork\\261006\\engineering_rag_fastapi\\data\\query_logs.json"
}
```

**Usage:**
```bash
curl -X POST "http://localhost:8000/analytics/export?output_filename=my_queries.json"
```

## Database Access

For advanced analysis, you can query the SQLite database directly:

```python
import sqlite3

# Connect to the database
conn = sqlite3.connect('data/query_logs.db')
cursor = conn.cursor()

# Example: Find the slowest queries
cursor.execute("""
    SELECT timestamp, query, response_time_ms 
    FROM user_queries 
    ORDER BY response_time_ms DESC 
    LIMIT 10
""")

for row in cursor.fetchall():
    print(row)

conn.close()
```

## Analysis Use Cases

### 1. Question Type Analysis
```sql
-- Group queries by similarity/patterns
SELECT query, COUNT(*) as frequency 
FROM user_queries 
WHERE success = 1 
GROUP BY query 
ORDER BY frequency DESC 
LIMIT 20;
```

### 2. Performance Analysis
```sql
-- Identify slow queries
SELECT timestamp, query, response_time_ms 
FROM user_queries 
WHERE success = 1 
ORDER BY response_time_ms DESC 
LIMIT 10;
```

### 3. Document Popularity
```sql
-- See which documents are most frequently queried
SELECT document, COUNT(*) as query_count, AVG(response_time_ms) as avg_response_time 
FROM user_queries 
WHERE document IS NOT NULL 
GROUP BY document 
ORDER BY query_count DESC;
```

### 4. Failure Analysis
```sql
-- Find common error patterns
SELECT error_message, COUNT(*) as frequency 
FROM user_queries 
WHERE success = 0 
GROUP BY error_message 
ORDER BY frequency DESC;
```

### 5. Answer Quality Metrics
```sql
-- Analyze answer generation statistics
SELECT 
    COUNT(*) as total_queries,
    AVG(answer_length) as avg_answer_length,
    MIN(answer_length) as min_answer_length,
    MAX(answer_length) as max_answer_length,
    AVG(num_sources_retrieved) as avg_sources
FROM user_queries 
WHERE success = 1;
```

## Integration with Pandas/Analysis Tools

Export queries and analyze with Python:

```python
import json
import pandas as pd

# Export queries via API
import requests
requests.post("http://localhost:8000/analytics/export?output_filename=queries.json")

# Load and analyze
with open('data/queries.json') as f:
    queries = json.load(f)

df = pd.DataFrame(queries)

# Example: Response time statistics
print(df[df['success'] == 1]['response_time_ms'].describe())

# Example: Question complexity (by answer length)
df['answer_complexity'] = pd.cut(df['answer_length'], bins=[0, 200, 500, 1000, float('inf')], 
                                  labels=['brief', 'moderate', 'detailed', 'comprehensive'])
print(df['answer_complexity'].value_counts())
```

## Notes

- All timestamps are in UTC (ISO 8601 format)
- Failed queries still log the error message and response time for debugging
- The `num_sources_retrieved` field tracks actual returned sources; this may differ from the requested `top_k` due to reranking or insufficient matching chunks
- Response times include end-to-end latency: search + reranking + LLM inference
- The database is created automatically on first request if it doesn't exist
- Query logging has negligible performance impact as it's fire-and-forget in the request flow

## Troubleshooting

### Queries not being logged
1. Verify `QUERY_LOGGING_ENABLED=true` is set
2. Check that `data/` directory exists and is writable
3. Review application logs for SQLite errors

### Analytics endpoints returning 503
This means query logging is disabled. Set `QUERY_LOGGING_ENABLED=true` in your environment.

### Export file location
By default, exported files are saved to the `data/` directory. You can verify the exact path in the API response.
