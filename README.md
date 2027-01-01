# ChunkPilot AI

An enterprise knowledge assistant powered by Retrieval-Augmented Generation (RAG), designed to transform internal PDF documents into a searchable and interactive knowledge base.

## Features

- PDF ingestion with Tesseract OCR fallback
- Token-based overlapping chunking
- Page-aware document indexing
- Semantic vector search
- BM25 keyword search
- Hybrid retrieval using Reciprocal Rank Fusion
- Adaptive retrieval strategy
- Cross-encoder reranking
- Gemini-powered grounded answer generation
- Clickable PDF source citations
- JWT-based authentication
- User-specific document isolation
- Role-based access control
- Administrator user management dashboard
- Persistent question history
- Docker Compose deployment

## Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React, Vite |
| Backend | FastAPI, Python |
| Database | PostgreSQL, SQLAlchemy |
| Vector Database | ChromaDB |
| Embeddings | all-MiniLM-L6-v2 |
| Reranking | MS MARCO MiniLM Cross-Encoder |
| Keyword Search | BM25 |
| LLM | Google Gemini |
| PDF Processing | PyMuPDF |
| OCR | Tesseract |
| Authentication | JWT, Argon2 |
| Containerization | Docker, Docker Compose |
| Web Server | Nginx |

## System Architecture

```mermaid
flowchart TD
    A[React Frontend] --> B[Nginx]
    B --> C[FastAPI Backend]

    C --> D[JWT Authentication and RBAC]
    C --> E[Document Processing]

    E --> F[PDF Extraction and OCR]
    F --> G[Page-Aware Token Chunking]
    G --> H[Sentence Transformer Embeddings]
    H --> I[ChromaDB]

    C --> J[Retrieval Pipeline]
    J --> I
    J --> K[BM25 Keyword Search]
    J --> L[Cross-Encoder Reranking]

    J --> M[Gemini API]
    M --> N[Grounded Answer with Sources]
    N --> A

    C --> O[(PostgreSQL)]
```

## Retrieval Evaluation

The retrieval pipeline was evaluated using a synthetic
30-question benchmark containing direct policy references
and semantic paraphrases.

| Strategy | Hit@1 | Hit@3 | MRR@6 |
|---|---:|---:|---:|
| Semantic | 83.33% | 100% | 0.9111 |
| Hybrid | 90.00% | 100% | 0.9500 |
| Adaptive | 93.33% | 100% | 0.9667 |
| Reranked | 96.67% | 100% | 0.9833 |

The latest semantic benchmark achieved an average retrieval
latency of approximately 18.24 ms.

The hybrid, adaptive and reranked metrics are from earlier
development benchmarks.

These results measure retrieval performance on a small
synthetic dataset, not general answer accuracy.

## Getting Started

### Prerequisites

- Docker Desktop or Docker Engine with Compose
- Google Gemini API key
- Internet access for initial dependency and model downloads

### Clone the repository

```bash
git clone https://github.com/swastik-coder-1/ChunkPilot-AI.git
cd ChunkPilot-AI
```

### Environment configuration

Copy `.env.docker.example` to `.env.docker`.

Configure:

- POSTGRES_PASSWORD
- GEMINI_API_KEY
- JWT_SECRET_KEY

Use a strong, randomly generated JWT secret.

### Start the application

```bash
docker compose --env-file .env.docker up --build -d
```

### Access the application

- Frontend: http://localhost:5174
- Swagger API: http://localhost:8001/docs

Register a new account, upload a PDF document and start
asking questions through the AI Assistant.

### Stop the application

```bash
docker compose --env-file .env.docker down
```

Persistent Docker volumes retain application data.

## Security

- Password hashing with Argon2
- JWT-based authentication
- Backend-enforced role-based authorization
- Per-user document and search isolation
- Authenticated PDF viewing
- Environment-based secret management

## Limitations

- Retrieval evaluation uses a small synthetic benchmark.
- LLM output may still contain inaccuracies.
- Gemini API availability and quotas affect answer generation.
- Local embedding and reranking performance depends on hardware.
- Comprehensive security and production load testing remain
  future work.
- Sensitive company documents should not be submitted through
  an unapproved external AI service.

## Future Improvements

- Larger independent evaluation datasets
- Scalable lexical indexing
- Background document processing
- Automated integration and security testing
- Production cloud deployment

## Author

Swastik

B.Tech Computer Science and Engineering

GitHub: https://github.com/swastik-coder-1