# ChunkPilot AI — Enterprise Knowledge Assistant

ChunkPilot AI is an AI-powered enterprise knowledge assistant that allows users to upload PDF documents and ask questions about their contents using Retrieval-Augmented Generation (RAG).

It retrieves relevant information from uploaded documents and uses Google Gemini to generate context-aware answers with source references.

## Features

- **PDF Management:** Upload, view, and delete PDF documents.
- **Document Processing:** Extract text and split documents into overlapping chunks.
- **OCR Support:** Extract text from image-based PDF content using Tesseract OCR.
- **Selective OCR:** Process pages based on image coverage to reduce unnecessary OCR operations.
- **Semantic Search:** Retrieve relevant document content using vector embeddings.
- **AI-Powered Answers:** Generate answers using Google Gemini.
- **Source References:** Display source documents and associated chunks.
- **Question History:** Store and review previous questions and answers.
- **Dashboard:** Monitor uploaded documents, processed chunks, and questions.
- **Duplicate Detection:** Prevent duplicate PDF uploads using SHA-256 hashing.
- **Responsive Interface:** Support desktop, tablet, and mobile layouts.

## Technology Stack

### Frontend
- React
- Vite
- JavaScript
- CSS3
- Axios
- React Router
- React Markdown
- KaTeX

### Backend
- Python 3.12
- FastAPI
- SQLAlchemy
- PyMuPDF
- Tesseract OCR
- PostgreSQL

### AI and Data
- Google Gemini API
- Sentence Transformers (`all-MiniLM-L6-v2`)
- ChromaDB

*LangChain integration is planned for future development.*

## Architecture

1. Users upload PDF documents through the React frontend.
2. FastAPI validates the uploaded files.
3. PyMuPDF extracts native PDF text.
4. Pages containing substantial image content are selectively processed using Tesseract OCR.
5. Extracted text is divided into overlapping chunks.
6. Sentence Transformers generate vector embeddings.
7. ChromaDB stores document chunks and their embeddings.
8. PostgreSQL stores document metadata and question history.
9. When a user asks a question, relevant chunks are retrieved through semantic search.
10. Gemini generates an answer using the retrieved document context.
11. The frontend displays the answer and its source references.

## Project Structure

```text
Enterprise Knowledge AI Assistant/
│
├── backend/
│   ├── main.py
│   ├── database.py
│   ├── models.py
│   ├── vector_store.py
│   ├── gemini_service.py
│   ├── init_db.py
│   ├── requirements.txt
│   └── .env.example
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── services/
│   │   └── styles/
│   ├── package.json
│   └── vite.config.js
│
├── .gitignore
└── README.md
```

## Getting Started

### Prerequisites

Install the following software:

- Python 3.12
- Node.js and npm
- PostgreSQL
- Tesseract OCR
- Google Gemini API key

### Tesseract OCR Installation

Tesseract is an external application and is not installed through `requirements.txt`.

For Windows:

1. Install Tesseract OCR using the UB Mannheim Windows installer.
2. Make sure the English language data (`eng.traineddata`) is installed.
3. The application automatically checks Windows PATH and the default installation location:

```text
C:\Program Files\Tesseract-OCR\tesseract.exe
```

If Tesseract is installed in a different location, configure its executable path in `backend/main.py`.

### 1. Clone the Repository

```cmd
git clone YOUR_REPOSITORY_URL
cd "Enterprise Knowledge AI Assistant"
```

### 2. Backend Setup

```cmd
cd backend

python -m venv venv

venv\Scripts\activate

pip install -r requirements.txt
```

Create a `.env` file inside the backend directory using `.env.example` as a template.

Add your Gemini API key and PostgreSQL credentials.

### 3. Database Setup

Create a PostgreSQL database named:

```text
enterprise_knowledge_db
```

Initialize the database tables:

```cmd
python init_db.py
```

### 4. Start the Backend

```cmd
uvicorn main:app --reload
```

Backend API:

http://127.0.0.1:8000

Interactive API documentation:

http://127.0.0.1:8000/docs

### 5. Frontend Setup

Open another terminal:

```cmd
cd frontend

npm install

npm run dev
```

Open the local URL displayed by Vite, usually:

http://localhost:5173

## Current Limitations

- OCR currently uses the English language data.
- OCR processing depends on the quality and readability of scanned documents.
- Answers depend on the quality and relevance of retrieved document chunks.
- The application currently uses a locally configured PostgreSQL database.
- User authentication and multi-tenant access control are not yet implemented.

## Future Improvements

- Improve retrieval accuracy and ranking.
- Support additional OCR languages.
- Implement user authentication and role-based access control.
- Add document-level access permissions.
- Integrate LangChain into the existing RAG pipeline.
- Deploy the application to a cloud platform.
- Add automated testing and monitoring.

---

**ChunkPilot AI — Making enterprise knowledge easier to access.**