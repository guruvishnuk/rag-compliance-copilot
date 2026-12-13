import hashlib
from pathlib import Path
from app.database.connection import SessionLocal
from app.models.document import Document

BASE_DIR = Path(__file__).resolve().parents[1]
UPLOAD_DIR = BASE_DIR / "data" / "raw"


def calculate_hash(file_path):
    sha256 = hashlib.sha256()
    with open(file_path, "rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            sha256.update(chunk)
    return sha256.hexdigest()


db = SessionLocal()
try:
    documents = db.query(Document).all()
    for document in documents:
        file_path = UPLOAD_DIR / document.stored_filename
        if not file_path.exists():
            print(f"File missing: {document.filename}")
            continue

        document.file_hash = calculate_hash(file_path)
        print(f"Hash generated: {document.filename}")

    db.commit()
    print("File hash backfill completed!")
except Exception:
    db.rollback()
    raise
finally:
    db.close()
