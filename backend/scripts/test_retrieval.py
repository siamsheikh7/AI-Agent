
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

# =========================================================
# PROJECT PATH CONFIGURATION
# =========================================================

BASE_DIR = Path(__file__).resolve().parents[1]

if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))


# =========================================================
# IMPORT RETRIEVAL SERVICE
# =========================================================

from app.services.rag.vector_store import retrieval_service


# =========================================================
# TEST QUESTIONS
# =========================================================

TEST_QUESTIONS = [
    {
        "topic": "CKD Definition",
        "question": "What is the definition of chronic kidney disease?",
        "keywords": [
            "3 months",
            "kidney structure",
            "kidney function"
        ]
    },
    {
        "topic": "CKD Symptoms",
        "question": "What are the common symptoms of CKD?",
        "keywords": [
            "symptoms",
            "fatigue",
            "swelling"
        ]
    },
    {
        "topic": "eGFR Evaluation",
        "question": "How is eGFR used to evaluate kidney function?",
        "keywords": [
            "eGFR",
            "GFR",
            "creatinine"
        ]
    },
    {
        "topic": "Serum Creatinine",
        "question": "What is the role of serum creatinine in estimating GFR?",
        "keywords": [
            "creatinine",
            "eGFR",
            "kidney function"
        ]
    },
    {
        "topic": "UACR Evaluation",
        "question": (
            "How is urine albumin-to-creatinine ratio "
            "(UACR) used in CKD evaluation?"
        ),
        "keywords": [
            "albumin",
            "creatinine",
            "ACR"
        ]
    },
    {
        "topic": "CKD Chronicity",
        "question": "How can the chronicity of CKD be established?",
        "keywords": [
            "3 months",
            "chronicity",
            "measurements"
        ]
    },
    {
        "topic": "CKD Risk Factors",
        "question": "What are the major risk factors for CKD?",
        "keywords": [
            "diabetes",
            "hypertension",
            "risk"
        ]
    },
    {
        "topic": "Serum Creatinine Calculation",
        "question": (
            "How is serum creatinine used in creatinine-based "
            "estimated glomerular filtration rate (eGFRcr)?"
        ),
        "keywords": [
            "creatinine",
            "eGFRcr",
            "estimated GFR"
        ]
    },
    {
        "topic": "Creatinine and Cystatin C",
        "question": (
            "Why does KDIGO recommend combining serum creatinine "
            "and cystatin C when estimating GFR?"
        ),
        "keywords": [
            "creatinine",
            "cystatin C",
            "eGFRcr-cys"
        ]
    },
    {
        "topic": "Albuminuria Categories",
        "question": (
            "What are the A1, A2 and A3 albuminuria categories "
            "and their corresponding ACR ranges?"
        ),
        "keywords": [
            "A1",
            "A2",
            "A3",
            "mg/g"
        ]
    }
]


# =========================================================
# KEYWORD CHECKING
# =========================================================

def check_keywords(content, keywords):

    content = content.lower()

    matched = [
        keyword
        for keyword in keywords
        if keyword.lower() in content
    ]

    missing = [
        keyword
        for keyword in keywords
        if keyword.lower() not in content
    ]

    return matched, missing


# =========================================================
# SAFE SCORE FORMATTING
# =========================================================

def format_score(value):

    try:
        return f"{float(value):.6f}"
    except (TypeError, ValueError):
        return "N/A"


# =========================================================
# RETRIEVAL TEST
# =========================================================

def test_retrieval():

    print("\n" + "=" * 80)
    print("             CKD HYBRID RAG EVIDENCE TEST")
    print("=" * 80)

    total_tests = len(TEST_QUESTIONS)
    successful_tests = 0
    failed_tests = 0
    error_tests = 0

    test_summaries = []

    for test_number, test in enumerate(
        TEST_QUESTIONS,
        start=1
    ):

        topic = test["topic"]
        question = test["question"]
        keywords = test["keywords"]

        print("\n" + "=" * 80)
        print(f"TEST {test_number}/{total_tests}")
        print(f"TOPIC: {topic}")
        print(f"QUESTION: {question}")
        print("=" * 80)

        try:

            # IMPORTANT:
            # retrieve_documents() expects query, not question.

            results = retrieval_service.retrieve_documents(
                query=question,
                top_k=3
            )

            if not results:

                print("\nSTATUS: FAILED")
                print("No relevant documents retrieved.")

                failed_tests += 1

                test_summaries.append({
                    "topic": topic,
                    "coverage": 0,
                    "status": "FAILED"
                })

                continue

            combined_content = ""

            for index, result in enumerate(
                results,
                start=1
            ):

                # Support different result formats.
                content = (
                    result.get("content")
                    or result.get("page_content")
                    or result.get("document")
                    or ""
                )

                if not isinstance(content, str):
                    content = str(content)

                combined_content += " " + content

                print(f"\n--- RESULT {index} ---")

                source = (
                    result.get("source")
                    or result.get("source_file")
                    or result.get("file_name")
                    or result.get("metadata", {}).get(
                        "source", "Unknown"
                    )
                )

                chunk = (
                    result.get("chunk_index")
                    or result.get("metadata", {}).get(
                        "chunk_index", "N/A"
                    )
                )

                print(f"Source: {source}")
                print(f"Chunk: {chunk}")

                print(
                    "Hybrid Score:",
                    format_score(result.get("hybrid_score"))
                )

                print(
                    "Rerank Score:",
                    format_score(result.get("rerank_score"))
                )

                print(
                    "Final Score:",
                    format_score(result.get("final_score"))
                )

                distance = result.get("distance")

                print(
                    "Distance:",
                    format_score(distance)
                )

                print("\nContent:")
                print(content[:2500])

                if len(content) > 2500:
                    print("\n[Content truncated for display]")

            # =================================================
            # KEYWORD EVIDENCE CHECK
            # =================================================

            matched, missing = check_keywords(
                combined_content,
                keywords
            )

            coverage = (
                len(matched) / len(keywords) * 100
                if keywords else 100
            )

            print("\n--- EVIDENCE CHECK ---")

            print(f"Expected keywords: {keywords}")
            print(f"Matched keywords: {matched}")
            print(f"Missing keywords: {missing}")

            print(f"Keyword coverage: {coverage:.2f}%")

            # This is only a basic keyword coverage test.
            # It does not measure medical correctness.

            if coverage >= 60:

                print("\nSTATUS: EVIDENCE FOUND")

                successful_tests += 1
                status = "PASSED"

            else:

                print("\nSTATUS: NEEDS IMPROVEMENT")

                failed_tests += 1
                status = "NEEDS IMPROVEMENT"

            test_summaries.append({
                "topic": topic,
                "coverage": coverage,
                "status": status
            })

        except Exception as error:

            print("\nSTATUS: ERROR")
            print(f"Error: {type(error).__name__}: {error}")

            error_tests += 1

            test_summaries.append({
                "topic": topic,
                "coverage": 0,
                "status": "ERROR"
            })

    # =========================================================
    # FINAL SUMMARY
    # =========================================================

    print("\n" + "=" * 80)
    print("                 FINAL TEST SUMMARY")
    print("=" * 80)

    print(f"Total tests: {total_tests}")
    print(f"Evidence found: {successful_tests}")
    print(f"Needs improvement: {failed_tests}")
    print(f"Errors: {error_tests}")

    retrieval_rate = (
        successful_tests / total_tests * 100
        if total_tests else 0
    )

    print(
        f"\nEvidence retrieval rate: "
        f"{retrieval_rate:.2f}%"
    )

    print("\n--- TOPIC-WISE RESULTS ---")

    for summary in test_summaries:

        print(
            f"{summary['topic']}: "
            f"{summary['coverage']:.2f}% "
            f"({summary['status']})"
        )

    print("\n" + "=" * 80)
    print("RETRIEVAL TEST COMPLETED")
    print("=" * 80)


# =========================================================
# MAIN
# =========================================================

if __name__ == "__main__":

    test_retrieval()
