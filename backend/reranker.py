from functools import lru_cache
from sentence_transformers import CrossEncoder


@lru_cache(maxsize=1)
def get_reranker():

    return CrossEncoder(
        "cross-encoder/ms-marco-MiniLM-L6-v2",
        device="cpu",
        max_length=512
    )


def rerank_chunks(query, results, top_k=6):

    if not results:
        return []

    model = get_reranker()

    pairs = [
        (query, result["text"])
        for result in results
    ]

    scores = model.predict(
        pairs,
        batch_size=8,
        show_progress_bar=False
    )

    reranked = [
        {
            **result,
            "rerank_score": float(score)
        }
        for result, score in zip(results, scores)
    ]

    reranked.sort(
        key=lambda item: item["rerank_score"],
        reverse=True
    )

    return reranked[:top_k]