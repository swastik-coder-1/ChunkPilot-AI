
from pathlib import Path

from database import SessionLocal
from models import Document


BASE_DIR = Path(__file__).parent

old_documents = [
    {
        "document_id": "2d5ef901-f446-4a5f-b896-9812a87af29e",
        "filename": "CSE3003_Computer_Networks_Detailed_10_Mark_Study_Guide.pdf",
        "file_hash": "87625aa98130d064487777f3d7f53bc0c75d1c5e26df2d3678af04ac2c2252ca",
        "chunks": 28
    },
    {
        "document_id": "f7f1bf4f-e440-4bc6-9fd1-84d2e4cdb01c",
        "filename": "file-sample_150kB.pdf",
        "file_hash": "38c9792d725c45dd431699e6a3b0f0f8e17c63c9ac7331387ee30dcc6e42a511",
        "chunks": 3
    }
]

db = SessionLocal()

try:
    for item in old_documents:

        file_path = BASE_DIR / "uploads" / f"{item['document_id']}.pdf"

        if not file_path.exists():
            print("PDF not found:", item["filename"])
            continue

        existing = db.query(Document).filter_by(
            document_id=item["document_id"]
        ).first()

        if existing:
            print("Already migrated:", item["filename"])
            continue

        new_document = Document(
            document_id=item["document_id"],
            filename=item["filename"],
            file_hash=item["file_hash"],
            file_path=str(file_path),
            total_chunks=item["chunks"]
        )

        db.add(new_document)

    db.commit()
    print("Document migration completed!")

except Exception as error:
    db.rollback()
    print("Migration failed:", error)

finally:
    db.close()
