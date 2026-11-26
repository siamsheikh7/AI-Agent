
import json
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]

CHUNK_FILE = (
    BASE_DIR
    / "knowledge_base"
    / "chunks"
    / "ckd_chunks.jsonl"
)

SEARCH_TERMS = [
    "serum creatinine",
    "creatinine-based estimated glomerular filtration rate",
    "creatinine-based eGFR",
    "blood creatinine",
    "creatinine concentration",
    "eGFRcr",
    "creatinine as a filtration marker",
]

def search_chunks():

    results = []

    with open(CHUNK_FILE, "r", encoding="utf-8") as file:

        for line in file:

            if not line.strip():
                continue

            item = json.loads(line)
            content = item.get("text", "")
            metadata = item.get("metadata", {})

            normalized = re.sub(
                r"\s+",
                " ",
                content.lower()
            )

            matched_terms = [
                term
                for term in SEARCH_TERMS
                if term.lower() in normalized
            ]

            if matched_terms:

                results.append({
                    "index": metadata.get("chunk_index"),
                    "id": item.get("id"),
                    "terms": matched_terms,
                    "text": content
                })

    print(f"\nTotal matching chunks: {len(results)}")

    for result in results:

        print("\n" + "=" * 90)
        print(f"CHUNK: {result['index']}")
        print(f"MATCHED TERMS: {result['terms']}")
        print("=" * 90)

        print(result["text"][:2500])

    print("\nSearch completed.")


if __name__ == "__main__":
    search_chunks()
