from pathlib import Path
from pypdf import PdfReader

documents_dir = Path("knowledge_base/documents")

for pdf_path in documents_dir.glob("*.pdf"):
    print("\n" + "=" * 60)
    print(f"Document: {pdf_path.name}")

    try:
        reader = PdfReader(str(pdf_path))
        print(f"Total pages: {len(reader.pages)}")

        extracted_text = "\n".join(
            page.extract_text() or ""
            for page in reader.pages
        )

        print(f"Extracted characters: {len(extracted_text)}")
        print("\nPreview:")
        print(extracted_text[:500])

        if len(extracted_text.strip()) == 0:
            print("WARNING: No readable text found.")

    except Exception as error:
        print(f"ERROR: {error}")
