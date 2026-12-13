from pathlib import Path
from app.database.connection import SessionLocal
from app.models.document import Document
from app.services.document_processing_service import process_document

BASE_DIR = Path(__file__).resolve().parents[1]
UPLOAD_DIR = BASE_DIR / "data" / "raw"

db = SessionLocal()
try:
    document_id = 1
    document = db.query(Document).filter(
        Document.id == document_id
    ).first()

    if not document:
        raise ValueError("Document not found")

    file_path = UPLOAD_DIR / document.stored_filename

    total_chunks = process_document(
        db=db,
        document_id=document_id,
        file_path=str(file_path),
    )

    print("Document processed successfully!")
    print("Document ID:", document_id)
    print("Total chunks:", total_chunks)
finally:
    db.close()
