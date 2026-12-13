from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_answerable_question_passes_threshold():
    res = client.post(
        "/ask/",
        json={
            "query": "Which company is the candidate currently working for?",
            "top_k": 5,
            "document_id": 1,
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["total_sources"] > 0
    assert len(data["sources"]) > 0
    assert "capgemini" in data["answer"].lower()
    assert len(data["citations"]) > 0
    assert all(s["reranker_score"] >= 0.001 for s in data["sources"])


def test_unanswerable_question_rejected_by_threshold():
    res = client.post(
        "/ask/",
        json={
            "query": "What was the candidate annual revenue target for FY 2023?",
            "top_k": 5,
            "document_id": 1,
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["answer"] == "I could not find relevant information in the uploaded documents."
    assert data["total_sources"] == 0
    assert data["sources"] == []
    assert data["citations"] == []
    assert data["session_id"] is not None


def test_empty_retrieval_returns_not_found():
    res = client.post(
        "/ask/",
        json={
            "query": "Which company is the candidate currently working for?",
            "top_k": 5,
            "document_id": 999,
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["answer"] == "I could not find relevant information in the uploaded documents."
    assert data["total_sources"] == 0
    assert data["sources"] == []
    assert data["citations"] == []


def test_search_endpoint_unchanged():
    res = client.post(
        "/search/",
        json={
            "query": "What was the candidate annual revenue target for FY 2023?",
            "top_k": 5,
            "document_id": 1,
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["total_results"] > 0
    assert len(data["results"]) > 0
