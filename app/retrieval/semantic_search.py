from app.models.document_chunk import DocumentChunk
from app.models.document import Document
from app.embeddings.embedding_service import generate_query_embedding


def search_chunks(db, query: str, top_k: int = 5, document_id: int | None = None):
    query_embedding = generate_query_embedding(query)

    distance_col = DocumentChunk.embedding.cosine_distance(query_embedding).label("distance")

    base_query = (
        db.query(
            DocumentChunk,
            Document.filename,
            distance_col,
        )
        .join(
            Document,
            Document.id == DocumentChunk.document_id,
        )
    )

    if document_id is not None:
        base_query = base_query.filter(DocumentChunk.document_id == document_id)

    results = (
        base_query
        .order_by(distance_col)
        .limit(top_k)
        .all()
    )

    search_results = []
    for chunk, filename, distance in results:
        search_results.append({
            "document": filename,
            "chunk_id": chunk.id,
            "chunk_index": chunk.chunk_index,
            "page_number": chunk.page_number,
            "content": chunk.content,
            "similarity": round(1 - float(distance), 4),
        })

    return search_results

import re
from sqlalchemy import func


def keyword_search(db, query: str, top_k: int = 5, document_id: int | None = None):

    search_vector = func.to_tsvector(
        "english",
        DocumentChunk.content
    )

    stop_words = {
        "which", "what", "where", "when", "who",
        "does", "do", "is", "are", "the", "a",
        "an", "and", "or", "of", "to", "for",
        "in", "on", "with", "candidate", "know"
    }

    terms = re.findall(r"[a-zA-Z0-9]+", query.lower())
    terms = [
        term for term in terms
        if term not in stop_words
    ]

    if not terms:
        return []

    tsquery_text = " | ".join(terms)

    search_query = func.to_tsquery(
        "english",
        tsquery_text
    )

    base_query = (
        db.query(
            DocumentChunk,
            Document.filename,
            func.ts_rank(
                search_vector,
                search_query
            ).label("rank")
        )
        .join(
            Document,
            Document.id == DocumentChunk.document_id
        )
        .filter(
            search_vector.op("@@")(search_query)
        )
    )

    if document_id is not None:
        base_query = base_query.filter(DocumentChunk.document_id == document_id)

    results = (
        base_query
        .order_by(
            func.ts_rank(
                search_vector,
                search_query
            ).desc()
        )
        .limit(top_k)
        .all()
    )

    return [
        {
            "document": filename,
            "chunk_id": chunk.id,
            "chunk_index": chunk.chunk_index,
            "page_number": chunk.page_number,
            "content": chunk.content,
            "keyword_score": round(float(rank), 4)
        }
        for chunk, filename, rank in results
    ]
