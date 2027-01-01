import os
import re
import uuid
import hashlib
from urllib.parse import quote
from typing import Literal

import pymupdf
from fastapi import FastAPI, UploadFile, File, HTTPException, Depends
from fastapi.responses import Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from gemini_service import generate_answer
from auth import router as auth_router, get_current_user
from admin import router as admin_router
from database import get_db
from models import Document, QuestionHistory, User
from cloud_vector_store import add_chunks, retrieve_chunks, count_chunks

MAX_FILE_SIZE = 3 * 1024 * 1024
MAX_PAGES = 40
MAX_CHUNKS = 120
MAX_DOCUMENTS_PER_USER = 10
MAX_QUESTION_LENGTH = 2000


class QuestionRequest(BaseModel):

    question: str = Field(min_length=1, max_length=MAX_QUESTION_LENGTH)

    mode: Literal[
        "semantic",
        "hybrid",
        "adaptive"
    ] = "adaptive"
app = FastAPI(
    title="Enterprise AI Knowledge Assistant",
    description="AI-powered enterprise document assistant",
    version="1.0.0"
)
app.include_router(auth_router)
app.include_router(admin_router)
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(dict.fromkeys([
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://chunk-pilot-ai.vercel.app",
        *([os.environ["FRONTEND_ORIGIN"].rstrip("/")] if os.getenv("FRONTEND_ORIGIN") else [])
    ])),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def home():
    return {
        "message": "Enterprise AI Assistant Backend Running!"
    }


@app.get("/health")
def health():
    return {"status": "healthy"}


# Extract text from a PDF


def extract_pdf_pages(pdf_content):
    try:
        with pymupdf.open(stream=pdf_content, filetype="pdf") as pdf:
            if pdf.needs_pass:
                raise HTTPException(status_code=400, detail="Password-protected PDFs are unsupported")
            if len(pdf) > MAX_PAGES:
                raise HTTPException(status_code=413, detail=f"PDF cannot exceed {MAX_PAGES} pages")
            return [page.get_text("text") for page in pdf]
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=400, detail="Could not read this PDF file")


def extract_pdf_text(pdf_content):
    pages = extract_pdf_pages(pdf_content)
    return "\n".join(
        f"\n--- Page {number} ---\n{page}"
        for number, page in enumerate(pages, 1) if page.strip()
    ), len(pages)


def create_chunks(text, chunk_size=1000, overlap=150):
    """Character windows with whitespace-aware boundaries; no local tokenizer."""
    if not 0 <= overlap < chunk_size:
        raise ValueError("Invalid chunk size or overlap")
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        if end < len(text):
            # Prefer a whitespace boundary in the final quarter of a window.
            breaks = list(re.finditer(r"\s", text[start + chunk_size * 3 // 4:end]))
            if breaks:
                end = start + chunk_size * 3 // 4 + breaks[-1].end()
        chunk_text = text[start:end].strip()
        if chunk_text:
            chunks.append({
                "chunk_index": len(chunks) + 1,
                "text": chunk_text,
                "word_count": len(chunk_text.split())
            })
        if end == len(text):
            break
        start = max(start + 1, end - overlap)
    return chunks


def create_page_chunks(pages):

    all_chunks = []

    for page_number, page_text in enumerate(pages, start=1):

        # Skip empty pages
        if not page_text.strip():
            continue

        page_chunks = create_chunks(page_text)

        for chunk in page_chunks:

            chunk["page_number"] = page_number

            # Maintain unique chunk numbers across the PDF
            chunk["chunk_index"] = len(all_chunks) + 1

            all_chunks.append(chunk)

    return all_chunks

def prepare_document(pdf_content):

    pages = extract_pdf_pages(pdf_content)

    extracted_text = "\n".join(
        f"\n--- Page {page_number} ---\n{page_text}"
        for page_number, page_text in enumerate(pages, start=1)
        if page_text.strip()
    )

    document_chunks = create_page_chunks(pages)

    return extracted_text, len(pages), document_chunks

@app.post("/documents/upload", dependencies=[Depends(get_current_user)])
def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")

    content = file.file.read(MAX_FILE_SIZE + 1)
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="PDF size must be at most 3 MB")
    if not content.startswith(b"%PDF-"):
        raise HTTPException(status_code=400, detail="Invalid PDF file")

    file_hash = hashlib.sha256(content).hexdigest()
    # Serialize uploads for the same account to protect the document quota.
    db.query(User).filter(User.id == current_user.id).with_for_update().one()
    existing_document = db.query(Document).filter(
        Document.file_hash == file_hash, Document.owner_id == current_user.id
    ).first()
    if existing_document:
        raise HTTPException(status_code=409, detail="This PDF has already been uploaded.")
    if db.query(Document).filter(Document.owner_id == current_user.id).count() >= MAX_DOCUMENTS_PER_USER:
        raise HTTPException(status_code=429, detail="Cloud demo document limit reached (10 per account)")

    extracted_text, page_count, document_chunks = prepare_document(content)
    if not document_chunks:
        raise HTTPException(status_code=422, detail="No extractable text. Cloud demo requires a text-based PDF.")
    if len(document_chunks) > MAX_CHUNKS:
        raise HTTPException(status_code=413, detail="Too much extracted text for the cloud demo")

    document_id = str(uuid.uuid4())
    filename = file.filename.replace("\\", "/").split("/")[-1][:255]

    try:
        document = Document(
            document_id=document_id,
            filename=filename,
            file_hash=file_hash,
            file_path=f"postgresql:{document_id}",
            total_chunks=len(document_chunks),
            owner_id=current_user.id
        )
        db.add(document)
        db.flush()
        db.execute(text("""
            INSERT INTO cloud_document_files (document_id, pdf_data)
            VALUES (:document_id, :pdf_data)
        """), {"document_id": document_id, "pdf_data": content})
        stored_chunks = add_chunks(db, document_chunks, document_id)
        document.total_chunks = stored_chunks
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Duplicate document or document storage conflict")
    except Exception as error:
        db.rollback()
        print("Cloud document upload failed:", type(error).__name__)
        raise HTTPException(status_code=502, detail="Document processing failed. Please check backend logs and Gemini quota.")

    return {
        "id": document_id,
        "document_id": document_id,
        "filename": filename,
        "status": "processed",
        "pages": page_count,
        "characters": len(extracted_text),
        "chunks": len(document_chunks),
        "stored_chunks": stored_chunks
    }


@app.get("/search", dependencies=[Depends(get_current_user)])
def search_documents(
    q: str,
    mode: Literal[
        "semantic",
        "hybrid",
        "adaptive"
    ] = "semantic",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    if not q.strip():

        raise HTTPException(
            status_code=400,
            detail="Search query cannot be empty"
        )

    if len(q) > MAX_QUESTION_LENGTH:
        raise HTTPException(status_code=400, detail="Search query is too long")

    try:
        results = retrieve_chunks(db, q, mode, current_user.id, top_k=6)
    except Exception as error:
        print("Cloud search failed:", type(error).__name__)
        raise HTTPException(status_code=502, detail="Search unavailable. Please try again later.")

    return {
        "query": q,
        "mode": mode,
        "results": results
    }
@app.post("/ask", dependencies=[Depends(get_current_user)])
def ask_question(
    request: QuestionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty"
        )

    try:
        results = retrieve_chunks(db, question, request.mode, current_user.id, top_k=6)
    except Exception as error:
        print("Cloud search failed:", type(error).__name__)
        raise HTTPException(status_code=502, detail="Search unavailable. Please try again later.")

    # Handle questions with no relevant results
    if not results:
        answer = "No relevant information found in the uploaded documents."

        history = QuestionHistory(
            question=question,
            answer=answer,
            sources_count=0,
            owner_id=current_user.id
        )

        try:
            db.add(history)
            db.commit()
        except Exception as error:
            db.rollback()
            print("Question history error:", error)

            raise HTTPException(
                status_code=500,
                detail="Could not save question history."
            )

        return {
            "question": question,
            "answer": answer,
            "mode": request.mode,
            "sources": []
        }

    # Prepare context for Gemini
    context = "\n\n".join([
        f"""
        Source: {item['metadata']['filename']}
        PDF Page: {item['metadata'].get('page_number', 'Unknown')}
        Chunk: {item['metadata']['chunk_index']}

        Content:
        {item['text']}
        """
        for item in results
    ])

    try:
        # Generate answer using Gemini
        answer = generate_answer(question, context)

    except ValueError as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )

    except Exception as error:
        print("Gemini error:", error)

        raise HTTPException(
            status_code=502,
            detail="Gemini could not generate an answer."
        )

    # Save successful question history
    history = QuestionHistory(
        question=question,
        answer=answer,
        sources_count=len(results),
        owner_id=current_user.id
    )

    try:
        db.add(history)
        db.commit()

    except Exception as error:
        db.rollback()
        print("Question history error:", error)

        raise HTTPException(
            status_code=500,
            detail="Could not save question history."
        )

    return {
        "question": question,
        "answer": answer,
        "mode": request.mode,
        "sources": [
            {
                "document_id": item["metadata"]["document_id"],
                "filename": item["metadata"]["filename"],
                "page_number": item["metadata"].get("page_number"),
                "chunk_index": item["metadata"]["chunk_index"]
            }
            for item in results
        ]
    }

@app.get("/questions/count", dependencies=[Depends(get_current_user)])
def get_question_count(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    total_questions = db.query(QuestionHistory).filter(
        QuestionHistory.owner_id == current_user.id
    ).count()

    return {
        "total_questions": total_questions
    }
@app.get("/questions", dependencies=[Depends(get_current_user)])   
def get_question_history(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    questions = db.query(QuestionHistory).filter(
        QuestionHistory.owner_id == current_user.id
    ).order_by(
        QuestionHistory.created_at.desc()
    ).all()

    return [
        {
            "id": item.id,
            "question": item.question,
            "answer": item.answer,
            "sources_count": item.sources_count,
            "created_at": item.created_at
        }
        for item in questions
    ]
@app.get("/documents", dependencies=[Depends(get_current_user)])
def get_documents(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    all_documents = db.query(Document).filter(
        Document.owner_id == current_user.id
    ).order_by(
        Document.uploaded_at.desc()
    ).all()

    return [
        {
            "document_id": doc.document_id,
            "filename": doc.filename,
            "chunks": doc.total_chunks,
            "uploaded_at": doc.uploaded_at
        }
        for doc in all_documents
    ]

@app.delete("/documents/{document_id}", dependencies=[Depends(get_current_user)])
def delete_document(
    document_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    document = db.query(Document).filter(
        Document.document_id == document_id,
        Document.owner_id == current_user.id
    ).first()

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    filename = document.filename

    try:
        deleted_chunks = count_chunks(db, document_id)
        # Database foreign keys cascade to PDF bytes and vector chunks.
        db.delete(document)
        db.commit()

        return {
            "message": "Document deleted successfully",
            "filename": filename,
            "deleted_chunks": deleted_chunks
        }
    except Exception as error:
        db.rollback()
        print("Document deletion error:", type(error).__name__)
        raise HTTPException(status_code=500, detail="Could not delete this document")


@app.get("/documents/{document_id}/view")
def view_document(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    document = db.query(Document).filter(
        Document.document_id == str(document_id),
        Document.owner_id == current_user.id
    ).first()

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    pdf_data = db.execute(text("""
        SELECT pdf_data FROM cloud_document_files WHERE document_id = :document_id
    """), {"document_id": str(document_id)}).scalar_one_or_none()
    if pdf_data is None:
        raise HTTPException(status_code=404, detail="Document PDF not found")

    return Response(
        content=bytes(pdf_data),
        media_type="application/pdf",
        headers={
            "Content-Disposition": "inline; filename*=UTF-8''" + quote(document.filename, safe=""),
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff"
        }
    )
