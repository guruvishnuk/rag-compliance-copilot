
import hashlib
import shutil
import uuid
from pathlib import Path

from fastapi import UploadFile, HTTPException

UPLOAD_DIR = Path("data/raw")

ALLOWED_EXTENSIONS = {".pdf", ".docx"}


def calculate_file_hash(file):
    sha256 = hashlib.sha256()
    file.seek(0)
    for chunk in iter(lambda: file.read(1024 * 1024), b""):
        sha256.update(chunk)
    file.seek(0)
    return sha256.hexdigest()


def save_document(file: UploadFile):

    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename is required")

    original_filename = Path(file.filename).name
    file_extension = Path(original_filename).suffix.lower()

    if file_extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Only PDF and DOCX files are allowed"
        )

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    stored_filename = f"{uuid.uuid4().hex}{file_extension}"
    file_path = UPLOAD_DIR / stored_filename

    with file_path.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    return {
        "filename": original_filename,
        "stored_filename": stored_filename,
        "file_type": file_extension.replace(".", ""),
        "file_path": str(file_path)
    }
