from functools import lru_cache
from sentence_transformers import CrossEncoder
from .config import RERANKER_MODEL, RERANKER_DEVICE


@lru_cache(maxsize=1)
def get_reranker() -> CrossEncoder:
    return CrossEncoder(RERANKER_MODEL, device=RERANKER_DEVICE)


def rerank(question: str, candidates: list[dict], top_k: int) -> list[dict]:
    """Score (question, chunk) pairs with a cross-encoder and keep the best top_k.

    The original vector similarity is preserved as `vector_score`; `score` becomes
    the cross-encoder relevance score.
    """
    if not candidates:
        return []

    model = get_reranker()
    scores = model.predict(
        [(question, c["text"]) for c in candidates],
        batch_size=16,
        show_progress_bar=False,
    )

    ranked = []
    for candidate, score in zip(candidates, scores):
        ranked.append({**candidate, "vector_score": candidate["score"], "score": float(score)})
    ranked.sort(key=lambda c: c["score"], reverse=True)
    return ranked[:top_k]
