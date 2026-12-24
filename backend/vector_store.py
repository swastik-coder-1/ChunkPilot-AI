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



def search_chunks(query, top_k=3, max_distance=0.80):

    if collection.count() == 0:
        return []

    # Convert question into an embedding
    query_embedding = model.encode([query]).tolist()

    results = collection.query(
        query_embeddings=query_embedding,       
        n_results=min(top_k, collection.count())
    )
    print("Retrieved distances:", results["distances"][0])

    matches = []

    for i in range(len(results["ids"][0])):

        distance = results["distances"][0][i]

        # Ignore chunks that are not sufficiently similar
        if distance > max_distance:
            continue

        matches.append({
            "text": results["documents"][0][i],
            "metadata": results["metadatas"][0][i],
            "distance": distance
        })

    return matches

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




