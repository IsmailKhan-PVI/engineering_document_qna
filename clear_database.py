"""Wipe the RAG index: LanceDB chunks + hash manifest (and optionally uploaded PDFs).

Usage (stop uvicorn first):
    python clear_database.py              # asks for confirmation, keeps PDFs
    python clear_database.py --delete-pdfs
    python clear_database.py --yes        # skip the prompt
"""
import argparse
import json
import sys
from pathlib import Path

import lancedb

BASE = Path(__file__).resolve().parent
DATA_DIR = BASE / "data"
LANCEDB_DIR = DATA_DIR / "lancedb"
UPLOAD_DIR = DATA_DIR / "uploads"
MANIFEST = DATA_DIR / "document_index.json"
TABLE_NAME = "document_chunks"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--delete-pdfs", action="store_true", help="also delete data/uploads/*.pdf")
    parser.add_argument("--yes", action="store_true", help="skip confirmation")
    args = parser.parse_args()

    db = lancedb.connect(str(LANCEDB_DIR))
    exists = TABLE_NAME in db.table_names()
    rows = db.open_table(TABLE_NAME).count_rows() if exists else 0
    pdfs = list(UPLOAD_DIR.glob("*.pdf")) if args.delete_pdfs else []

    print(f"Chunks to delete : {rows}")
    print(f"Manifest         : {MANIFEST} ({'exists' if MANIFEST.exists() else 'missing'})")
    print(f"PDFs to delete   : {len(pdfs)}" if args.delete_pdfs else "PDFs            : kept")

    if not args.yes and input("Type 'yes' to continue: ").strip().lower() != "yes":
        print("Aborted.")
        return 1

    if exists:
        # Dropping the table (not delete-all) also resets the schema for the next upload
        db.drop_table(TABLE_NAME)
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps({}, indent=2), encoding="utf-8")
    for pdf in pdfs:
        pdf.unlink(missing_ok=True)

    print("Done. Restart the app so it forgets the current document.")
    return 0


if __name__ == "__main__":
    sys.exit(main())