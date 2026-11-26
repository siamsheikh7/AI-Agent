
import sys
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))

from app.services.rag.vector_store import retrieval_service


# ==================================================
# TEST QUESTIONS
# ==================================================

TEST_QUESTIONS = [
    {
        "topic": "Definition",
        "question": "What is the definition of Chronic Kidney Disease (CKD)?",
        "concepts": {
            "kidney_abnormalities": [
                "abnormalities of kidney structure or function",
            ],
            "chronicity": [
                "minimum of 3 months",
                "at least 3 months",
                "three months",
            ],
            "health_implications": [
                "implications for health",
            ],
        },
    },
    {
        "topic": "Symptoms",
        "question": "What are the common symptoms of CKD?",
        "concepts": {
            "fatigue": ["fatigue"],
            "swelling": ["swelling", "edema", "oedema"],
            "nausea": ["nausea"],
            "reduced_appetite": [
                "reduced appetite",
                "poor appetite",
                "loss of appetite",
            ],
        },
    },
    {
        "topic": "Risk Factors",
        "question": "What are the major risk factors for CKD?",
        "concepts": {
            "diabetes": ["diabetes"],
            "hypertension": [
                "hypertension",
                "high blood pressure",
            ],
            "cardiovascular_disease": [
                "cardiovascular disease",
                "heart failure",
                "CVD",
            ],
        },
    },
    {
        "topic": "Evaluation",
        "question": (
            "How is CKD evaluated using estimated GFR, "
            "serum creatinine, and urine albumin-to-creatinine ratio?"
        ),
        "concepts": {
            "egfr": [
                "egfr",
                "estimated glomerular filtration rate",
            ],
            "serum_creatinine": [
                "serum creatinine",
                "creatinine (SCr)",
                "SCr",
            ],
            "urine_albumin_ratio": [
                "albumin-to-creatinine ratio",
                "urinary albumin-to-creatinine ratio",
                "urine albumin",
                "UACR",
                "ACR",
            ],
        },
    },
    {
        "topic": "Management",
        "question": (
            "How is CKD managed through blood pressure control, "
            "lifestyle measures, and regular monitoring?"
        ),
        "concepts": {
            "management": [
                "management",
                "managed",
            ],
            "monitoring": [
                "monitoring",
                "monitor",
            ],
            "blood_pressure": [
                "blood pressure",
                "hypertension",
                "BP control",
                "systolic blood pressure",
            ],
            "lifestyle": [
                "lifestyle",
                "physical activity",
                "tobacco",
                "nutrition",
            ],
        },
    },
]


# ==================================================
# TEXT NORMALIZATION
# ==================================================

def normalize_text(text):

    text = text.lower()

    # Normalize common PDF ligature characters.
    text = (
        text.replace("ﬁ", "fi")
        .replace("ﬂ", "fl")
        .replace("–", "-")
        .replace("—", "-")
    )

    text = re.sub(r"\s+", " ", text)

    return text.strip()


# ==================================================
# CONCEPT MATCHING
# ==================================================

def alias_matches(content, alias):

    content = normalize_text(content)
    alias = normalize_text(alias)

    # Use word boundaries for short abbreviations.
    if len(alias) <= 4 and alias.isalnum():

        pattern = r"(?<!\w)" + re.escape(alias) + r"(?!\w)"

        return bool(re.search(pattern, content))

    return alias in content


def find_matched_concepts(content, concepts):

    matched = []

    for concept, aliases in concepts.items():

        if any(
            alias_matches(content, alias)
            for alias in aliases
        ):
            matched.append(concept)

    return matched


# ==================================================
# RETRIEVAL EVALUATION
# ==================================================

def evaluate_retrieval():

    print("\n" + "=" * 75)
    print("              CKD RAG RETRIEVAL EVALUATION")
    print("=" * 75)

    total_hits = 0
    total_possible = 0

    top3_hits = 0
    top3_possible = 0

    for test in TEST_QUESTIONS:

        topic = test["topic"]
        question = test["question"]
        concepts = test["concepts"]

        print(f"\n\nTOPIC: {topic}")
        print("-" * 75)

        print("Question:", question)

        detected_topic = retrieval_service._detect_topic(
            question
        )

        results = retrieval_service.retrieve_documents(
            question=question,
            top_k=5,
        )

        print("Detected Topic:", detected_topic)

        found_concepts = set()
        top3_concepts = set()

        # Track the first rank where each concept appears.
        concept_ranks = {}

        for rank, result in enumerate(results, start=1):

            content = result["content"]

            matched = find_matched_concepts(
                content,
                concepts,
            )

            found_concepts.update(matched)

            if rank <= 3:
                top3_concepts.update(matched)

            for concept in matched:

                if concept not in concept_ranks:
                    concept_ranks[concept] = rank

            score = result.get(
                "final_score",
                result.get("hybrid_score", 0),
            )

            rerank_score = result.get("rerank_score")

            print(
                f"\nRank: {rank} | "
                f"Chunk: {result['chunk_index']} | "
                f"Final Score: {score}"
            )

            if rerank_score is not None:
                print("Rerank Score:", rerank_score)

            print(
                "Matched Concepts:",
                matched or "None",
            )

            print("Source:", result["source"])

            print(
                "Content:",
                content[:350],
            )

        # ==========================================
        # TOPIC SUMMARY
        # ==========================================

        possible = len(concepts)

        hits = len(found_concepts)
        hits_top3 = len(top3_concepts)

        total_hits += hits
        total_possible += possible

        top3_hits += hits_top3
        top3_possible += possible

        missing = [
            concept
            for concept in concepts
            if concept not in found_concepts
        ]

        print("\n" + "-" * 50)

        print("CONCEPT RANKING:")

        for concept in concepts:

            rank = concept_ranks.get(concept)

            if rank is not None:
                print(f"  {concept}: Rank {rank}")
            else:
                print(f"  {concept}: NOT FOUND")

        print("\nTop 5 Coverage:", f"{hits}/{possible}")

        print("Top 3 Coverage:", f"{hits_top3}/{possible}")

        print("Found Concepts:", sorted(found_concepts))

        print("Missing Concepts:", missing or "None")

    # ==================================================
    # FINAL EVALUATION
    # ==================================================

    overall_coverage = (
        total_hits / total_possible * 100
        if total_possible else 0
    )

    top3_coverage = (
        top3_hits / top3_possible * 100
        if top3_possible else 0
    )

    print("\n" + "=" * 75)
    print("                 FINAL EVALUATION")
    print("=" * 75)

    print("Total Questions:", len(TEST_QUESTIONS))

    print(
        "Top 5 Concept Hits:",
        total_hits,
        "/",
        total_possible,
    )

    print(f"Top 5 Coverage: {overall_coverage:.2f}%")

    print(
        "Top 3 Concept Hits:",
        top3_hits,
        "/",
        top3_possible,
    )

    print(f"Top 3 Coverage: {top3_coverage:.2f}%")

    print(
        "\nNote: Concept coverage is a retrieval diagnostic, "
        "not a measure of medical accuracy."
    )


# ==================================================
# MAIN
# ==================================================

if __name__ == "__main__":
    evaluate_retrieval()
