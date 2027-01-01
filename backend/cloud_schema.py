"""Create the additional cloud storage tables after the ORM tables exist."""
import os
from sqlalchemy import text
from database import engine, Base
from models import Document, QuestionHistory, User

def initialize_cloud_schema():
    if not os.getenv("DATABASE_URL"):
        raise RuntimeError("Set the cloud DATABASE_URL before initializing cloud tables")
    Base.metadata.create_all(bind=engine)
    with engine.begin() as conn:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS cloud_document_files (
                document_id VARCHAR PRIMARY KEY
                    REFERENCES documents(document_id) ON DELETE CASCADE,
                pdf_data BYTEA NOT NULL
            )
        """))
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS cloud_document_chunks (
                document_id VARCHAR NOT NULL
                    REFERENCES documents(document_id) ON DELETE CASCADE,
                chunk_index INTEGER NOT NULL CHECK (chunk_index > 0),
                page_number INTEGER NOT NULL CHECK (page_number > 0),
                content TEXT NOT NULL,
                embedding VECTOR(768) NOT NULL,
                PRIMARY KEY (document_id, chunk_index)
            )
        """))
    print("Cloud PDF and vector tables ready.")

if __name__ == "__main__":
    initialize_cloud_schema()
