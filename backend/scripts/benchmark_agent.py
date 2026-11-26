import json
import sys
import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from app.agent.graph import ckd_agent
from app.services.rag.vector_store import retrieval_service


QUESTIONS = [
    "What is chronic kidney disease?",
    "What are the diagnostic criteria for CKD?",
    "What is UACR?",
    "What is the role of serum creatinine in CKD evaluation?",
    "What are the GFR categories?",
    "What are the symptoms of advanced CKD?",
    "What are the risk factors for CKD?",
    "How is CKD managed according to KDIGO?",
]


def benchmark():
    results = []
    for question in QUESTIONS:
        retrieval_started = time.perf_counter()
        documents = retrieval_service.retrieve_documents(
            query=question,
            top_k=4,
        )
        retrieval_ms = (time.perf_counter() - retrieval_started) * 1000

        agent_started = time.perf_counter()
        agent_result = ckd_agent.invoke({"question": question})
        total_ms = (time.perf_counter() - agent_started) * 1000

        results.append({
            "question": question,
            "retrieval_ms": round(retrieval_ms, 2),
            "total_ms": round(total_ms, 2),
            "final_evidence_chunks": len(documents),
            "answer_status": agent_result.get("status"),
            "answer_chars": len(agent_result.get("answer") or ""),
            "timings_ms": agent_result.get("timings_ms") or {},
        })

    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    benchmark()
