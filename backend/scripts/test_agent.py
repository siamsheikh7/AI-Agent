
import sys
from pathlib import Path
import traceback

# Add backend directory to Python path
BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))

from app.agent.graph import ckd_agent


def test_agent():

    # Medical information test question
    question = (
        "How is Chronic Kidney Disease evaluated? "
        "Explain the roles of eGFR, serum creatinine, "
        "and urine albumin-to-creatinine ratio (UACR)."
    )

    print("\n" + "=" * 65)
    print("          CKD AI AGENT: RAG RESPONSE TEST")
    print("=" * 65)

    try:

        print("\n[1] Starting LangGraph Agent...")
        print("[2] Detecting user intent...")
        print("[3] Retrieving medical evidence...")
        print("[4] Generating AI response using Ollama...")

        # Run agent without patient data
        result = ckd_agent.invoke({
            "question": question
        })

        print("\n" + "=" * 65)
        print("                    TEST RESULTS")
        print("=" * 65)

        # Intent
        print("\n--- INTENT ---")
        print(result.get("intent", "Not available"))

        # AI Answer
        print("\n--- AI GENERATED ANSWER ---")
        print(result.get("answer", "No answer generated."))

        # Retrieved Documents
        print("\n--- RETRIEVED SOURCES ---")

        sources = result.get("sources", [])

        if sources:
            for index, source in enumerate(sources, start=1):
                print(
                    f"{index}. {source.get('source')} "
                    f"(Chunk: {source.get('chunk_index')})"
                )
        else:
            print("No sources retrieved.")

        # Retrieval details
        print("\n--- RETRIEVED DOCUMENT COUNT ---")
        print(len(result.get("retrieved_documents", [])))

        # Error
        print("\n--- AGENT ERROR ---")
        print(result.get("error", "No error reported."))

        # Status
        print("\n--- AGENT STATUS ---")
        print(result.get("status", "Unknown"))

        print("\n" + "=" * 65)
        print("                  TEST COMPLETED")
        print("=" * 65)

    except Exception as error:

        print("\n" + "=" * 65)
        print("                  TEST FAILED")
        print("=" * 65)

        print(f"\nError: {error}")

        traceback.print_exc()


if __name__ == "__main__":
    test_agent()
