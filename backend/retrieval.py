"""
Milestone 5: better retrieval = hybrid search + reranking.

1. Vector search  (pgvector)      finds chunks that mean the same thing.
2. Keyword search (Postgres FTS)  finds exact terms: form numbers, names.
3. Reciprocal Rank Fusion (RRF)   merges the two ranked lists.
4. Cross-encoder reranker         reads (question, chunk) pairs together and
                                  re-orders the merged candidates by relevance.

Each stage is optional, so eval.py can compare them.
"""

import db_postgres as db
from embeddings import embed_query

RRF_K = 60  # standard RRF constant; larger = flatter weighting of top ranks


def rrf_fuse(ranked_lists, k: int = RRF_K):
    """Merge several ranked lists of chunk dicts (each has 'chunk_id')."""
    scores = {}
    by_id = {}
    for ranked in ranked_lists:
        for rank, chunk in enumerate(ranked, start=1):
            cid = chunk["chunk_id"]
            by_id.setdefault(cid, {}).update(chunk)
            scores[cid] = scores.get(cid, 0.0) + 1.0 / (k + rank)
    fused = []
    for cid, score in sorted(scores.items(), key=lambda kv: kv[1], reverse=True):
        item = dict(by_id[cid])
        item["rrf_score"] = score
        fused.append(item)
    return fused


_reranker = None


def _get_reranker():
    global _reranker
    if _reranker is None:
        # Imported lazily: the model (~80 MB) downloads on first use.
        from fastembed.rerank.cross_encoder import TextCrossEncoder

        _reranker = TextCrossEncoder(model_name="Xenova/ms-marco-MiniLM-L-6-v2")
    return _reranker


def rerank(query: str, chunks, top_k: int):
    if not chunks:
        return []
    scores = list(_get_reranker().rerank(query, [c["text"] for c in chunks]))
    rescored = []
    for chunk, score in zip(chunks, scores):
        item = dict(chunk)
        item["rerank_score"] = float(score)
        rescored.append(item)
    rescored.sort(key=lambda c: c["rerank_score"], reverse=True)
    return rescored[:top_k]


def retrieve(query: str, top_k: int = 4, mode: str = "hybrid_rerank", candidates: int = 20):
    """
    mode:
      "vector"        vector search only (the Milestone 2 behavior)
      "hybrid"        vector + keyword, fused with RRF
      "hybrid_rerank" hybrid, then cross-encoder reranking (default)
    """
    vector_hits = db.search_chunks(embed_query(query), top_k=candidates)
    if mode == "vector":
        return vector_hits[:top_k]

    keyword_hits = db.keyword_search_chunks(query, limit=candidates)
    fused = rrf_fuse([vector_hits, keyword_hits])
    if mode == "hybrid":
        return fused[:top_k]

    # Rerank a small pool: cross-encoders are accurate but slower per chunk.
    return rerank(query, fused[:10], top_k)
