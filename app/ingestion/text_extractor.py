from pathlib import Path
import fitz
from docx import Document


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
        for page_number, page in enumerate(pdf, start=1):
            text = page.get_text()
            if text.strip():
                pages.append({
                    "page_number": page_number,
                    "text": text,
                })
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
