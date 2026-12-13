from pathlib import Path
from app.ingestion.text_extractor import extract_text
from app.ingestion.chunker import split_text

files = list(Path("data/raw").glob("*.pdf"))

if not files:
    print("No PDF files found")
else:
    file_path = files[0]
    extracted_text = extract_text(str(file_path))
    chunks = split_text(
        extracted_text,
        chunk_size=1000,
        overlap=200,
    )
    print("Document:", file_path.name)
    print("Total characters:", len(extracted_text))
    print("Total chunks:", len(chunks))
    for index, chunk in enumerate(chunks):
        print(f"\n--- Chunk {index + 1} ---")
        print(chunk[:300])
