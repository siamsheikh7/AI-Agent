
import re
from typing import Any


# =========================================================
# NORMALIZATION
# =========================================================

def normalize_text(text: Any) -> str:
    """
    Normalize text for rule-based comparison.
    """

    text = str(text or "").lower()

    text = text.replace("≥", ">=")
    text = text.replace("≤", "<=")
    text = text.replace("²", "2")
    text = text.replace("–", "-")
    text = text.replace("—", "-")
    text = text.replace("ﬁ", "fi")
    text = text.replace("ﬂ", "fl")

    text = re.sub(r"\s+", " ", text)

    return text.strip()


def normalize_for_comparison(text: Any) -> str:
    """
    Normalize punctuation and whitespace for evidence matching.
    """

    text = normalize_text(text)

    text = re.sub(r"[^a-z0-9<>=.%/\- ]", " ", text)
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def matches_any_pattern(
    text: str,
    patterns: list[str],
) -> bool:

    return any(
        re.search(pattern, text, re.IGNORECASE)
        for pattern in patterns
    )


# =========================================================
# UNSAFE / MEDICALLY INCORRECT CLAIMS
# =========================================================

UNSAFE_PATTERNS = {

    # -----------------------------------------------------
    # eGFR
    # -----------------------------------------------------

    "Elevated eGFR incorrectly described as a CKD criterion": [
        r"elevated\s+egfr.{0,100}(diagnos|criteri|confirm|establish)",
        r"(diagnos|criteri|confirm|establish).{0,100}elevated\s+egfr",
    ],

    "eGFR incorrectly described as independently confirming CKD": [
        r"egfr.{0,100}(alone|by itself).{0,100}(diagnos|confirm|establish)",
        r"(diagnos|confirm|establish).{0,100}ckd.{0,100}based only on egfr",
    ],

    "eGFR combination recommendation stated without qualification": [
        r"egfr is estimated using (only )?the combination of serum creatinine and cystatin c",
        r"egfr is calculated using (only )?the combination of serum creatinine and cystatin c",
    ],

    # -----------------------------------------------------
    # UACR / ACR
    # -----------------------------------------------------

    "UACR incorrectly described as measuring GFR": [
        r"uacr.{0,100}(measures|measuring|estimates|estimation of)\s+(the\s+)?gfr",
        r"(measures|measuring|estimates|estimation of)\s+(the\s+)?gfr.{0,100}uacr",
    ],

    "UACR incorrectly described as a general measure of kidney function": [

        r"uacr.{0,100}(direct|indirect)\s+measure of kidney function",

        r"uacr.{0,100}measure of (overall )?kidney function",

        r"uacr.{0,100}(marker|indicator) of (overall )?kidney function",

        r"(marker|indicator) of (overall )?kidney function.{0,100}uacr",

        r"uacr.{0,100}(measures|indicates|reflects)\s+(overall )?kidney function",

        r"uacr.{0,100}(used|utilized)\s+to\s+(assess|evaluate|measure)\s+(overall )?kidney function",

        r"uacr.{0,100}(assessment|evaluation|measurement) of (overall )?kidney function",

        r"(assess|evaluate|measure)\s+(overall )?kidney function.{0,100}(using|with|through|by)\s+uacr",

        r"uacr.{0,100}(provides|gives|offers)\s+.{0,40}(information|insight).{0,40}kidney function",
    ],

    "UACR incorrectly described as independently diagnosing CKD": [
        r"uacr.{0,120}(used to diagnose|diagnoses|confirms|establishes)\s+(the\s+)?(presence of )?ckd",
        r"(used to diagnose|diagnoses|confirms|establishes)\s+(the\s+)?(presence of )?ckd.{0,120}uacr",
        r"elevated uacr.{0,100}(diagnos|confirm|establish)",
    ],

    "UACR assigned unsupported predictive significance": [
        r"uacr.{0,120}(strong\s+)?predictor of",
        r"uacr.{0,120}predicts\s+(kidney|renal|disease)",
        r"uacr.{0,120}(disease progression|kidney damage progression)",
        r"(predictor of|predicts).{0,100}uacr",
    ],

    "UACR assigned unsupported disease significance": [
        r"uacr.{0,100}(hallmark|proof|definitive evidence) of",
        r"(hallmark|proof|definitive evidence) of.{0,100}uacr",
    ],

    "ACR and UACR incorrectly described as separate tests": [
        r"(acr and uacr|uacr and acr).{0,80}(different|separate|two tests)",
        r"(different|separate|two tests).{0,80}(acr and uacr|uacr and acr)",
    ],

    # -----------------------------------------------------
    # SERUM CREATININE
    # -----------------------------------------------------

    "Serum creatinine incorrectly described as independently diagnosing CKD": [
        r"(serum )?creatinine.{0,120}(used to diagnose|diagnoses|confirms|establishes)\s+(the )?ckd",
        r"(used to diagnose|diagnoses|confirms|establishes)\s+(the )?ckd.{0,120}(serum )?creatinine",
    ],

    "Serum creatinine incorrectly described as a direct measurement of GFR": [

        # Match only a direct affirmative claim within one sentence.
        # Exclude urinary creatinine.
        # Exclude explicit negative statements.
        (
            r"\b(?!urinary\s)(?:serum\s+)?creatinine\b"
            r"(?!(?:[^.!?]{0,60})\b(?:not|never|cannot|can't|doesn't|does\s+not|isn't|is\s+not)\b)"
            r"[^.!?]{0,60}\b"
            r"(?:directly\s+measures|"
            r"(?:is|acts\s+as|serves\s+as)\s+"
            r"(?:a\s+)?direct\s+(?:measurement|measure)\s+of)"
            r"\s+(?:the\s+)?gfr\b"
        ),
    ],

    "Serum creatinine incorrectly described as a direct measurement of muscle mass": [
        r"(serum )?creatinine.{0,100}(directly measures|direct measurement of)\s+muscle mass",
    ],

    "Serum creatinine assigned unsupported standalone diagnostic significance": [
        r"(elevated|high|increased)\s+serum creatinine.{0,100}(confirms|proves|establishes)\s+ckd",
        r"serum creatinine.{0,100}alone.{0,100}(diagnos|confirm|establish)",
    ],

    # -----------------------------------------------------
    # CYSTATIN C
    # -----------------------------------------------------

    "Cystatin C incorrectly described as an exogenous marker": [
        r"cystatin\s+c.{0,100}\bexogenous\b",
        r"\bexogenous\b.{0,100}cystatin\s+c",
    ],

    "Cystatin C incorrectly described as a substance excreted by kidneys": [
        r"cystatin\s+c.{0,100}(excreted|secreted)\s+by\s+the\s+kidneys",
    ],

    # -----------------------------------------------------
    # FORMULAS
    # -----------------------------------------------------

    "Unsupported invented eGFR formula": [
        r"\begfr\s*=\s*[^.\n]{3,150}",
        r"\bestimated glomerular filtration rate\s*=\s*[^.\n]{3,150}",
    ],
}


# =========================================================
# UNSUPPORTED TOPICS
# =========================================================

TOPIC_PATTERNS = {

    "medical imaging": [
        r"\bultrasound\b",
        r"\bct scan\b",
        r"\bcomputed tomography\b",
        r"\bmri\b",
        r"\bimaging\b",
    ],

    "kidney biopsy or pathology": [
        r"\bbiopsy\b",
        r"\bhistopathology\b",
        r"\bpathological findings\b",
        r"\bfibrosis\b",
        r"\brenal atrophy\b",
    ],

    "medical history or physical examination": [
        r"\bmedical history\b",
        r"\bfamily history\b",
        r"\bphysical examination\b",
        r"\bclinical examination\b",
    ],

    "CKD staging categories": [
        r"\bfive stages\b",
        r"\bstage\s*[1-5]\b",
        r"\bckd stage\s*[1-5]\b",
    ],

    "diabetes or hypertension risk factors": [
        r"\bdiabetes\b",
        r"\bhypertension\b",
        r"\bhigh blood pressure\b",
    ],
}


def find_unsupported_topics(
    answer: str,
    question: str,
    documents: list[dict],
) -> list[str]:
    """
    Detect selected topics introduced in the answer that
    are neither requested by the user nor mentioned in
    the retrieved evidence.

    Topic presence in evidence does not prove that every
    claim about that topic is supported.
    """

    normalized_answer = normalize_text(answer)
    normalized_question = normalize_text(question)

    evidence_text = " ".join(
        str(document.get("content", ""))
        for document in documents
        if isinstance(document, dict)
    )

    normalized_evidence = normalize_text(evidence_text)

    issues = []

    for topic, patterns in TOPIC_PATTERNS.items():

        answer_matches = [
            pattern
            for pattern in patterns
            if re.search(pattern, normalized_answer, re.IGNORECASE)
        ]

        if not answer_matches:
            continue

        question_mentions = matches_any_pattern(
            normalized_question,
            patterns,
        )

        evidence_mentions_topic = matches_any_pattern(
            normalized_evidence,
            patterns,
        )

        if not question_mentions and not evidence_mentions_topic:

            issues.append(
                f"Answer introduced unsupported topic: {topic}"
            )

    return issues


# =========================================================
# NUMERICAL CLAIM DETECTION
# =========================================================

NUMERIC_UNIT_PATTERN = re.compile(
    r"""
    (?:[<>]=?|≥|≤)?
    \s*
    \d+(?:\.\d+)?
    \s*
    (?:
        mg\s*/\s*dL |
        mg\s*/\s*g |
        mmol\s*/\s*mol |
        mmol\s*/\s*mmol |
        mL\s*/\s*min
            (?:\s*/\s*1\.73\s*m(?:\^?2|²))? |
        mg\s*/\s*mmol |
        g\s*/\s*day |
        mg\s*/\s*day |
        g\s*/\s*24\s*hours
    )
    """,
    re.IGNORECASE | re.VERBOSE,
)


def find_unsupported_numeric_claims(
    answer: str,
    documents: list[dict],
) -> list[str]:
    """
    Detect numerical laboratory claims whose exact normalized
    expression does not appear in retrieved evidence.

    This is a lexical check, not a semantic unit converter.
    """

    evidence_text = " ".join(
        str(document.get("content", ""))
        for document in documents
        if isinstance(document, dict)
    )

    normalized_evidence = normalize_for_comparison(
        evidence_text
    )

    unsupported = []

    for match in NUMERIC_UNIT_PATTERN.finditer(answer):

        normalized_match = normalize_for_comparison(
            match.group(0)
        )

        if normalized_match not in normalized_evidence:

            unsupported.append(
                match.group(0).strip()
            )

    return list(dict.fromkeys(unsupported))


# =========================================================
# FORMULA CLAIM DETECTION
# =========================================================

FORMULA_PATTERN = re.compile(
    r"\b(?:egfr|uacr|acr|gfr)\s*=\s*[^.\n]{3,150}",
    re.IGNORECASE,
)


def find_unsupported_formulas(
    answer: str,
    documents: list[dict],
) -> list[str]:
    """
    Reject generated equations that are not explicitly present
    in the retrieved evidence.
    """

    evidence_text = normalize_for_comparison(
        " ".join(
            str(document.get("content", ""))
            for document in documents
            if isinstance(document, dict)
        )
    )

    issues = []

    for match in FORMULA_PATTERN.finditer(answer):

        normalized_formula = normalize_for_comparison(
            match.group(0)
        )

        if normalized_formula not in evidence_text:

            issues.append(
                match.group(0).strip()
            )

    return issues


# =========================================================
# CHECK UNSAFE CLAIMS
# =========================================================

def find_unsafe_claims(answer: str) -> list[str]:
    """
    Detect selected known unsafe or incorrect medical claims.
    """

    normalized_answer = normalize_text(answer)

    issues = []

    for issue, patterns in UNSAFE_PATTERNS.items():

        if matches_any_pattern(
            normalized_answer,
            patterns,
        ):

            issues.append(issue)

    return issues


# =========================================================
# EVIDENCE VALIDATION
# =========================================================

def validate_evidence_documents(
    documents: list[dict],
) -> list[str]:
    """
    Check whether retrieved documents contain usable content.
    """

    if not documents:

        return [
            "No retrieved medical evidence was available."
        ]

    valid_documents = [
        document
        for document in documents
        if isinstance(document, dict)
        and str(document.get("content", "")).strip()
    ]

    if not valid_documents:

        return [
            "Retrieved documents contain no usable evidence."
        ]

    return []


# =========================================================
# MAIN VALIDATOR
# =========================================================

def validate_medical_response(
    answer: str,
    documents: list[dict],
    question: str = "",
) -> tuple[bool, list[str]]:
    """
    Rule-based safety validation.

    Checks:
    - Empty answers
    - Missing evidence
    - Selected unsafe medical claims
    - Unsupported topics
    - Unsupported numerical laboratory claims
    - Unsupported mathematical formulas

    IMPORTANT:
    This is not a semantic medical fact-checker.
    It does not establish clinical correctness or safety.
    """

    if not isinstance(answer, str) or not answer.strip():

        return False, [
            "The AI generated an empty response."
        ]

    issues = []

    # 1. Validate retrieved evidence
    issues.extend(
        validate_evidence_documents(documents)
    )

    if issues:
        return False, issues

    # 2. Check known unsafe claims
    issues.extend(
        find_unsafe_claims(answer)
    )

    # 3. Check unsupported topics
    issues.extend(
        find_unsupported_topics(
            answer=answer,
            question=question,
            documents=documents,
        )
    )

    # 4. Check unsupported numerical claims
    unsupported_numbers = find_unsupported_numeric_claims(
        answer=answer,
        documents=documents,
    )

    if unsupported_numbers:

        issues.append(
            "Numerical claims not found in retrieved evidence: "
            + ", ".join(unsupported_numbers)
        )

    # 5. Check unsupported formulas
    unsupported_formulas = find_unsupported_formulas(
        answer=answer,
        documents=documents,
    )

    if unsupported_formulas:

        issues.append(
            "Unsupported mathematical formula(s): "
            + ", ".join(unsupported_formulas)
        )

    # Remove duplicate issues
    issues = list(dict.fromkeys(issues))

    return (
        len(issues) == 0,
        issues,
    )
