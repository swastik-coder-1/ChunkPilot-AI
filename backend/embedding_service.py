"""Cloud Gemini text embeddings with a fixed vector dimension."""
import os
import math
from pathlib import Path
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv(Path(__file__).with_name(".env"))

EMBEDDING_MODEL = "gemini-embedding-001"
EMBEDDING_DIMENSION = 768


def generate_embeddings(texts, task_type="RETRIEVAL_DOCUMENT"):
    if not texts:
        return []
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY is missing")
    client = genai.Client(api_key=api_key)
    embeddings = []
    try:
        for start in range(0, len(texts), 16):
            batch = texts[start:start + 16]
            response = client.models.embed_content(
                model=EMBEDDING_MODEL,
                contents=batch,
                config=types.EmbedContentConfig(
                    task_type=task_type,
                    output_dimensionality=EMBEDDING_DIMENSION
                )
            )
            if len(response.embeddings or []) != len(batch):
                raise ValueError("Unexpected number of embeddings")
            for embedding in response.embeddings:
                values = embedding.values
                if values is None or len(values) != EMBEDDING_DIMENSION:
                    raise ValueError("Unexpected embedding dimension")
                magnitude = math.sqrt(sum(value * value for value in values))
                if not math.isfinite(magnitude) or magnitude == 0:
                    raise ValueError("Invalid embedding")
                embeddings.append([value / magnitude for value in values])
    finally:
        client.close()
    return embeddings


def generate_query_embedding(query):
    return generate_embeddings([query], task_type="RETRIEVAL_QUERY")[0]
