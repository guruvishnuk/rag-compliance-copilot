from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.connection import SessionLocal
from app.schemas.search import AskRequest, AskResponse
from app.services.rag_service import ask_documents

router = APIRouter(
    prefix="/ask",
    tags=["AI Question Answering"],
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/", response_model=AskResponse)
def ask(request: AskRequest, db: Session = Depends(get_db)):
    return ask_documents(
        db=db,
        query=request.query,
        top_k=request.top_k,
        document_id=request.document_id,
        session_id=request.session_id,
    )
