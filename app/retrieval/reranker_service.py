import os
from sentence_transformers import CrossEncoder

MODEL_NAME = "BAAI/bge-reranker-base"
MIN_RERANKER_SCORE = float(os.getenv("MIN_RERANKER_SCORE", "0.001"))

reranker = CrossEncoder(
    MODEL_NAME,
    max_length=512,
)


def rerank_chunks(
    query: str,
    chunks: list,
    top_k: int = 5,
    min_score: float | None = None,
):
    if not chunks:
        return []

    pairs = [
        (query, chunk["content"])
        for chunk in chunks
    ]

    scores = reranker.predict(pairs)

    ranked_results = []
    for chunk, score in zip(chunks, scores):
        raw_score = float(score)
        if min_score is not None and raw_score < min_score:
            continue
        result = chunk.copy()
        result["reranker_score"] = round(raw_score, 6)
        ranked_results.append(result)

    ranked_results.sort(
        key=lambda item: item["reranker_score"],
        reverse=True,
    )

    return ranked_results[:top_k]
