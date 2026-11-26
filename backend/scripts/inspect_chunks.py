
import json
from pathlib import Path

# ==========================================
# CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parents[1]

CHUNK_FILE = (
    BASE_DIR
    / "knowledge_base"
    / "chunks"
    / "ckd_chunks.jsonl"
)

TARGET_CHUNKS = [147, 148, 169, 255, 417]


# ==========================================
# LOAD AND INSPECT
# ==========================================

def inspect_chunks():

    found_chunks = {}

    with open(CHUNK_FILE, "r", encoding="utf-8") as file:

        for line in file:

            if not line.strip():
                continue

            item = json.loads(line)

            metadata = item.get("metadata", {})
            chunk_index = metadata.get("chunk_index")

            if chunk_index in TARGET_CHUNKS:
                found_chunks[chunk_index] = item

    # ======================================
    # DISPLAY RESULTS
    # ======================================

    for chunk_index in TARGET_CHUNKS:

        print("\n" + "=" * 90)
        print(f"CHUNK INDEX: {chunk_index}")
        print("=" * 90)

        item = found_chunks.get(chunk_index)

        if not item:
            print("Chunk not found!")
            continue

        print(f"ID: {item.get('id')}")
        print(f"SOURCE: {item.get('metadata', {}).get('source')}")

        print("\nFULL CONTENT:\n")
        print(item.get("text", ""))

        print("\n" + "-" * 90)

    print("\nInspection completed.")
    print(f"Found {len(found_chunks)} / {len(TARGET_CHUNKS)} chunks.")


if __name__ == "__main__":
    inspect_chunks()
