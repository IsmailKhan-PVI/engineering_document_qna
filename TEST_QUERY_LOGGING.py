#!/usr/bin/env python
"""Quick test script to demonstrate query logging functionality."""

import sys
import json
from pathlib import Path
from datetime import datetime, timedelta

# Add the app directory to the path
sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.logging_module import QueryLogger
from app.config import QUERY_LOG_DB


def test_query_logging():
    """Test the QueryLogger with sample data."""
    
    print("=" * 60)
    print("Query Logging Module Test")
    print("=" * 60)
    
    # Initialize the logger
    logger = QueryLogger(QUERY_LOG_DB)
    print(f"\n[OK] QueryLogger initialized at: {QUERY_LOG_DB}")
    
    # Insert some sample queries
    sample_queries = [
        {
            "query": "What is the architecture of this system?",
            "document": "architecture.pdf",
            "top_k": 5,
            "num_sources": 5,
            "answer_length": 523,
            "success": True,
            "response_time_ms": 2345.67,
        },
        {
            "query": "How does the RAG pipeline work?",
            "document": "architecture.pdf",
            "top_k": 5,
            "num_sources": 4,
            "answer_length": 678,
            "success": True,
            "response_time_ms": 1890.23,
        },
        {
            "query": "What embedding model is used?",
            "document": "technical.pdf",
            "top_k": 3,
            "num_sources": 3,
            "answer_length": 245,
            "success": True,
            "response_time_ms": 1234.56,
        },
        {
            "query": "Invalid query with no document",
            "document": None,
            "top_k": 5,
            "num_sources": 0,
            "answer_length": 0,
            "success": False,
            "error_message": "No current PDF. Upload a PDF first.",
            "response_time_ms": 125.34,
        },
    ]
    
    print("\n[INFO] Inserting sample queries...")
    for i, sample in enumerate(sample_queries, 1):
        logger.log_query(**sample)
        print(f"   {i}. Logged: '{sample['query'][:50]}...'")
    
    # Test summary retrieval
    print("\n[INFO] Query Summary Statistics:")
    print("-" * 60)
    summary = logger.get_query_summary()
    for key, value in summary.items():
        formatted_key = key.replace("_", " ").title()
        print(f"   {formatted_key}: {value}")
    
    # Test recent queries
    print("\n[INFO] Recent Queries (Last 2):")
    print("-" * 60)
    recent = logger.get_recent_queries(limit=2)
    for i, q in enumerate(recent, 1):
        print(f"\n   Query {i}:")
        print(f"      Text: {q['query']}")
        print(f"      Document: {q['document']}")
        success_str = "Yes" if q['success'] else "No"
        print(f"      Success: {success_str}")
        if q['error_message']:
            print(f"      Error: {q['error_message']}")
        print(f"      Response Time: {q['response_time_ms']:.2f}ms")
        print(f"      Timestamp: {q['timestamp']}")
    
    # Test document-specific queries
    print("\n[INFO] Queries for 'architecture.pdf':")
    print("-" * 60)
    doc_queries = logger.get_queries_by_document("architecture.pdf")
    print(f"   Total: {len(doc_queries)}")
    for i, q in enumerate(doc_queries, 1):
        print(f"   {i}. {q['query'][:55]}... ({q['response_time_ms']:.2f}ms)")
    
    # Export to JSON
    export_path = Path(__file__).resolve().parent / "sample_query_logs.json"
    print(f"\n[INFO] Exporting queries to JSON:")
    print(f"   {export_path}")
    logger.export_to_json(export_path)
    
    # Read and display the exported file
    with open(export_path) as f:
        exported_data = json.load(f)
    print(f"   [OK] Exported {len(exported_data)} queries")
    
    print("\n" + "=" * 60)
    print("[OK] All tests completed successfully!")
    print("=" * 60)
    
    # Print API examples
    print("\n[INFO] Analytics API Endpoints:")
    print("-" * 60)
    print("   GET  /analytics/summary")
    print("   GET  /analytics/recent-queries?limit=10")
    print("   GET  /analytics/document-queries?document=<filename>")
    print("   POST /analytics/export?output_filename=queries.json")
    print("\n[INFO] For detailed documentation, see: QUERY_LOGGING.md")


if __name__ == "__main__":
    test_query_logging()
