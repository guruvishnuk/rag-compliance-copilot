
from app.retrieval.semantic_search import (
    search_chunks,
    keyword_search
)


def hybrid_search(db, query: str, top_k: int = 5, document_id: int | None = None):

    semantic_results = search_chunks(
        db,
        query,
        top_k=10,
        document_id=document_id
    )

    keyword_results = keyword_search(
        db,
        query,
        top_k=10,
        document_id=document_id
    )

    print("Semantic results:", len(semantic_results))
    print("Keyword results:", len(keyword_results))

    rrf_scores = {}
    chunk_details = {}

    k = 60

    # Process semantic search rankings
    for rank, result in enumerate(semantic_results, start=1):

        chunk_id = result["chunk_id"]

        score = 1 / (k + rank)

        rrf_scores[chunk_id] = score

        chunk_details[chunk_id] = result

    # Process keyword search rankings
    for rank, result in enumerate(keyword_results, start=1):

        chunk_id = result["chunk_id"]

        score = 1 / (k + rank)

        rrf_scores[chunk_id] = (
            rrf_scores.get(chunk_id, 0) + score
        )

        chunk_details[chunk_id] = result

    # Sort chunks by combined score
    ranked_chunks = sorted(
        rrf_scores.items(),
        key=lambda item: item[1],
        reverse=True
    )

    final_results = []

    for chunk_id, score in ranked_chunks[:top_k]:

        result = chunk_details[chunk_id].copy()

        result["rrf_score"] = round(score, 6)

        final_results.append(result)

    return final_results
