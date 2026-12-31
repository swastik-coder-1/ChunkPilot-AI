from reranker import rerank_chunks
from lexical_search import bm25_rank, contains_identifier
import hashlib
import chromadb
from sentence_transformers import SentenceTransformer
from pathlib import Path

# Persistent database location
BASE_DIR = Path(__file__).parent
DB_DIR = BASE_DIR / "chroma_db"

# Initialize ChromaDB
client = chromadb.PersistentClient(
    path=str(DB_DIR)
)

# Create or access collection
collection = client.get_or_create_collection(
    name="enterprise_documents",
    metadata={"hnsw:space": "cosine"}
)

# Load embedding model once
model = SentenceTransformer("all-MiniLM-L6-v2")



def document_exists(file_hash):
    results = collection.get(
        where={"file_hash": file_hash},
        limit=1
    )

    return len(results["ids"]) > 0


def add_chunks(chunks, document_id, filename,file_hash):

    if not chunks:
        return 0

    texts = [chunk["text"] for chunk in chunks]

    # Convert text into numerical vectors
    embeddings = model.encode(texts).tolist()

    ids = [
        f"{document_id}_{chunk['chunk_index']}"
        for chunk in chunks
    ]

    metadatas = [
    {
        "document_id": document_id,
        "filename": filename,
        "chunk_index": chunk["chunk_index"],
        "file_hash": file_hash,
        **(
            {"page_number": chunk["page_number"]}
            if "page_number" in chunk
            else {}
        )
    }
    for chunk in chunks
]

    # Store everything in ChromaDB
    collection.add(
        ids=ids,
        documents=texts,
        embeddings=embeddings,
        metadatas=metadatas
    )

    return len(chunks)



def search_chunks(
    query,
    top_k=3,
    max_distance=0.80,
    allowed_document_ids=None
):

    if not allowed_document_ids:
        return []

    where_filter = {
        "document_id": {
            "$in": allowed_document_ids
        }
    }

    eligible = collection.get(
        where=where_filter,
        include=["metadatas"]
    )

    if not eligible["ids"]:
        return []

    # Convert question into an embedding
    query_embedding = model.encode([query]).tolist()

    results = collection.query(
        query_embeddings=query_embedding,
        n_results=min(
            top_k,
            len(eligible["ids"])
        ),
        where=where_filter
    )

    print("Retrieved distances:", results["distances"][0])

    matches = []

    for i in range(len(results["ids"][0])):

        distance = results["distances"][0][i]

        # Ignore insufficiently similar chunks
        if distance > max_distance:
            continue

        matches.append({
            "text": results["documents"][0][i],
            "metadata": results["metadatas"][0][i],
            "distance": distance
        })

    return matches

def search_hybrid_chunks(query, top_k=6, candidate_k=20,allowed_document_ids=None):
    if not allowed_document_ids:
        return []
    # 1. Semantic search
    dense_results = search_chunks(
        query,
        top_k=candidate_k,
        allowed_document_ids=allowed_document_ids
    )

    # 2. Load chunks for keyword search
    stored = collection.get(
        where={
            "document_id": {
                "$in": allowed_document_ids
            }
        },
        include=["documents", "metadatas"]
    )

    documents = dict(
        zip(stored["ids"], stored["documents"])
    )

    metadata = dict(
        zip(stored["ids"], stored["metadatas"])
    )

    # 3. BM25 keyword search
    keyword_results = bm25_rank(
        query,
        documents,
        top_k=candidate_k
    )

    # 4. Reciprocal Rank Fusion
    k = 60
    combined = {}

    for rank, result in enumerate(dense_results, start=1):

        meta = result["metadata"]

        chunk_id = (
            f"{meta['document_id']}_{meta['chunk_index']}"
        )

        combined[chunk_id] = {
            **result,
            "hybrid_score": 1 / (k + rank)
        }

    for rank, (chunk_id, score) in enumerate(
        keyword_results, start=1
    ):

        if chunk_id not in combined:

            combined[chunk_id] = {
                "text": documents[chunk_id],
                "metadata": metadata[chunk_id],
                "distance": None,
                "hybrid_score": 0.0
            }

        combined[chunk_id]["hybrid_score"] += (
            1 / (k + rank)
        )

        combined[chunk_id]["bm25_score"] = score

    # 5. Return the highest-ranked combined results
    ranked_results = sorted(
        combined.values(),
        key=lambda item: item["hybrid_score"],
        reverse=True
    )

    return ranked_results[:top_k]

def search_adaptive_chunks(
    query,
    top_k=6,
    allowed_document_ids=None
):

    if contains_identifier(query):

        return search_hybrid_chunks(
            query,
            top_k=top_k,
            allowed_document_ids=allowed_document_ids
        )

    return search_chunks(
        query,
        top_k=top_k,
        allowed_document_ids=allowed_document_ids
    )

def search_reranked_chunks(
    query,
    top_k=6,
    allowed_document_ids=None
):

    results = search_adaptive_chunks(
        query,
        top_k=top_k,
        allowed_document_ids=allowed_document_ids
    )

    return rerank_chunks(
        query,
        results,
        top_k=top_k
    )

def delete_document_chunks(document_id):
    results = collection.get(
        where={"document_id": document_id},
        include=["metadatas"]
    )

    deleted_count = len(results["ids"])

    if deleted_count > 0:
        collection.delete(
            where={"document_id": document_id}
        )

    return deleted_count




