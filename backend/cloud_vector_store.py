"""PostgreSQL/pgvector retrieval for the serverless demo."""
import json
from sqlalchemy import text
from embedding_service import generate_embeddings, generate_query_embedding
from lexical_search import bm25_rank, contains_identifier

def add_chunks(db, chunks, document_id):
    if not chunks:
        return 0
    vectors = generate_embeddings([chunk["text"] for chunk in chunks])
    db.execute(text("""
        INSERT INTO cloud_document_chunks
            (document_id, chunk_index, page_number, content, embedding)
        VALUES (:document_id, :chunk_index, :page_number, :content,
                CAST(:embedding AS vector))
    """), [
        {
            "document_id": document_id,
            "chunk_index": chunk["chunk_index"],
            "page_number": chunk["page_number"],
            "content": chunk["text"],
            "embedding": json.dumps(vector, allow_nan=False, separators=(",", ":"))
        }
        for chunk, vector in zip(chunks, vectors)
    ])
    return len(chunks)

def _result(row):
    return {
        "text": row["content"],
        "metadata": {
            "document_id": row["document_id"],
            "filename": row["filename"],
            "file_hash": row["file_hash"],
            "chunk_index": row["chunk_index"],
            "page_number": row["page_number"]
        },
        "distance": float(row["distance"]) if row.get("distance") is not None else None
    }

def _key(item):
    meta = item["metadata"]
    return f"{meta['document_id']}_{meta['chunk_index']}"

def _has_chunks(db, owner_id):
    return db.execute(text("""
        SELECT EXISTS (
            SELECT 1 FROM cloud_document_chunks c
            JOIN documents d ON d.document_id = c.document_id
            WHERE d.owner_id = :owner_id
        )
    """), {"owner_id": owner_id}).scalar_one()

def _dense(db, query, owner_id, top_k):
    if not _has_chunks(db, owner_id):
        return []
    embedding = json.dumps(generate_query_embedding(query), allow_nan=False,
                           separators=(",", ":"))
    rows = db.execute(text("""
        SELECT c.document_id, c.chunk_index, c.page_number, c.content,
               d.filename, d.file_hash,
               c.embedding <=> CAST(:embedding AS vector) AS distance
        FROM cloud_document_chunks c
        JOIN documents d ON d.document_id = c.document_id
        WHERE d.owner_id = :owner_id
        ORDER BY distance ASC, c.document_id, c.chunk_index
        LIMIT :top_k
    """), {"embedding": embedding, "owner_id": owner_id,
           "top_k": top_k}).mappings().all()
    # Preliminary cosine distance cutoff. Calibrate on a cloud benchmark later.
    return [_result(row) for row in rows if row["distance"] <= 0.8]

def _hybrid(db, query, owner_id, dense, top_k, candidate_k):
    rows = db.execute(text("""
        SELECT c.document_id, c.chunk_index, c.page_number, c.content,
               d.filename, d.file_hash
        FROM cloud_document_chunks c
        JOIN documents d ON d.document_id = c.document_id
        WHERE d.owner_id = :owner_id
        ORDER BY c.document_id, c.chunk_index
    """), {"owner_id": owner_id}).mappings().all()
    all_items = {_key(item): item for item in map(_result, rows)}
    keyword = bm25_rank(query, {k: v["text"] for k, v in all_items.items()},
                        top_k=candidate_k)
    combined = {}
    for rank, item in enumerate(dense, 1):
        combined[_key(item)] = {**item, "hybrid_score": 1 / (60 + rank)}
    for rank, (key, score) in enumerate(keyword, 1):
        if key not in combined:
            combined[key] = {**all_items[key], "hybrid_score": 0.0}
        combined[key]["hybrid_score"] += 1 / (60 + rank)
        combined[key]["bm25_score"] = score
    return sorted(combined.values(), key=lambda r: r["hybrid_score"],
                  reverse=True)[:top_k]

def retrieve_chunks(db, question, mode, owner_id, top_k=6):
    if mode not in {"semantic", "hybrid", "adaptive"}:
        raise ValueError("Unsupported cloud retrieval mode")
    candidate_k = max(top_k, 20)
    dense = _dense(db, question, owner_id, candidate_k if mode != "semantic" else top_k)
    if mode == "semantic":
        return dense[:top_k]
    # The cloud scores are not comparable with the previous local model.
    # Prefer fusion for identifiers and uncertain dense matches.
    if mode == "adaptive" and not contains_identifier(question):
        if dense and dense[0]["distance"] <= 0.45:
            if len(dense) == 1 or dense[1]["distance"] - dense[0]["distance"] >= 0.08:
                return dense[:top_k]
    return _hybrid(db, question, owner_id, dense, top_k, candidate_k)

def count_chunks(db, document_id):
    return db.execute(text("""
        SELECT COUNT(*) FROM cloud_document_chunks
        WHERE document_id = :document_id
    """), {"document_id": document_id}).scalar_one()
