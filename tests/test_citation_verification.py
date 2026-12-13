from types import SimpleNamespace
from unittest.mock import patch
from app.services.citation_verifier import verify_citations
from app.generation.groq_service import generate_structured_answer

SAMPLE_CHUNKS = [
    {
        "document": "resume.pdf",
        "chunk_id": 1,
        "chunk_index": 1,
        "page_number": 1,
        "content": "Data Analyst at Capgemini, Pune (May 2025 - Present). Skills: SQL, Python.",
        "reranker_score": 0.0043,
    },
    {
        "document": "resume.pdf",
        "chunk_id": 2,
        "chunk_index": 2,
        "page_number": 2,
        "content": "B.E. in Computer Science from VTU, Belagavi, 2024, CGPA 7.6.",
        "reranker_score": 0.0025,
    },
]


def test_1_valid_citation_and_exact_quote():
    res = verify_citations(
        answer="The candidate works at Capgemini [SOURCE 1].",
        evidence=[{"claim": "Works at Capgemini", "source_number": 1, "quote": "Data Analyst at Capgemini, Pune"}],
        chunks=SAMPLE_CHUNKS,
    )
    assert res["citation_verification_status"] == "verified"
    assert res["citation_verifications"][0]["verification_status"] == "verified"
    assert res["citation_verifications"][0]["matched_quote"] == "Data Analyst at Capgemini, Pune"


def test_2_valid_citation_incorrect_quote():
    res = verify_citations(
        answer="The candidate works at Google [SOURCE 1].",
        evidence=[{"claim": "Works at Google", "source_number": 1, "quote": "Software Engineer at Google"}],
        chunks=SAMPLE_CHUNKS,
    )
    assert res["citation_verification_status"] == "unverified"
    assert res["citation_verifications"][0]["verification_status"] == "unverified"
    assert "not found" in res["citation_verifications"][0]["reason"].lower()


def test_3_valid_source_missing_quote():
    res = verify_citations(
        answer="The candidate works at Capgemini [SOURCE 1].",
        evidence=[],
        chunks=SAMPLE_CHUNKS,
    )
    assert res["citation_verification_status"] == "unverified"
    assert res["citation_verifications"][0]["verification_status"] == "unverified"


def test_4_invalid_source_number():
    res = verify_citations(
        answer="The candidate works at Capgemini [SOURCE 5].",
        evidence=[{"claim": "Works at Capgemini", "source_number": 5, "quote": "Data Analyst at Capgemini"}],
        chunks=SAMPLE_CHUNKS,
    )
    assert res["citation_verification_status"] == "unverified"
    assert res["citation_verifications"][0]["verification_status"] == "unverified"
    assert "does not exist" in res["citation_verifications"][0]["reason"].lower()


def test_5_quote_in_different_chunk_not_cited_chunk():
    # Quote is in chunk 2, but answer cites SOURCE 1
    res = verify_citations(
        answer="The candidate has a B.E. degree [SOURCE 1].",
        evidence=[{"claim": "B.E. degree", "source_number": 1, "quote": "B.E. in Computer Science from VTU"}],
        chunks=SAMPLE_CHUNKS,
    )
    assert res["citation_verification_status"] == "unverified"
    assert res["citation_verifications"][0]["verification_status"] == "unverified"


def test_6_multiple_citations_partial_verification():
    res = verify_citations(
        answer="Works at Capgemini [SOURCE 1] and has a PhD [SOURCE 2].",
        evidence=[
            {"claim": "Works at Capgemini", "source_number": 1, "quote": "Data Analyst at Capgemini, Pune"},
            {"claim": "Has a PhD", "source_number": 2, "quote": "PhD in AI"},
        ],
        chunks=SAMPLE_CHUNKS,
    )
    assert res["citation_verification_status"] == "partially_verified"
    statuses = [v["verification_status"] for v in res["citation_verifications"]]
    assert statuses == ["verified", "unverified"]


def test_7_answer_with_no_citations():
    res = verify_citations(
        answer="The provided documents do not specify this information.",
        evidence=[],
        chunks=SAMPLE_CHUNKS,
    )
    assert res["citation_verification_status"] == "none"
    assert res["citation_verifications"] == []


def test_8_empty_evidence():
    res = verify_citations(
        answer="The candidate knows Python [SOURCE 1] and SQL [SOURCE 1].",
        evidence=[],
        chunks=SAMPLE_CHUNKS,
    )
    assert res["citation_verification_status"] == "unverified"
    assert len(res["citation_verifications"]) == 1  # deduplicated


def test_9_malformed_llm_response():
    mock_resp = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content="Not valid JSON [SOURCE 1]"))]
    )
    with patch("app.generation.groq_service.client.chat.completions.create", return_value=mock_resp):
        structured = generate_structured_answer("Where does she work?", SAMPLE_CHUNKS)
    assert structured["malformed_json"] is True
    res = verify_citations(
        answer=structured["answer"],
        evidence=structured["evidence"],
        chunks=SAMPLE_CHUNKS,
        malformed_json=structured["malformed_json"],
    )
    assert res["citation_verification_status"] == "unverified"
    assert res["citation_verifications"][0]["reason"] == "Malformed LLM JSON response"
