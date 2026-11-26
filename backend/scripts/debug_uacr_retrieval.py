
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))

from app.services.rag.vector_store import retrieval_service


query = """
According to KDIGO 2024, explain why urine albumin
and protein concentrations should be reported as a
ratio to urine creatinine (ACR or PCR).
Explain how this corrects urinary flow variation
and allows untimed spot urine samples.
"""


print("\n" + "=" * 70)
print("PRODUCTION RETRIEVAL TEST - UACR")
print("=" * 70)

results = retrieval_service.retrieve_documents(
    question=query,
    top_k=5
)

print("\nFINAL SELECTED DOCUMENTS:", len(results))

for index, item in enumerate(results, start=1):
    print("\n" + "-" * 70)
    print(f"FINAL RANK: {index}")
    print(f"CHUNK: {item.get('chunk_index')}")
    print(f"SOURCE: {item.get('source', 'Unknown')}")
    print(f"SCORE: {item.get('rerank_score', 'N/A')}")

    print("\nCONTENT:")
    print(item.get("content", "")[:1200])


found = any(
    str(item.get("chunk_index")) == "417"
    for item in results
)

print("\n" + "=" * 70)
print("CHUNK 417 IN FINAL RESULTS:", found)
print("=" * 70)
