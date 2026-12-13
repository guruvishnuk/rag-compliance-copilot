from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.connection import SessionLocal
from app.schemas.search import SearchRequest, SearchResponse
from app.services.search_service import search_documents

router = APIRouter(
    prefix="/search",
    tags=["Search"],
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/", response_model=SearchResponse)
def search_endpoint(
    request: SearchRequest,
    db: Session = Depends(get_db),
):
    results = search_documents(
        db,
        request.query,
        top_k=request.top_k,
        document_id=request.document_id,
    )
    return SearchResponse(
        query=request.query,
        total_results=len(results),
        results=results,
    )
