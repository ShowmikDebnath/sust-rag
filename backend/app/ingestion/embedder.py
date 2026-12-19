"""
Turns text into vectors using the local embedding model.
The model is loaded on first use (it takes a while) and then reused.
"""
from functools import lru_cache

from sentence_transformers import SentenceTransformer

from app.core.config import settings


@lru_cache(maxsize=1)
def _model() -> SentenceTransformer:
    """Load the model once and keep it in memory."""
    return SentenceTransformer(settings.embedding_model)


def embed_passages(texts: list[str]) -> list[list[float]]:
    """Embed document chunks. normalize=True makes dot product = cosine."""
    vectors = _model().encode(texts, normalize_embeddings=True)
    return vectors.tolist()


def embed_query(text: str) -> list[float]:
    """Embed one search question. bge-m3 needs no special prefix."""
    return embed_passages([text])[0]





