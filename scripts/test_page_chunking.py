from pathlib import Path
from app.ingestion.text_extractor import extract_pages
from app.ingestion.chunker import split_pages

BASE_DIR = Path(__file__).resolve().parents[1]
PDF_PATH = BASE_DIR / "data" / "raw" / "a8962f53847f414a83e2f0affd55f30e.pdf"

pages = extract_pages(str(PDF_PATH))
print("Total pages extracted:", len(pages))

chunks = split_pages(pages)
print("Total chunks generated:", len(chunks))

for chunk in chunks:
    print("\nPage:", chunk["page_number"])
    print("Content:", chunk["content"][:150])
