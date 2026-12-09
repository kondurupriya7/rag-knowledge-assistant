"""
Milestone 2: turn text into embeddings (vectors) with a local model.

Uses fastembed (ONNX, no PyTorch) so it is free, runs offline after the
first model download (~130 MB, cached on disk), and is light enough to
deploy later. Everything else in the app calls only embed_texts() and
embed_query(), so swapping in Amazon Bedrock or Voyage AI later means
changing this one file.

IMPORTANT: vectors from different models can't be compared. If you change
MODEL_NAME, update EMBEDDING_DIM and re-embed every stored chunk.
"""

from functools import lru_cache

from fastembed import TextEmbedding

MODEL_NAME = "BAAI/bge-small-en-v1.5"
EMBEDDING_DIM = 384


@lru_cache(maxsize=1)
def _model() -> TextEmbedding:
    # Loaded once per process; first call downloads the model.
    return TextEmbedding(model_name=MODEL_NAME)


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Embed document chunks."""
    return [vec.tolist() for vec in _model().embed(texts)]


def embed_query(query: str) -> list[float]:
    """Embed a search question (bge models use a special query prefix)."""
    return next(iter(_model().query_embed(query))).tolist()
