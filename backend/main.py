import shutil
from typing import Literal
from pydantic import BaseModel
from gemini_service import generate_answer

from vector_store import (
    model,
    add_chunks,
    search_chunks,
    search_hybrid_chunks,
    search_adaptive_chunks,
    search_reranked_chunks,
    delete_document_chunks
)
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path
import uuid
import pymupdf
import json
import hashlib
from fastapi import Depends
from sqlalchemy.orm import Session

from database import get_db
from models import Document, QuestionHistory
import subprocess

# Locate Tesseract OCR executable
TESSERACT_PATH = shutil.which("tesseract")

if not TESSERACT_PATH:
    default_tesseract = Path(
        r"C:\Program Files\Tesseract-OCR\tesseract.exe"
    )

    if default_tesseract.exists():
        TESSERACT_PATH = str(default_tesseract)

if TESSERACT_PATH:
    print("Tesseract detected:", TESSERACT_PATH)
else:
    print(
        "WARNING: Tesseract is not installed. "
        "Image-based PDF text extraction will be unavailable."
    )
class QuestionRequest(BaseModel):

    question: str

    mode: Literal[
        "semantic",
        "hybrid",
        "adaptive",
        "reranked"
    ] = "adaptive"
app = FastAPI(
    title="Enterprise AI Knowledge Assistant",
    description="AI-powered enterprise document assistant",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = Path(__file__).parent

UPLOAD_DIR = BASE_DIR / "uploads"
TEXT_DIR = BASE_DIR / "extracted_text"

UPLOAD_DIR.mkdir(exist_ok=True)
TEXT_DIR.mkdir(exist_ok=True)

CHUNK_DIR = BASE_DIR / "chunks"

CHUNK_DIR.mkdir(exist_ok=True)

documents = []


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
        pdf = pymupdf.open(
            stream=pdf_content,
            filetype="pdf"
        )

        extracted_pages = []

        for page_number, page in enumerate(pdf, start=1):

            # Extract normal PDF text
            page_text = page.get_text("text")

            # Check whether the page contains images
            images = page.get_images(full=True)

            page_area = page.rect.width * page.rect.height
            image_area = 0

# Calculate the area occupied by images
            for img in images:
                image_rects = page.get_image_rects(img[0])

                for rect in image_rects:
                    image_area += rect.width * rect.height

            image_coverage = (
                image_area / page_area
            ) * 100 if page_area > 0 else 0

# OCR only when images occupy at least 5% of the page
            if images and image_coverage >= 5:
                try:
                    # Render the page as an image
                    pix = page.get_pixmap(dpi=300)

                    # Run Tesseract OCR
                    result = subprocess.run(
                        [
                            TESSERACT_PATH,
                            "stdin",
                            "stdout",
                            "-l",
                            "eng",
                            "--psm",
                            "11"
                        ],
                        input=pix.tobytes("png"),
                        capture_output=True,
                        check=True
                    )

                    ocr_text = result.stdout.decode(
                        "utf-8",
                        errors="replace"
                    )

                    # Keep native text and add OCR text
                    # without duplicating identical lines
                    existing_lines = {
                        line.strip().lower()
                        for line in page_text.splitlines()
                        if line.strip()
                    }

                    new_lines = [
                        line for line in ocr_text.splitlines()
                        if line.strip()
                        and line.strip().lower() not in existing_lines
                    ]

                    if new_lines:
                        page_text += "\n" + "\n".join(new_lines)

                    print(f"OCR processed page {page_number}")

                except Exception as ocr_error:
                    print(
                        f"OCR failed on page {page_number}:",
                        ocr_error
                    )

            extracted_pages.append(page_text)

        pdf.close()

        return extracted_pages

    except Exception as error:
        print("PDF extraction error:", error)

        raise HTTPException(
            status_code=400,
            detail="Could not read this PDF file"
        )

def extract_pdf_text(pdf_content):

    pages = extract_pdf_pages(pdf_content)

    extracted_text = "\n".join(
        f"\n--- Page {page_number} ---\n{page_text}"
        for page_number, page_text in enumerate(pages, start=1)
        if page_text.strip()
    )

    return extracted_text, len(pages)

def create_chunks(text, chunk_size=220, overlap=32):

    tokenizer = model.tokenizer

    # Validate chunk settings
    if not 0 <= overlap < chunk_size:
        raise ValueError("Invalid chunk size or overlap")

    # Convert text into tokens while preserving positions
    encoded = tokenizer(
        text,
        add_special_tokens=False,
        return_offsets_mapping=True,
        truncation=False,
        verbose=False
    )

    offsets = encoded["offset_mapping"]

    chunks = []
    start = 0

    while start < len(offsets):

        end = min(start + chunk_size, len(offsets))

        # Find original character positions
        start_char = offsets[start][0]
        end_char = offsets[end - 1][1]

        # Preserve original text
        chunk_text = text[start_char:end_char].strip()

        if chunk_text:
            chunk = {
                "chunk_index": len(chunks) + 1,
                "text": chunk_text,
                "word_count": len(chunk_text.split()),
                "token_count": end - start
            }

            chunks.append(chunk)

        if end == len(offsets):
            break

        start = end - overlap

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

@app.post("/documents/upload")
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    MAX_FILE_SIZE = 10 * 1024 * 1024

    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed"
        )

    content = await file.read(MAX_FILE_SIZE + 1)

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File size must be below 10 MB"
        )

    if not content.startswith(b"%PDF-"):
        raise HTTPException(
            status_code=400,
            detail="Invalid PDF file"
        )

    # Generate SHA-256 hash
    file_hash = hashlib.sha256(content).hexdigest()

    # Check for duplicate documents
    existing_document = db.query(Document).filter(
        Document.file_hash == file_hash
    ).first()

    if existing_document:
        raise HTTPException(
            status_code=409,
            detail="This PDF has already been uploaded."
        )

    # Extract PDF text
    extracted_text, page_count, document_chunks = prepare_document(content)

    if not document_chunks:
        raise HTTPException(
            status_code=422,
            detail="No extractable text found in this PDF"
        )

    # Generate document ID and file paths
    document_id = str(uuid.uuid4())

    pdf_path = UPLOAD_DIR / f"{document_id}.pdf"
    text_path = TEXT_DIR / f"{document_id}.txt"
    chunk_path = CHUNK_DIR / f"{document_id}.json"

    try:
        # Save original PDF
        pdf_path.write_bytes(content)

        # Save extracted text
        text_path.write_text(
            extracted_text,
            encoding="utf-8"
        )

        

        # Save chunks as JSON
        with chunk_path.open("w", encoding="utf-8") as f:
            json.dump(
                document_chunks,
                f,
                indent=4,
                ensure_ascii=False
            )

        # Generate embeddings and store in ChromaDB
        stored_chunks = add_chunks(
            document_chunks,
            document_id,
            file.filename,
            file_hash
        )

        print("Chunks stored in ChromaDB:", stored_chunks)

        # Save metadata in PostgreSQL
        new_document = Document(
            document_id=document_id,
            filename=file.filename,
            file_hash=file_hash,
            file_path=str(pdf_path),
            total_chunks=stored_chunks
        )

        db.add(new_document)
        db.commit()

    except Exception as error:
        db.rollback()

        # Clean up ChromaDB
        try:
            delete_document_chunks(document_id)
        except Exception as cleanup_error:
            print("ChromaDB cleanup error:", cleanup_error)

        # Clean up generated files
        for path in [pdf_path, text_path, chunk_path]:
            try:
                path.unlink(missing_ok=True)
            except OSError as cleanup_error:
                print("File cleanup error:", cleanup_error)

        print("Document upload error:", error)

        raise HTTPException(
            status_code=500,
            detail="Document upload failed. Temporary data was cleaned up where possible."
        )

    return {
        "id": document_id,
        "document_id": document_id,
        "filename": file.filename,
        "status": "processed",
        "pages": page_count,
        "characters": len(extracted_text),
        "chunks": len(document_chunks),
        "stored_chunks": stored_chunks
    }

def retrieve_chunks(question, mode, top_k=6):

    if mode == "hybrid":

        return search_hybrid_chunks(
            question,
            top_k=top_k
        )

    elif mode == "adaptive":

        return search_adaptive_chunks(
            question,
            top_k=top_k
        )

    elif mode == "reranked":

        return search_reranked_chunks(
            question,
            top_k=top_k
        )

    return search_chunks(
        question,
        top_k=top_k
    )

@app.get("/search")
def search_documents(
    q: str,
    mode: Literal[
        "semantic",
        "hybrid",
        "adaptive",
        "reranked"
    ] = "semantic"
):

    if not q.strip():

        raise HTTPException(
            status_code=400,
            detail="Search query cannot be empty"
        )

    results = retrieve_chunks(q, mode, top_k=6)

    return {
        "query": q,
        "mode": mode,
        "results": results
    }
@app.post("/ask")
def ask_question(
    request: QuestionRequest,
    db: Session = Depends(get_db)
):
    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty"
        )

    # Retrieve relevant document chunks
    results = retrieve_chunks(
    question,
    request.mode,
    top_k=6
    )

    # Handle questions with no relevant results
    if not results:
        answer = "No relevant information found in the uploaded documents."

        history = QuestionHistory(
            question=question,
            answer=answer,
            sources_count=0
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
        sources_count=len(results)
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

@app.get("/questions/count")
def get_question_count(db: Session = Depends(get_db)):

    total_questions = db.query(QuestionHistory).count()

    return {
        "total_questions": total_questions
    }
@app.get("/questions")
def get_question_history(db: Session = Depends(get_db)):

    questions = db.query(QuestionHistory).order_by(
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
@app.get("/documents")
def get_documents(db: Session = Depends(get_db)):

    all_documents = db.query(Document).order_by(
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


@app.delete("/documents/{document_id}")
def delete_document(
    document_id: str,
    db: Session = Depends(get_db)
):
    document = db.query(Document).filter(
        Document.document_id == document_id
    ).first()

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    filename = document.filename

    try:
        # 1. Delete embeddings from ChromaDB
        deleted_chunks = delete_document_chunks(document_id)

        # 2. Delete original PDF
        pdf_path = Path(document.file_path)
        pdf_path.unlink(missing_ok=True)

        # 3. Delete extracted text
        text_path = TEXT_DIR / f"{document_id}.txt"
        text_path.unlink(missing_ok=True)

        # 4. Delete chunk JSON
        chunk_path = CHUNK_DIR / f"{document_id}.json"
        chunk_path.unlink(missing_ok=True)

        # 5. Delete metadata from PostgreSQL
        db.delete(document)
        db.commit()

        return {
            "message": "Document deleted successfully",
            "filename": filename,
            "deleted_chunks": deleted_chunks
        }

    except Exception as error:
        db.rollback()
        print("Document deletion error:", error)

        raise HTTPException(
            status_code=500,
            detail="Could not completely delete the document"
        )
