from app.database.connection import SessionLocal
from app.retrieval.semantic_search import keyword_search


db = SessionLocal()

try:

    query = input("Enter your question: ")

    results = keyword_search(
        db,
        query,
        top_k=3
    )

    print("\nKEYWORD SEARCH RESULTS")
    print("=" * 50)

    if not results:
        print("No matching chunks found")

    for index, result in enumerate(results, start=1):

        print(f"\nResult {index}")
        print("Document:", result["document"])
        print("Chunk:", result["chunk_index"])
        print("Keyword score:", result["keyword_score"])
        print("Content:")
        print(result["content"][:500])
        print("-" * 50)

finally:
    db.close()