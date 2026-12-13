from sqlalchemy.orm import Session
from app.models.document_chunk import DocumentChunk


def save_chunks(db: Session, document_id: int, chunks: list):
    db.query(DocumentChunk).filter(
        DocumentChunk.document_id == document_id
    ).delete()

    chunk_records = []
    for index, item in enumerate(chunks, start=1):
        if isinstance(item, dict):
            content = item["content"]
            page_number = item.get("page_number")
        else:
            content = item
            page_number = None

        chunk = DocumentChunk(
            document_id=document_id,
            chunk_index=index,
            content=content,
            page_number=page_number,
        )
        chunk_records.append(chunk)

    db.add_all(chunk_records)
    db.commit()
    return len(chunk_records)
