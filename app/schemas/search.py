from pydantic import BaseModel, Field


class SearchRequest(BaseModel):
    query: str = Field(..., min_length=1, description="Search query")
    top_k: int = Field(5, ge=1, le=20, description="Number of results to return")
    document_id: int | None = None


class SearchResultItem(BaseModel):
    document: str
    chunk_id: int
    chunk_index: int
    page_number: int | None = None
    content: str
    rrf_score: float
    reranker_score: float


class SearchResponse(BaseModel):
    query: str
    total_results: int
    results: list[SearchResultItem]


class AskRequest(BaseModel):
    query: str = Field(min_length=2, max_length=1000)
    top_k: int = Field(default=5, ge=1, le=20)
    document_id: int | None = None
    session_id: str | None = None


class SourceResult(BaseModel):
    source_number: int
    document: str
    chunk_id: int
    chunk_index: int
    page_number: int | None = None
    reranker_score: float


class CitationVerification(BaseModel):
    source_number: int
    verification_status: str
    matched_quote: str | None = None
    document: str | None = None
    page_number: int | None = None
    reason: str | None = None


class AskResponse(BaseModel):
    session_id: str | None = None
    question: str
    answer: str
    total_sources: int
    sources: list[SourceResult]
    citations: list[SourceResult] = []
    citation_verification_status: str | None = None
    citation_verifications: list[CitationVerification] = []
