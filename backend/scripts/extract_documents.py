from pathlib import Path
from pypdf import PdfReader

source_dir = Path("knowledge_base/documents")
output_dir = Path("knowledge_base/processed")
output_dir.mkdir(parents=True, exist_ok=True)

for pdf_path in source_dir.glob("*.pdf"):
    reader = PdfReader(str(pdf_path))

    extracted_text = "\n\n".join(
        page.extract_text() or ""
        for page in reader.pages
    )

    if len(extracted_text.strip()) < 100:
        print(f"SKIPPED: {pdf_path.name} - No readable text")
        continue

    output_path = output_dir / f"{pdf_path.stem}.txt"
    output_path.write_text(extracted_text, encoding="utf-8")

    print(f"SUCCESS: {pdf_path.name}")
    print(f"Saved: {output_path}")
    print(f"Characters: {len(extracted_text)}")
