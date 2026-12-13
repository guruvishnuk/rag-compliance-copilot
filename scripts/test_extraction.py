from pathlib import Path
from app.ingestion.text_extractor import extract_text

files = list(Path("data/raw").glob("*"))

if not files:
    print("No documents found")
else:
    file_path = files[0]
    text = extract_text(str(file_path))
    print("File:", file_path.name)
    print("Extracted text:")
    print(text[:3000])
    print("\nTotal characters:", len(text))
