from functools import lru_cache

from sentence_transformers import SentenceTransformer

from app.core.config import settings

# Required by BAAI/bge-small-en-v1.5 for asymmetric query-to-passage retrieval
BGE_QUERY_INSTRUCTION = "Represent this sentence for searching relevant passages: "


@lru_cache(maxsize=1)
def _get_model(model_name: str) -> SentenceTransformer:
    """Load the embedding model once and reuse it across calls."""
    return SentenceTransformer(model_name)


def embed_documents(texts: list[str], batch_size: int = 16) -> list[list[float]]:
    """Embed document chunks in bounded batches with L2-normalized vectors."""
    if not texts:
        return []
    model = _get_model(settings.EMBEDDING_MODEL)
    vectors = model.encode(
        texts,
        batch_size=batch_size,
        normalize_embeddings=True,
        show_progress_bar=False,
    )
    return vectors.tolist()


def embed_query(question: str) -> list[float]:
    """Embed a user question using the BGE query instruction."""
    model = _get_model(settings.EMBEDDING_MODEL)
    vector = model.encode(
        f"{BGE_QUERY_INSTRUCTION}{question.strip()}",
        normalize_embeddings=True,
        show_progress_bar=False,
    )
    return vector.tolist()
