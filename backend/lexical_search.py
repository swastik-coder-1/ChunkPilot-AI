import re
import math
from collections import Counter


STOP_WORDS = {
    "a", "an", "the", "is", "are", "of",
    "to", "for", "in", "what", "how",
    "can", "do", "does", "under"
}


def tokenize(text):

    tokens = re.findall(
        r"[a-z0-9]+(?:-[a-z0-9]+)*",
        text.lower()
    )

    return [
        token for token in tokens
        if token not in STOP_WORDS
    ]


def bm25_rank(query, documents, top_k=20):

    if not documents:
        return []

    query_tokens = set(tokenize(query))

    tokenized_docs = {
        doc_id: tokenize(text)
        for doc_id, text in documents.items()
    }

    frequencies = {
        doc_id: Counter(tokens)
        for doc_id, tokens in tokenized_docs.items()
    }

    total_docs = len(documents)

    average_length = sum(
        len(tokens)
        for tokens in tokenized_docs.values()
    ) / total_docs

    if average_length == 0:
        return []

    k1 = 1.5
    b = 0.75

    idf = {}

    for token in query_tokens:

        df = sum(
            token in counts
            for counts in frequencies.values()
        )

        idf[token] = math.log(
            1 + (total_docs - df + 0.5) / (df + 0.5)
        )

    scores = []

    for doc_id, counts in frequencies.items():

        score = 0.0
        doc_length = len(tokenized_docs[doc_id])

        for token in query_tokens:

            tf = counts[token]

            if tf == 0:
                continue

            denominator = tf + k1 * (
                1 - b + b * doc_length / average_length
            )

            score += idf[token] * (
                tf * (k1 + 1) / denominator
            )

        if score > 0:
            scores.append((doc_id, score))

    scores.sort(key=lambda item: item[1], reverse=True)

    return scores[:top_k]

def contains_identifier(query):

    pattern = r"\b[A-Za-z]{1,8}-\d{1,8}\b"

    return bool(re.search(pattern, query))