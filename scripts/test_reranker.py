from app.database.connection import SessionLocal
from app.retrieval.hybrid_search import hybrid_search
from app.retrieval.reranker_service import rerank_chunks

db = SessionLocal()
try:
    query = input("Enter your question: ")

    # First retrieve candidates using hybrid search
    candidates = hybrid_search(
        db,
        query,
        top_k=10,
    )

    print("\nHYBRID SEARCH RESULTS")
    print("=" * 60)
    for index, result in enumerate(candidates, start=1):
        print(f"Rank {index}: Chunk {result['chunk_index']}")

    # Now rerank the retrieved candidates
    results = rerank_chunks(
        query,
        candidates,
        top_k=5,
    )

    print("\nRERANKED RESULTS")
    print("=" * 60)
    for index, result in enumerate(results, start=1):
        print(f"\nResult {index}")
        print("Document:", result["document"])
        print("Chunk:", result["chunk_index"])
        print("RRF Score:", result["rrf_score"])
        print("Reranker Score:", result["reranker_score"])
        print("Content:")
        print(result["content"][:500])
        print("-" * 60)
finally:
    db.close()
