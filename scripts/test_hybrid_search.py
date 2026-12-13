
from app.database.connection import SessionLocal
from app.retrieval.hybrid_search import hybrid_search


db = SessionLocal()

try:

    query = input("Enter your question: ")

    results = hybrid_search(
        db,
        query,
        top_k=5
    )

    print("\nHYBRID SEARCH RESULTS")
    print("=" * 60)

    if not results:
        print("No relevant chunks found")

    for index, result in enumerate(results, start=1):

        print(f"\nResult {index}")
        print("Document:", result["document"])
        print("Chunk:", result["chunk_index"])
        print("RRF Score:", result["rrf_score"])
        print("Content:")
        print(result["content"][:500])

        print("-" * 60)

finally:
    db.close()
