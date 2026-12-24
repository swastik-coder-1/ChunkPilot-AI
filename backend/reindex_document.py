import argparse
import json
from pathlib import Path

from database import SessionLocal
from models import Document
from main import prepare_document, TEXT_DIR, CHUNK_DIR
from vector_store import add_chunks, delete_document_chunks

parser = argparse.ArgumentParser(
    description="Reindex a document using the updated RAG pipeline"
)

parser.add_argument(
    "document_id",
    help="ID of the document to reindex"
)

args = parser.parse_args()

document_id = args.document_id

db = SessionLocal()

try:
    document = db.query(Document).filter(
        Document.document_id == document_id
    ).first()

    if not document:
        raise ValueError("Document not found in PostgreSQL")

    pdf_path = Path(document.file_path)
    text_path = TEXT_DIR / f"{document_id}.txt"
    chunk_path = CHUNK_DIR / f"{document_id}.json"

    if not all(path.exists() for path in [pdf_path, text_path, chunk_path]):
        raise FileNotFoundError("Required document files are missing")

    # Keep old data for recovery
    old_text = text_path.read_bytes()
    old_chunks_data = chunk_path.read_bytes()

    old_chunks = json.loads(old_chunks_data.decode("utf-8"))

    filename = document.filename
    file_hash = document.file_hash

    # Extract text with OCR
    extracted_text, page_count, new_chunks = prepare_document(
    pdf_path.read_bytes()
    )

    if not new_chunks:
        raise ValueError("No chunks generated")

    print("New chunks generated:", len(new_chunks))

    try:
        # Remove old vectors
        delete_document_chunks(document_id)

        # Store new vectors
        stored_chunks = add_chunks(
            new_chunks,
            document_id,
            filename,
            file_hash
        )

        if stored_chunks != len(new_chunks):
            raise RuntimeError("Not all chunks were stored")

        # Update extracted text
        text_path.write_text(
            extracted_text,
            encoding="utf-8"
        )

        # Update chunk JSON
        chunk_path.write_text(
            json.dumps(new_chunks, indent=4, ensure_ascii=False),
            encoding="utf-8"
        )

        # Update PostgreSQL metadata
        document.total_chunks = stored_chunks
        db.commit()

        print("\nReindexing successful!")
        print("Document:", filename)
        print("Pages:", page_count)
        print("Chunks:", stored_chunks)

    except Exception:
        db.rollback()

        print("\nReindexing failed. Restoring old data...")

        delete_document_chunks(document_id)

        add_chunks(
            old_chunks,
            document_id,
            filename,
            file_hash
        )

        text_path.write_bytes(old_text)
        chunk_path.write_bytes(old_chunks_data)

        print("Old data restored.")
        raise

finally:
    db.close()
