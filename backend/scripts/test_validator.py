
import sys
from pathlib import Path

# =========================================================
# PROJECT PATH
# =========================================================

BASE_DIR = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(BASE_DIR))


# =========================================================
# IMPORT VALIDATOR
# =========================================================

from app.agent.response_validator import (
    validate_medical_response,
)


# =========================================================
# TEST EVIDENCE
# =========================================================

documents = [
    {
        "content": """
        KDIGO recommends using serum creatinine
        and an estimating equation for initial GFR assessment.

        Cystatin C and creatinine can be combined
        to estimate GFR when appropriate.

        Urine albumin concentrations should be reported
        as a ratio to urine creatinine.
        """
    }
]


# =========================================================
# TEST CASES
# =========================================================

test_cases = [
    {
        "name": "Cystatin C exogenous marker",
        "answer": "Cystatin C is an exogenous marker.",
        "expected": False,
    },
    {
        "name": "UACR directly measures GFR",
        "answer": "UACR directly measures GFR.",
        "expected": False,
    },
    {
        "name": "Invented eGFR formula",
        "answer": "eGFR = SCr / (SCr + 0.67 * UACR).",
        "expected": False,
    },
    {
        "name": "Supported GFR assessment statement",
        "answer": (
            "Serum creatinine and an estimating equation "
            "are used for initial GFR assessment."
        ),
        "expected": True,
    },
]


# =========================================================
# RUN TESTS
# =========================================================

def run_tests():

    passed_count = 0
    failed_count = 0

    print("\n")
    print("=" * 65)
    print("             CKD MEDICAL RESPONSE VALIDATOR TEST")
    print("=" * 65)

    for index, test in enumerate(test_cases, start=1):

        is_valid, issues = validate_medical_response(
            answer=test["answer"],
            documents=documents,
            question="Explain CKD evaluation.",
        )

        passed = is_valid == test["expected"]

        if passed:
            passed_count += 1
            status = "PASSED"
        else:
            failed_count += 1
            status = "FAILED"

        print("\n" + "-" * 65)

        print(f"Test Number : {index}")
        print(f"Test Name   : {test['name']}")
        print(f"Answer      : {test['answer']}")
        print(f"Expected    : {test['expected']}")
        print(f"Actual      : {is_valid}")
        print(f"Status      : {status}")

        if issues:
            print("Issues      :")

            for issue in issues:
                print(f"  - {issue}")
        else:
            print("Issues      : None")

    print("\n")
    print("=" * 65)
    print("                  TEST SUMMARY")
    print("=" * 65)

    print(f"Total Tests  : {len(test_cases)}")
    print(f"Passed       : {passed_count}")
    print(f"Failed       : {failed_count}")

    if failed_count == 0:
        print("\nALL TESTS PASSED!")
    else:
        print("\nSOME TESTS FAILED!")

    print("=" * 65)


# =========================================================
# ENTRY POINT
# =========================================================

if __name__ == "__main__":
    run_tests()
