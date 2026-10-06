from pathlib import Path
import lancedb
from docling.document_converter import DocumentConverter
from docling.chunking import HybridChunker
from .config import LANCEDB_DIR, TABLE_NAME
from .embeddings import embed_documents, embed_query


class RAGStore:
    def __init__(self):
        self.db = lancedb.connect(str(LANCEDB_DIR))
        self.converter = DocumentConverter()
        self.chunker = HybridChunker()
        self.table = None
        if TABLE_NAME in self.db.table_names():
            self.table = self.db.open_table(TABLE_NAME)

    def ingest_pdf(self, pdf_path: Path) -> int:
        result = self.converter.convert(str(pdf_path))
        chunks = list(self.chunker.chunk(result.document))

        texts = [self.chunker.contextualize(chunk) for chunk in chunks]
        if not texts:
            raise ValueError("No text chunks were produced from the PDF.")

        vectors = embed_documents(texts)
        rows = []
        for i, (chunk, text, vector) in enumerate(zip(chunks, texts, vectors)):
            page = None
            try:
                page = chunk.meta.origin.page_no
            except (AttributeError, TypeError):
                pass

            try:
                headings = list(chunk.meta.headings or [])
            except (AttributeError, TypeError):
                headings = []

            rows.append({
                "id": f"{pdf_path.name}:{i}",
                "document": pdf_path.name,
                "page": page,
                "headings": headings,
                "text": text,
                "vector": vector,
            })

        # Re-ingesting the same document replaces its old chunks.
        if self.table is not None:
            try:
                self.table.delete(f"document = {self._sql_string(pdf_path.name)}")
            except Exception:
                pass
            self.table.add(rows)
        else:
            self.table = self.db.create_table(TABLE_NAME, data=rows)

        return len(rows)

    def search(self, question: str, top_k: int = 5) -> list[dict]:
        if self.table is None:
            return []

        query_vector = embed_query(question)
        result = (
            self.table.search(query_vector, vector_column_name="vector")
            .distance_type("cosine")
            .select(["document", "page", "headings", "text"])
            .limit(top_k)
            .to_pandas()
        )

        records = []
        for row in result.to_dict(orient="records"):
            records.append({
                "document": row["document"],
                "page": int(row["page"]) if row["page"] is not None else None,
                "headings": row["headings"] or [],
                "text": row["text"],
                "score": float(1.0 - row["_distance"]) if "_distance" in row else 0.0,
            })
        return records

    @staticmethod
    def _sql_string(value: str) -> str:
        return "'" + value.replace("'", "''") + "'"
