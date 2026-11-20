# Query Logging Quick Start Guide

## Enable Query Logging

Query logging is **enabled by default**. No additional setup required!

```bash
# Just start the application normally
uvicorn app.main:app --reload
```

To disable query logging:
```bash
QUERY_LOGGING_ENABLED=false uvicorn app.main:app --reload
```

## Quick API Examples

### 1. Get Overall Statistics
```bash
curl http://localhost:8000/analytics/summary
```

Output:
```json
{
  "total_queries": 42,
  "successful_queries": 40,
  "failed_queries": 2,
  "unique_documents": 3,
  "unique_queries": 35,
  "avg_response_time_ms": 1823.49
}
```

### 2. View Recent Queries
```bash
# Get last 10 queries
curl http://localhost:8000/analytics/recent-queries

# Get last 25 queries
curl "http://localhost:8000/analytics/recent-queries?limit=25"
```

### 3. Filter by Document
```bash
curl "http://localhost:8000/analytics/document-queries?document=architecture.pdf"
```

### 4. Export for Analysis
```bash
curl -X POST http://localhost:8000/analytics/export
```

## Common SQL Queries

### Most Common Questions
```sql
SELECT query, COUNT(*) as count
FROM user_queries
WHERE success = 1
GROUP BY query
ORDER BY count DESC
LIMIT 10;
```

### Slowest Queries
```sql
SELECT timestamp, query, response_time_ms
FROM user_queries
WHERE success = 1
ORDER BY response_time_ms DESC
LIMIT 10;
```

### Failure Analysis
```sql
SELECT error_message, COUNT(*) as count
FROM user_queries
WHERE success = 0
GROUP BY error_message
ORDER BY count DESC;
```

### Document Statistics
```sql
SELECT 
    document,
    COUNT(*) as total_queries,
    COUNT(CASE WHEN success = 1 THEN 1 END) as successful,
    AVG(response_time_ms) as avg_response_time
FROM user_queries
WHERE document IS NOT NULL
GROUP BY document
ORDER BY total_queries DESC;
```

## Python Analysis Example

```python
import sqlite3
import pandas as pd

# Connect to database
conn = sqlite3.connect('data/query_logs.db')

# Load data into DataFrame
df = pd.read_sql_query("SELECT * FROM user_queries", conn)

# Basic statistics
print(f"Total queries: {len(df)}")
print(f"Success rate: {(df['success'].sum() / len(df) * 100):.1f}%")
print(f"Avg response time: {df['response_time_ms'].mean():.2f}ms")

# Question types by answer length
df['answer_complexity'] = pd.cut(
    df['answer_length'], 
    bins=[0, 200, 500, 1000, float('inf')],
    labels=['brief', 'moderate', 'detailed', 'comprehensive']
)
print("\nAnswer Complexity Distribution:")
print(df['answer_complexity'].value_counts())

# Most queried documents
print("\nTop Documents:")
print(df[df['document'].notna()]['document'].value_counts().head())
```

## Database Location

Queries are stored in: `data/query_logs.db`

You can query it directly:
```bash
# SQLite CLI
sqlite3 data/query_logs.db

# Then run any SQL queries
sqlite> SELECT * FROM user_queries LIMIT 5;
```

## What Gets Logged?

Each query automatically captures:
- **Timestamp** (UTC, ISO 8601 format)
- **Query text** (the user's question)
- **Document** (which PDF was searched)
- **Top_k** (how many results requested)
- **Num sources** (how many were returned)
- **Answer length** (characters in response)
- **Success** (1 or 0)
- **Error message** (if failed)
- **Response time** (milliseconds)

## Use Cases

### Finding Popular Topics
```sql
SELECT query, COUNT(*) as popularity
FROM user_queries
WHERE success = 1
GROUP BY query
HAVING popularity > 2
ORDER BY popularity DESC;
```

### Performance Bottleneck Analysis
```sql
SELECT 
    document,
    AVG(response_time_ms) as avg_time,
    MAX(response_time_ms) as max_time,
    COUNT(*) as queries
FROM user_queries
GROUP BY document
ORDER BY avg_time DESC;
```

### Answer Generation Patterns
```sql
SELECT 
    COUNT(*) as total,
    AVG(answer_length) as avg_length,
    MIN(answer_length) as min_length,
    MAX(answer_length) as max_length
FROM user_queries
WHERE success = 1;
```

## Troubleshooting

**Q: Queries aren't being logged**
- Check `QUERY_LOGGING_ENABLED=true`
- Verify `data/` directory is writable
- Check application logs for errors

**Q: Where's the database?**
- Location: `data/query_logs.db`
- Created automatically on first query

**Q: How do I export all queries?**
```bash
curl -X POST http://localhost:8000/analytics/export
# Creates: data/query_logs.json
```

**Q: Can I disable logging?**
```bash
QUERY_LOGGING_ENABLED=false
```

## Performance Impact

- **Negligible**: < 1ms per query
- **Database size**: ~1KB per query
- **No effect on response times**

## For More Information

See: [QUERY_LOGGING.md](./QUERY_LOGGING.md)
