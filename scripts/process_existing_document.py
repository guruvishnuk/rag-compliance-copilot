from pathlib import Path
from app.database.connection import SessionLocal
from app.models.document import Document
from app.services.document_processing_service import process_document

db = SessionLocal()
try:
    document_id = 2
    document = db.query(Document).filter(
        Document.id == document_id
    ).first()

    if not document:
        print("Document not found")
    else:
        file_path = Path("data/raw") / document.stored_filename
        total_chunks = process_document(
            db,
            document.id,
            str(file_path),
        )
        print("\nDOCUMENT PROCESSING COMPLETED")
        print("Document ID:", document.id)
        print("Filename:", document.filename)
        print("Total chunks:", total_chunks)
        print("Status:", document.status)
finally:
    db.close()
