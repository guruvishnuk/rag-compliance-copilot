import logging
from pathlib import Path
import fitz
from docx import Document
from rapidocr import RapidOCR

logger = logging.getLogger(__name__)

MIN_NATIVE_TEXT_CHARS = 20
_ocr_engine = None


def get_ocr_engine() -> RapidOCR:
    """Return a reusable RapidOCR engine instance."""
    global _ocr_engine
    if _ocr_engine is None:
        _ocr_engine = RapidOCR()
    return _ocr_engine


def _extract_text_from_ocr_result(result) -> str:
    """Safely extract recognized text lines from RapidOCROutput."""
    if result is None:
        return ""
    txts = getattr(result, "txts", None)
    if not txts:
        return ""
    return "\n".join(str(line).strip() for line in txts if str(line).strip())


def extract_text(file_path: str):
    path = Path(file_path)
    extension = path.suffix.lower()

    if extension == ".pdf":
        pdf = fitz.open(file_path)
        extracted_text = ""
        for page in pdf:
            extracted_text += page.get_text() + "\n"
        pdf.close()
        return extracted_text
    elif extension == ".docx":
        document = Document(file_path)
        extracted_text = ""
        for paragraph in document.paragraphs:
            extracted_text += paragraph.text + "\n"
        return extracted_text
    else:
        raise ValueError("Unsupported document format")


def extract_pages(file_path: str):
    path = Path(file_path)
    extension = path.suffix.lower()

    if extension == ".pdf":
        pdf = fitz.open(file_path)
        pages = []
        try:
            for page_number, page in enumerate(pdf, start=1):
                native_text = page.get_text() or ""
                if len(native_text.strip()) >= MIN_NATIVE_TEXT_CHARS:
                    logger.info("Page %d: native text extracted (%d chars)", page_number, len(native_text.strip()))
                    pages.append({
                        "page_number": page_number,
                        "text": native_text,
                    })
                    continue

                logger.info("Page %d: insufficient native text, applying OCR", page_number)
                try:
                    pixmap = page.get_pixmap(dpi=200)
                    ocr_result = get_ocr_engine()(pixmap.tobytes("png"))
                    ocr_text = _extract_text_from_ocr_result(ocr_result)
                    if ocr_text.strip():
                        pages.append({
                            "page_number": page_number,
                            "text": ocr_text,
                        })
                    else:
                        logger.info("Page %d: OCR returned no text", page_number)
                except Exception as exc:
                    logger.warning("Page %d: OCR failed (%s)", page_number, exc)
        finally:
            pdf.close()
        return pages
    elif extension == ".docx":
        document = Document(file_path)
        text = "\n".join(
            paragraph.text
            for paragraph in document.paragraphs
            if paragraph.text.strip()
        )
        return [{
            "page_number": None,
            "text": text,
        }]
    else:
        raise ValueError("Unsupported document format")
