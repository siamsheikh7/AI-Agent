import json
from pathlib import Path
from langchain_text_splitters import RecursiveCharacterTextSplitter

INPUT_DIR = Path("knowledge_base/processed")
OUTPUT_DIR = Path("knowledge_base/chunks")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,
    chunk_overlap=200,
    separators=["\n\n", "\n", ". ", " ", ""],
    length_function=len,
)

all_chunks = []

for file_path in INPUT_DIR.glob("*.txt"):
    text = file_path.read_text(encoding="utf-8")

    chunks = splitter.split_text(text)

    for index, chunk in enumerate(chunks):
        all_chunks.append({
            "id": f"{file_path.stem}_{index}",
            "text": chunk,
            "metadata": {
                "source": file_path.name,
                "chunk_index": index
            }
        })

    print(f"\nDocument: {file_path.name}")
    print(f"Chunks created: {len(chunks)}")

output_file = OUTPUT_DIR / "ckd_chunks.jsonl"

with output_file.open("w", encoding="utf-8") as file:
    for chunk in all_chunks:
        file.write(json.dumps(chunk, ensure_ascii=False) + "\n")

print("\n===== CHUNKING COMPLETE =====")
print(f"Total chunks: {len(all_chunks)}")
print(f"Output: {output_file}")

if all_chunks:
    print("\nFirst chunk preview:")
    print(all_chunks[0]["text"][:500])
