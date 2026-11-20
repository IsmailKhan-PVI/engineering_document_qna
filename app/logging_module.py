"""Query logging module for user query analysis."""

import sqlite3
from pathlib import Path
from datetime import datetime
from typing import Optional
import json
import logging

logger = logging.getLogger(__name__)


class QueryLogger:
    """Log user queries to SQLite for later analysis."""

    def __init__(self, db_path: Path):
        """Initialize the query logger with a database path."""
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self):
        """Initialize the SQLite database with the queries table."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS user_queries (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        timestamp TEXT NOT NULL,
                        query TEXT NOT NULL,
                        document TEXT,
                        top_k INTEGER,
                        num_sources_retrieved INTEGER,
                        answer_length INTEGER,
                        success BOOLEAN,
                        error_message TEXT,
                        response_time_ms REAL
                    )
                """)
                conn.commit()
        except sqlite3.Error as e:
            logger.error(f"Failed to initialize query log database: {e}")
            raise

    def log_query(
        self,
        query: str,
        document: Optional[str] = None,
        top_k: Optional[int] = None,
        num_sources: int = 0,
        answer_length: int = 0,
        success: bool = True,
        error_message: Optional[str] = None,
        response_time_ms: float = 0.0,
    ) -> None:
        """Log a user query to the database.

        Args:
            query: The user's question/query text
            document: The current document being searched
            top_k: Number of top results requested
            num_sources: Number of sources retrieved and returned
            answer_length: Length of the generated answer in characters
            success: Whether the query was processed successfully
            error_message: Error message if the query failed
            response_time_ms: Time taken to process the query in milliseconds
        """
        try:
            timestamp = datetime.utcnow().isoformat()
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO user_queries (
                        timestamp, query, document, top_k, num_sources_retrieved,
                        answer_length, success, error_message, response_time_ms
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    timestamp,
                    query,
                    document,
                    top_k,
                    num_sources,
                    answer_length,
                    success,
                    error_message,
                    response_time_ms,
                ))
                conn.commit()
        except sqlite3.Error as e:
            logger.error(f"Failed to log query: {e}")

    def get_query_summary(self) -> dict:
        """Retrieve summary statistics about logged queries."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute("SELECT COUNT(*) FROM user_queries")
                total_queries = cursor.fetchone()[0]
                
                cursor.execute("SELECT COUNT(*) FROM user_queries WHERE success = 1")
                successful_queries = cursor.fetchone()[0]
                
                cursor.execute("SELECT COUNT(DISTINCT document) FROM user_queries WHERE document IS NOT NULL")
                unique_documents = cursor.fetchone()[0]
                
                cursor.execute("SELECT AVG(response_time_ms) FROM user_queries WHERE success = 1")
                avg_response_time = cursor.fetchone()[0]
                
                cursor.execute("SELECT COUNT(DISTINCT query) FROM user_queries")
                unique_queries = cursor.fetchone()[0]
                
                return {
                    "total_queries": total_queries,
                    "successful_queries": successful_queries,
                    "failed_queries": total_queries - successful_queries,
                    "unique_documents": unique_documents,
                    "unique_queries": unique_queries,
                    "avg_response_time_ms": round(avg_response_time, 2) if avg_response_time else None,
                }
        except sqlite3.Error as e:
            logger.error(f"Failed to retrieve query summary: {e}")
            return {}

    def get_recent_queries(self, limit: int = 10) -> list:
        """Retrieve the most recent logged queries.

        Args:
            limit: Maximum number of queries to return

        Returns:
            List of recent query dictionaries
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT * FROM user_queries
                    ORDER BY id DESC
                    LIMIT ?
                """, (limit,))
                return [dict(row) for row in cursor.fetchall()]
        except sqlite3.Error as e:
            logger.error(f"Failed to retrieve recent queries: {e}")
            return []

    def get_queries_by_document(self, document: str) -> list:
        """Retrieve all queries for a specific document.

        Args:
            document: The document filename

        Returns:
            List of query dictionaries for the document
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT * FROM user_queries
                    WHERE document = ?
                    ORDER BY timestamp DESC
                """, (document,))
                return [dict(row) for row in cursor.fetchall()]
        except sqlite3.Error as e:
            logger.error(f"Failed to retrieve queries for document: {e}")
            return []

    def export_to_json(self, output_path: Path) -> None:
        """Export all logged queries to a JSON file.

        Args:
            output_path: Path where the JSON file will be saved
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM user_queries ORDER BY id DESC")
                queries = [dict(row) for row in cursor.fetchall()]
                
                with open(output_path, "w") as f:
                    json.dump(queries, f, indent=2, default=str)
                
                logger.info(f"Exported {len(queries)} queries to {output_path}")
        except (sqlite3.Error, IOError) as e:
            logger.error(f"Failed to export queries to JSON: {e}")
