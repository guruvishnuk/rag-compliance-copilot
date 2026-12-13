from app.database.connection import SessionLocal
from app.models.document import Document  # noqa: F401
from app.models.document_chunk import DocumentChunk
from app.embeddings.embedding_service import generate_embeddings

db = SessionLocal()
try:
    chunks = (
        db.query(DocumentChunk)
        .filter(DocumentChunk.embedding.is_(None))
        .order_by(DocumentChunk.id)
        .all()
    )

    if not chunks:
        print("No chunks need embeddings")
    else:
        texts = [chunk.content for chunk in chunks]
        embeddings = generate_embeddings(texts)

        for chunk, embedding in zip(chunks, embeddings):
            chunk.embedding = embedding

        db.commit()
        print("Embeddings generated and saved successfully!")
        print("Total chunks processed:", len(chunks))
finally:
    db.close()
