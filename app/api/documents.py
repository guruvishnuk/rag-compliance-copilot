from datetime import datetime
from pathlib import Path
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.connection import SessionLocal
from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.services.document_service import save_document, calculate_file_hash
from app.services.document_processing_service import process_document

router = APIRouter(
    prefix="/documents",
    tags=["Documents"],
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/upload")
def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    file_hash = calculate_file_hash(file.file)

    existing_document = db.query(Document).filter(
        Document.file_hash == file_hash
    ).first()

    if existing_document:
        raise HTTPException(
            status_code=409,
            detail=f"Duplicate document. Already uploaded as document ID {existing_document.id}",
        )

    file_data = save_document(file)

    document = Document(
        filename=file_data["filename"],
        stored_filename=file_data["stored_filename"],
        file_type=file_data["file_type"],
        file_hash=file_hash,
        status="uploaded",
    )

    db.add(document)
    db.commit()
    db.refresh(document)

    try:
        total_chunks = process_document(
            db,
            document.id,
            file_data["file_path"],
        )
        db.refresh(document)
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Document uploaded but processing failed. Document ID: {document.id}. Check server logs.",
        ) from error

    return {
        "message": "Document uploaded and processed successfully",
        "document_id": document.id,
        "filename": document.filename,
        "file_type": document.file_type,
        "status": document.status,
        "total_chunks": total_chunks,
    }


@router.get("/")
def list_documents(
    file_type: str | None = None,
    status: str | None = None,
    uploaded_after: datetime | None = None,
    uploaded_before: datetime | None = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    query = db.query(Document)

    if file_type:
        query = query.filter(Document.file_type == file_type.lower())
    if status:
        query = query.filter(Document.status == status.lower())
    if uploaded_after:
        query = query.filter(Document.created_at >= uploaded_after)
    if uploaded_before:
        query = query.filter(Document.created_at <= uploaded_before)

    total_documents = query.count()
    documents = (
        query
        .order_by(Document.id.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    result = []
    for document in documents:
        total_chunks = db.query(DocumentChunk).filter(
            DocumentChunk.document_id == document.id
        ).count()
        result.append({
            "document_id": document.id,
            "filename": document.filename,
            "file_type": document.file_type,
            "status": document.status,
            "total_chunks": total_chunks,
            "created_at": document.created_at,
        })

    return {
        "total_documents": total_documents,
        "skip": skip,
        "limit": limit,
        "documents": result,
    }


@router.get("/{document_id}")
def get_document(document_id: int, db: Session = Depends(get_db)):
    document = db.query(Document).filter(
        Document.id == document_id
    ).first()
    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found",
        )
    total_chunks = db.query(DocumentChunk).filter(
        DocumentChunk.document_id == document.id
    ).count()
    return {
        "document_id": document.id,
        "filename": document.filename,
        "file_type": document.file_type,
        "status": document.status,
        "total_chunks": total_chunks,
        "created_at": document.created_at,
    }


@router.delete("/{document_id}")
def delete_document(document_id: int, db: Session = Depends(get_db)):
    document = db.query(Document).filter(
        Document.id == document_id
    ).first()
    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found",
        )
    stored_filename = document.stored_filename
    db.query(DocumentChunk).filter(
        DocumentChunk.document_id == document_id
    ).delete(synchronize_session=False)
    db.delete(document)
    db.commit()
    if stored_filename:
        project_root = Path(__file__).resolve().parents[2]
        upload_directory = project_root / "data" / "raw"
        file_path = upload_directory / Path(stored_filename).name
        if file_path.exists():
            file_path.unlink()
    return {
        "message": "Document and associated chunks deleted successfully",
        "document_id": document_id,
    }


@router.get("/{document_id}/chunks")
def get_document_chunks(
    document_id: int,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    document = db.query(Document).filter(
        Document.id == document_id
    ).first()
    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found",
        )

    total_chunks = db.query(DocumentChunk).filter(
        DocumentChunk.document_id == document_id
    ).count()

    chunks = (
        db.query(DocumentChunk)
        .filter(DocumentChunk.document_id == document_id)
        .order_by(DocumentChunk.chunk_index.asc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    return {
        "document_id": document.id,
        "filename": document.filename,
        "total_chunks": total_chunks,
        "skip": skip,
        "limit": limit,
        "chunks": [
            {
                "chunk_id": chunk.id,
                "chunk_index": chunk.chunk_index,
                "page_number": chunk.page_number,
                "content": chunk.content,
            }
            for chunk in chunks
        ],
    }


@router.post("/{document_id}/reprocess")
def reprocess_document(
    document_id: int,
    db: Session = Depends(get_db),
):
    document = db.query(Document).filter(
        Document.id == document_id
    ).first()
    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found",
        )
    if not document.stored_filename:
        raise HTTPException(
            status_code=400,
            detail="Original document file is not available",
        )

    project_root = Path(__file__).resolve().parents[2]
    upload_directory = project_root / "data" / "raw"
    file_path = upload_directory / Path(document.stored_filename).name
    if not file_path.exists():
        raise HTTPException(
            status_code=404,
            detail="Original uploaded file not found",
        )

    try:
        total_chunks = process_document(
            db=db,
            document_id=document_id,
            file_path=str(file_path),
        )
        db.refresh(document)
        return {
            "message": "Document reprocessed successfully",
            "document_id": document.id,
            "filename": document.filename,
            "status": document.status,
            "total_chunks": total_chunks,
        }
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail="Document reprocessing failed. Check server logs.",
        ) from error


@router.get("/stats/overview")
def document_statistics(
    db: Session = Depends(get_db),
):
    total_documents = db.query(Document).count()
    ready_documents = db.query(Document).filter(
        Document.status == "ready"
    ).count()
    failed_documents = db.query(Document).filter(
        Document.status == "failed"
    ).count()
    processing_documents = db.query(Document).filter(
        Document.status == "processing"
    ).count()
    uploaded_documents = db.query(Document).filter(
        Document.status == "uploaded"
    ).count()
    total_chunks = db.query(DocumentChunk).count()
    total_pdf = db.query(Document).filter(
        Document.file_type == "pdf"
    ).count()
    total_docx = db.query(Document).filter(
        Document.file_type == "docx"
    ).count()

    return {
        "total_documents": total_documents,
        "document_status": {
            "ready": ready_documents,
            "failed": failed_documents,
            "processing": processing_documents,
            "uploaded": uploaded_documents,
        },
        "file_types": {
            "pdf": total_pdf,
            "docx": total_docx,
        },
        "total_chunks": total_chunks,
    }
