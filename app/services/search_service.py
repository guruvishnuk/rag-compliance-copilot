from sqlalchemy.orm import Session
from app.retrieval.hybrid_search import hybrid_search
from app.retrieval.reranker_service import rerank_chunks


def search_documents(
    db: Session,
    query: str,
    top_k: int = 5,
    document_id: int | None = None,
    min_score: float | None = None,
):
    candidates = hybrid_search(
        db,
        query,
        top_k=max(top_k * 2, 10),
        document_id=document_id,
    )
    return rerank_chunks(query, candidates, top_k=top_k, min_score=min_score)
