from pathlib import Path
import hashlib
import json
import lancedb
import pyarrow as pa
from docling.document_converter import DocumentConverter
from docling.chunking import HybridChunker
from .config import LANCEDB_DIR, TABLE_NAME, UPLOAD_DIR, INDEX_MANIFEST
from .embeddings import embed_documents, embed_query


class RAGStore:
    def __init__(self):
        self.db = lancedb.connect(str(LANCEDB_DIR))
        self.converter = DocumentConverter()
        self.chunker = HybridChunker()
        self.table = None
        self.current_document = None
        self.manifest = self._load_manifest()

        if TABLE_NAME in self.db.table_names():
            self.table = self.db.open_table(TABLE_NAME)
            # Tables indexed before highlighting existed lack the boxes column.
            if "boxes" not in self.table.schema.names:
                self.table.add_columns({"boxes": "cast('[]' as string)"})
            # Older tables inferred `page` as a null-typed column (it was always None).
            if pa.types.is_null(self.table.schema.field("page").type):
                self.table.drop_columns(["page"])
                self.table.add_columns({"page": "cast(NULL as bigint)"})

        # Restore the most recently uploaded/indexed PDF.
        indexed_documents = [UPLOAD_DIR / name for name in self.manifest.values()]
        indexed_documents = [p for p in indexed_documents if p.exists()]
        pdfs = indexed_documents or list(UPLOAD_DIR.glob("*.pdf"))
        if pdfs:
            self.current_document = max(pdfs, key=lambda path: path.stat().st_mtime).name

    @staticmethod
    def file_hash(pdf_path: Path) -> str:
        """Return a stable SHA-256 fingerprint for the complete PDF."""
        digest = hashlib.sha256()
        with pdf_path.open("rb") as source:
            for block in iter(lambda: source.read(1024 * 1024), b""):
                digest.update(block)
        return digest.hexdigest()

    @staticmethod
    def _load_manifest() -> dict[str, str]:
        if not INDEX_MANIFEST.exists():
            return {}
        try:
            data = json.loads(INDEX_MANIFEST.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except (OSError, json.JSONDecodeError):
            return {}

    def _save_manifest(self) -> None:
        INDEX_MANIFEST.parent.mkdir(parents=True, exist_ok=True)
        INDEX_MANIFEST.write_text(
            json.dumps(self.manifest, indent=2, sort_keys=True),
            encoding="utf-8",
        )

    def find_existing_document(self, pdf_path: Path) -> str | None:
        """Find an already indexed document with identical PDF content."""
        digest = self.file_hash(pdf_path)

        # Fast path: persistent hash -> indexed filename mapping.
        existing_name = self.manifest.get(digest)
        if existing_name:
            existing_path = UPLOAD_DIR / existing_name
            if existing_path.exists() and self.file_hash(existing_path) == digest:
                return existing_name

        # Migration/fallback for PDFs indexed before the manifest existed.
        # We only inspect files already present in the upload directory.
        for candidate in UPLOAD_DIR.glob("*.pdf"):
            if candidate.resolve() == pdf_path.resolve():
                continue
            if self.file_hash(candidate) == digest:
                # If there is a vector table, the candidate is considered
                # reusable because this application stores all indexed chunks
                # under the candidate filename.
                if self.table is not None:
                    return candidate.name

        return None

    def ingest_pdf(self, pdf_path: Path) -> tuple[int, bool, str]:
        """Index a PDF, or reuse an existing index for an identical PDF.

        Returns: (chunk_count, reused, active_document_name)
        """
        digest = self.file_hash(pdf_path)
        existing_name = self.find_existing_document(pdf_path)
        if existing_name:
            self.manifest[digest] = existing_name
            self._save_manifest()
            self.current_document = existing_name

            # Remove a newly uploaded duplicate under another filename. Keep
            # the original indexed PDF as the canonical active document.
            if pdf_path.name != existing_name and pdf_path.exists():
                pdf_path.unlink()

            chunk_count = self._count_document_chunks(existing_name)
            return chunk_count, True, existing_name

        result = self.converter.convert(str(pdf_path))
        chunks = list(self.chunker.chunk(result.document))

        texts = [self.chunker.contextualize(chunk) for chunk in chunks]
        if not texts:
            raise ValueError("No text chunks were produced from the PDF.")

        vectors = embed_documents(texts)
        pages = result.document.pages
        rows = []
        for i, (chunk, text, vector) in enumerate(zip(chunks, texts, vectors)):
            boxes = self._chunk_boxes(chunk, pages)
            page = boxes[0]["page"] if boxes else None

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
                "boxes": json.dumps(boxes),
                "vector": vector,
            })

        # The most recently uploaded/ingested PDF is the active document.
        self.current_document = pdf_path.name

        # Re-ingesting a genuinely new file with the same filename replaces
        # the old chunks for that filename.
        if self.table is not None:
            try:
                self.table.delete(f"document = {self._sql_string(pdf_path.name)}")
            except Exception:
                pass
            self.table.add(rows)
        else:
            self.table = self.db.create_table(TABLE_NAME, data=rows)

        self.manifest[digest] = pdf_path.name
        self._save_manifest()
        return len(rows), False, pdf_path.name

    @staticmethod
    def _chunk_boxes(chunk, pages) -> list[dict]:
        """Return the chunk's regions as page-relative fractions (0-1, top-left origin)."""
        boxes = []
        try:
            items = chunk.meta.doc_items or []
        except AttributeError:
            return boxes
        for item in items:
            for prov in getattr(item, "prov", None) or []:
                try:
                    size = pages[prov.page_no].size
                    bbox = prov.bbox.to_top_left_origin(size.height)
                    boxes.append({
                        "page": int(prov.page_no),
                        "l": max(0.0, bbox.l / size.width),
                        "t": max(0.0, bbox.t / size.height),
                        "r": min(1.0, bbox.r / size.width),
                        "b": min(1.0, bbox.b / size.height),
                    })
                except (AttributeError, KeyError, TypeError, ZeroDivisionError):
                    continue
        return boxes

    def _count_document_chunks(self, document: str) -> int:
        if self.table is None:
            return 0
        try:
            return int(self.table.count_rows(filter=f"document = {self._sql_string(document)}"))
        except Exception:
            return 0

    def search(self, question: str, top_k: int = 5, document: str | None = None) -> list[dict]:
        if self.table is None:
            return []

        document = document or self.current_document
        if not document:
            return []

        query_vector = embed_query(question)
        # Restrict retrieval to the active document. This prevents answers from
        # accidentally using chunks belonging to older uploaded PDFs.
        result = (
            self.table.search(query_vector, vector_column_name="vector")
            .where(f"document = {self._sql_string(document)}")
            .distance_type("cosine")
            .select(["document", "page", "headings", "text", "boxes"])
            .limit(top_k)
            .to_pandas()
        )

        records = []
        for row in result.to_dict(orient="records"):
            try:
                boxes = json.loads(row.get("boxes") or "[]")
            except (TypeError, json.JSONDecodeError):
                boxes = []
            records.append({
                "document": row["document"],
                "page": int(row["page"]) if row["page"] is not None and row["page"] == row["page"] else None,
                "headings": row["headings"] if row["headings"] is not None else [],
                "text": row["text"],
                "boxes": boxes,
                "score": float(1.0 - row["_distance"]) if "_distance" in row else 0.0,
            })
        return records

    @staticmethod
    def _sql_string(value: str) -> str:
        return "'" + value.replace("'", "''") + "'"
