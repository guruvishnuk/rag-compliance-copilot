from pathlib import Path
from app.database.connection import SessionLocal
from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.ingestion.text_extractor import extract_text
from app.ingestion.chunker import split_text
from app.services.chunk_service import save_chunks

db = SessionLocal()
try:
    document = db.query(Document).order_by(Document.id.desc()).first()
    if not document:
        print("No document found in database")
    else:
        if document.stored_filename:
            file_path = Path("data/raw") / document.stored_filename
        else:
            files = list(Path("data/raw").glob(f"*.{document.file_type}"))
            if not files:
                print("Document file not found")
                raise SystemExit
            file_path = files[0]
            document.stored_filename = file_path.name
            db.commit()

        extracted_text = extract_text(str(file_path))
        chunks = split_text(extracted_text, chunk_size=1000, overlap=200)
        saved_count = save_chunks(db, document.id, chunks)

        print("Document:", document.filename)
        print("Document ID:", document.id)
        print("Total chunks generated:", len(chunks))
        print("Total chunks saved:", saved_count)
finally:
    db.close()
