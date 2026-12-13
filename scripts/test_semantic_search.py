from app.database.connection import SessionLocal
from app.retrieval.semantic_search import search_chunks

db = SessionLocal()
try:
    query = input("Enter your question: ")
    results = search_chunks(
        db,
        query,
        top_k=3,
    )

    print("\nSEARCH RESULTS")
    print("=" * 50)
    if not results:
        print("No results found")
    for index, result in enumerate(results, start=1):
        print(f"\nResult {index}")
        print("Document:", result["document"])
        print("Chunk:", result["chunk_index"])
        print("Similarity:", result["similarity"])
        print("Content:")
        print(result["content"][:500])
        print("-" * 50)
finally:
    db.close()
