from pathlib import Path
from sqlalchemy.orm import Session

from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.ingestion.text_extractor import extract_pages
from app.ingestion.chunker import split_pages
from app.embeddings.embedding_service import generate_embeddings


def process_document(
    db: Session,
    document_id: int,
    file_path: str,
):
    document = db.query(Document).filter(
        Document.id == document_id
    ).first()

    if not document:
        raise ValueError("Document not found")

    document.status = "processing"
    db.commit()

    try:
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError("Uploaded document file not found")

        pages = extract_pages(str(path))
        chunks = split_pages(pages, chunk_size=1000, overlap=200)
        texts = [chunk["content"] for chunk in chunks]
        embeddings = generate_embeddings(texts) if texts else []

        db.query(DocumentChunk).filter(
            DocumentChunk.document_id == document_id
        ).delete()

        chunk_records = []
        for index, (chunk, embedding) in enumerate(zip(chunks, embeddings), start=1):
            chunk_records.append(
                DocumentChunk(
                    document_id=document_id,
                    chunk_index=index,
                    page_number=chunk.get("page_number"),
                    content=chunk["content"],
                    embedding=embedding,
                )
            )

        db.add_all(chunk_records)
        document.status = "ready"
        db.commit()
        return len(chunk_records)
    except Exception:
        document.status = "failed"
        db.commit()
        raise
