import io
from pathlib import Path
from unittest.mock import patch
import fitz
from PIL import Image, ImageDraw, ImageFont
from docx import Document as DocxDoc
from fastapi.testclient import TestClient

from app.main import app
from app.ingestion.text_extractor import extract_pages


def _make_image_bytes(text: str) -> bytes:
    img = Image.new("RGB", (900, 220), "white")
    draw = ImageDraw.Draw(img)
    font = ImageFont.load_default(size=36)
    draw.text((40, 70), text, fill="black", font=font)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _save_pdf_with_pages(path: Path, page_specs: list[tuple[str, str]]):
    doc = fitz.open()
    for kind, content in page_specs:
        page = doc.new_page()
        if kind == "text":
            page.insert_text((72, 72), content)
        elif kind == "image":
            img_bytes = _make_image_bytes(content)
            page.insert_image(fitz.Rect(50, 50, 550, 180), stream=img_bytes)
        elif kind == "blank":
            pass
    doc.save(str(path))
    doc.close()


def test_1_text_pdf_skips_ocr(tmp_path):
    pdf_path = tmp_path / "text.pdf"
    _save_pdf_with_pages(pdf_path, [("text", "This is a standard selectable text PDF page for compliance testing.")])
    with patch("app.ingestion.text_extractor.get_ocr_engine") as mock_ocr:
        pages = extract_pages(str(pdf_path))
        mock_ocr.assert_not_called()
    assert len(pages) == 1
    assert pages[0]["page_number"] == 1
    assert "selectable text" in pages[0]["text"]


def test_2_scanned_pdf_uses_ocr(tmp_path):
    pdf_path = tmp_path / "scanned.pdf"
    _save_pdf_with_pages(pdf_path, [("image", "Vendor Liability Cap 50000 USD")])
    pages = extract_pages(str(pdf_path))
    assert len(pages) == 1
    assert pages[0]["page_number"] == 1
    assert "vendor" in pages[0]["text"].lower() or "liability" in pages[0]["text"].lower()


def test_3_mixed_pdf_preserves_pages(tmp_path):
    pdf_path = tmp_path / "mixed.pdf"
    _save_pdf_with_pages(
        pdf_path,
        [
            ("text", "Page one has native selectable contract text."),
            ("image", "Scanned Confidentiality Clause"),
        ],
    )
    pages = extract_pages(str(pdf_path))
    assert [p["page_number"] for p in pages] == [1, 2]
    assert "native selectable" in pages[0]["text"]
    assert "confidentiality" in pages[1]["text"].lower() or "scanned" in pages[1]["text"].lower()


def test_4_blank_pdf_page_does_not_crash(tmp_path):
    pdf_path = tmp_path / "blank.pdf"
    _save_pdf_with_pages(pdf_path, [("blank", "")])
    pages = extract_pages(str(pdf_path))
    assert pages == []


def test_5_ocr_failure_on_one_page_does_not_crash_others(tmp_path):
    pdf_path = tmp_path / "partial_fail.pdf"
    _save_pdf_with_pages(
        pdf_path,
        [
            ("image", "Scanned Page One"),
            ("text", "Page two has normal native selectable text."),
        ],
    )
    with patch("app.ingestion.text_extractor.get_ocr_engine", side_effect=RuntimeError("OCR boom")):
        pages = extract_pages(str(pdf_path))
    assert len(pages) == 1
    assert pages[0]["page_number"] == 2


def test_6_docx_extraction_unchanged(tmp_path):
    docx_path = tmp_path / "sample.docx"
    d = DocxDoc()
    d.add_paragraph("Compliance policy paragraph.")
    d.save(str(docx_path))
    pages = extract_pages(str(docx_path))
    assert len(pages) == 1
    assert pages[0]["page_number"] is None
    assert "Compliance policy" in pages[0]["text"]


def test_7_end_to_end_scanned_pdf_upload_and_ask(tmp_path):
    pdf_path = tmp_path / "e2e_scanned.pdf"
    _save_pdf_with_pages(pdf_path, [("image", "Maximum Penalty is 25000 Dollars")])
    client = TestClient(app)
    with open(pdf_path, "rb") as f:
        up = client.post("/documents/upload", files={"file": ("e2e_scanned.pdf", f, "application/pdf")})
    assert up.status_code == 200
    up_data = up.json()
    assert up_data["status"] == "ready"
    assert up_data["total_chunks"] >= 1
    doc_id = up_data["document_id"]
    try:
        ask = client.post("/ask/", json={"query": "What is the maximum penalty?", "document_id": doc_id})
        assert ask.status_code == 200
        assert ask.json()["total_sources"] >= 1
    finally:
        client.delete(f"/documents/{doc_id}")
