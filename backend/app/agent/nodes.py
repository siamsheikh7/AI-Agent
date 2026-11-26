import logging
import threading
import time

from langchain_ollama import ChatOllama

from app.agent.prompts import (
    SYSTEM_PROMPT,
    build_user_prompt,
)

from app.agent.response_validator import (
    validate_medical_response,
)

from app.services.ml_service import ckd_service
from app.services.rag.vector_store import retrieval_service


# ==================================================
# CONFIGURATION
# ==================================================

logging.basicConfig(level=logging.INFO)

logger = logging.getLogger(__name__)

LLM_INFERENCE_LOCK = threading.Lock()


llm = ChatOllama(
    model="qwen2.5:1.5b",
    temperature=0.1,
    num_predict=768,
    num_ctx=3072,
    keep_alive="10m",
    timeout=300,
)


MAX_EVIDENCE_DOCUMENTS = 4
MAX_EVIDENCE_LENGTH = 800


MEDICAL_DISCLAIMER = (
    "This AI system is intended for research, educational, "
    "and screening-support purposes only. ML predictions "
    "are not medical diagnoses or validated clinical risk "
    "estimates. Always consult a qualified healthcare "
    "professional for medical interpretation and clinical decisions."
)


# ==================================================
# NODE 1: INTENT DETECTION
# ==================================================

def detect_intent(state: dict) -> dict:
    """Determine which services the agent needs."""
    stage_started = time.perf_counter()

    question = (
        state.get("question") or ""
    ).strip()

    patient_data = state.get("patient_data")

    if patient_data and question:
        intent = "mixed"

    elif patient_data:
        intent = "prediction"

    else:
        intent = "medical_info"

    return {
        "intent": intent,
        "status": "intent_detected",
        "timings_ms": {
            **(state.get("timings_ms") or {}),
            "intent_detection_ms": round(
                (time.perf_counter() - stage_started) * 1000,
                3,
            ),
        },
    }


# ==================================================
# NODE 2: ML PREDICTION
# ==================================================

def prediction_node(state: dict) -> dict:
    """Generate a research ML classification result."""
    stage_started = time.perf_counter()

    patient_data = state.get("patient_data")

    if not patient_data:
        return {
            "prediction": None,
            "status": "prediction_skipped",
            "timings_ms": {
                **(state.get("timings_ms") or {}),
                "prediction_ms": round(
                    (time.perf_counter() - stage_started) * 1000,
                    3,
                ),
            },
        }

    try:
        prediction = ckd_service.predict(
            patient_data
        )

        prediction_label = prediction.get(
            "prediction"
        )

        if prediction_label not in (
            "ckd",
            "notckd",
        ):
            raise ValueError(
                "Unexpected classification returned by model."
            )

        explanations = {
            "ckd": (
                "The model assigned the supplied data "
                "to its CKD classification category."
            ),
            "notckd": (
                "The model assigned the supplied data "
                "to its NotCKD classification category."
            ),
        }

        prediction = dict(prediction)

        prediction["explanation"] = explanations[
            prediction_label
        ]

        prediction["interpretation_note"] = (
            "This is a research model classification result. "
            "It is not a confirmed diagnosis, clinical risk "
            "estimate, or proof that CKD is present or absent."
        )

        return {
            "prediction": prediction,
            "status": "prediction_completed",
            "timings_ms": {
                **(state.get("timings_ms") or {}),
                "prediction_ms": round(
                    (time.perf_counter() - stage_started) * 1000,
                    3,
                ),
            },
        }

    except Exception as error:
        logger.exception(
            "ML prediction failed."
        )

        return {
            "prediction": None,
            "error": f"ML prediction failed: {str(error)}",
            "status": "prediction_failed",
            "timings_ms": {
                **(state.get("timings_ms") or {}),
                "prediction_ms": round(
                    (time.perf_counter() - stage_started) * 1000,
                    3,
                ),
            },
        }


# ==================================================
# HELPER: GET DOCUMENT CONTENT
# ==================================================

def get_document_content(document) -> str:
    """Extract content from dictionaries or LangChain documents."""

    if hasattr(document, "page_content"):
        content = str(document.page_content or "")

    elif isinstance(document, dict):
        content = str(
            document.get("page_content")
            or document.get("content")
            or document.get("text")
            or ""
        )

    else:
        content = str(document)

    return (
        content.replace("ﬁ", "fi")
        .replace("ﬂ", "fl")
        .replace("–", "-")
        .replace("—", "-")
        .strip()
    )


# ==================================================
# HELPER: GET DOCUMENT METADATA
# ==================================================

def get_document_metadata(document) -> dict:
    """Extract document metadata."""

    if hasattr(document, "metadata"):
        metadata = document.metadata or {}

        if isinstance(metadata, dict):
            return metadata

    if isinstance(document, dict):
        metadata = document.get("metadata")

        if isinstance(metadata, dict):
            return metadata

        return document

    return {}


# ==================================================
# HELPER: GET CHUNK NUMBER
# ==================================================

def get_chunk_number(document, fallback=None):
    """Get the original evidence chunk number."""

    metadata = get_document_metadata(document)

    for key in (
        "chunk_index",
        "chunk_id",
        "chunk_number",
        "chunk",
        "id",
    ):
        value = metadata.get(key)

        if value is not None:
            return value

    return fallback


# ==================================================
# HELPER: GET SOURCE NAME
# ==================================================

def get_source_name(document) -> str:
    """Get the original source document name."""

    metadata = get_document_metadata(document)

    return str(
        metadata.get("source")
        or metadata.get("filename")
        or metadata.get("file_name")
        or "Unknown source"
    )


# ==================================================
# HELPER: DEDUPLICATE DOCUMENTS
# ==================================================

def deduplicate_documents(
    documents: list,
) -> list:
    """Remove duplicate retrieved evidence chunks."""

    unique_documents = []
    seen = set()

    for document in documents or []:

        content = get_document_content(
            document
        )

        if not content:
            continue

        source = get_source_name(
            document
        )

        chunk_index = get_chunk_number(
            document,
            fallback=-1,
        )

        normalized_content = " ".join(
            content.lower().split()
        )

        key = (
            source,
            chunk_index,
            normalized_content,
        )

        if key in seen:
            continue

        seen.add(key)

        unique_documents.append(
            document
        )

    return unique_documents


# ==================================================
# NODE 3: MEDICAL DOCUMENT RETRIEVAL
# ==================================================

def retrieval_node(state: dict) -> dict:
    """Retrieve relevant CKD medical documents."""
    stage_started = time.perf_counter()

    question = (
        state.get("question") or ""
    ).strip()

    if not question:
        return {
            "retrieved_documents": [],
            "status": "retrieval_skipped",
        }

    try:

        # IMPORTANT:
        # vector_store.retrieve_documents() expects query,
        # not question.

        documents = retrieval_service.retrieve_documents(
            query=question,
            top_k=MAX_EVIDENCE_DOCUMENTS,
        )

        documents = deduplicate_documents(
            documents
        )

        documents = documents[
            :MAX_EVIDENCE_DOCUMENTS
        ]
        timings = dict(state.get("timings_ms") or {})
        timings["retrieval_ms"] = round(
            (time.perf_counter() - stage_started) * 1000,
            2,
        )

        if not documents:

            logger.warning(
                "No relevant medical evidence retrieved."
            )

            return {
                "retrieved_documents": [],
                "status": "retrieval_empty",
                "timings_ms": timings,
                "error": (
                    "No relevant medical evidence was retrieved."
                ),
            }

        logger.info(
            "Retrieved %s medical documents.",
            len(documents),
        )

        return {
            "retrieved_documents": documents,
            "status": "retrieval_completed",
            "timings_ms": timings,
        }

    except Exception as error:

        logger.exception(
            "Medical retrieval failed."
        )

        return {
            "retrieved_documents": [],
            "status": "retrieval_failed",
            "timings_ms": dict(state.get("timings_ms") or {}),
            "error": (
                f"Medical retrieval failed: {str(error)}"
            ),
        }


# ==================================================
# HELPER: CLEAN LLM RESPONSE
# ==================================================

def clean_llm_response(text: str) -> str:
    """Remove duplicate outer headings."""

    if not text:
        return ""

    lines = []
    seen_headings = set()

    for line in text.strip().splitlines():

        cleaned = line.strip()
        normalized = cleaned.lower()

        if normalized in (
            "### answer",
            "## answer",
            "# answer",
            "### medical evidence",
            "## medical evidence",
        ):
            continue

        if cleaned.startswith("#"):

            heading_key = normalized

            if heading_key in seen_headings:
                continue

            seen_headings.add(
                heading_key
            )

        lines.append(line)

    return "\n".join(
        lines
    ).strip()


# ==================================================
# HELPER: CHECK RESPONSE COMPLETENESS
# ==================================================

def is_response_truncated(response) -> bool:
    """
    Detect whether Ollama stopped because of a token limit.

    A missing done_reason is not automatically considered
    truncation because different Ollama/LangChain versions
    may expose different metadata.
    """

    metadata = getattr(
        response,
        "response_metadata",
        {},
    ) or {}

    done_reason = metadata.get(
        "done_reason"
    )

    if done_reason is None:

        generation_info = getattr(
            response,
            "generation_info",
            {},
        ) or {}

        done_reason = generation_info.get(
            "done_reason"
        )

    if done_reason is None:
        return False

    return str(
        done_reason
    ).lower() in (
        "length",
        "max_tokens",
        "token_limit",
    )


# ==================================================
# HELPER: FORMAT MEDICAL EVIDENCE
# ==================================================

def format_medical_evidence(
    documents: list,
) -> str:
    """Format retrieved evidence for display."""

    if not documents:
        return (
            "No relevant medical evidence was retrieved."
        )

    evidence_sections = []

    selected_documents = documents[
        :MAX_EVIDENCE_DOCUMENTS
    ]

    for index, document in enumerate(
        selected_documents,
        start=1,
    ):

        content = get_document_content(
            document
        )

        if not content:
            continue

        source = get_source_name(
            document
        )

        chunk_index = get_chunk_number(
            document,
            fallback="Unknown",
        )

        excerpt = content[
            :MAX_EVIDENCE_LENGTH
        ]

        if len(content) > MAX_EVIDENCE_LENGTH:
            excerpt += "..."

        evidence_sections.append(
            f"**Evidence {index} — {source} "
            f"(Chunk: {chunk_index})**\n\n"
            f"{excerpt}"
        )

    if not evidence_sections:
        return (
            "Retrieved documents contained no readable text."
        )

    return "\n\n".join(
        evidence_sections
    )


# ==================================================
# HELPER: GENERATE GROUNDED RESPONSE
# ==================================================

def generate_grounded_response(
    question: str,
    documents: list,
) -> tuple[str, str]:
    """
    Generate and validate a medical response.

    Returns:
        formatted_answer, generation_status
    """

    if not documents:
        return (
            "No relevant medical evidence was available "
            "to generate an evidence-based response.",
            "incomplete",
        )

    try:
        prompt_started = time.perf_counter()
        user_prompt = build_user_prompt(
            question=question,
            retrieved_documents=documents,
            prediction=None,
        )
        prompt_ms = (time.perf_counter() - prompt_started) * 1000

        logger.info(
            "Generating response with Ollama using %s evidence documents.",
            len(documents),
        )

        generation_started = time.perf_counter()
        with LLM_INFERENCE_LOCK:
            response = llm.invoke(
                [
                    ("system", SYSTEM_PROMPT),
                    ("human", user_prompt),
                ]
            )
        generation_ms = (time.perf_counter() - generation_started) * 1000

        raw_answer = str(
            response.content or ""
        ).strip()

        # ------------------------------------------
        # CHECK RESPONSE METADATA
        # ------------------------------------------

        metadata = getattr(
            response,
            "response_metadata",
            {},
        ) or {}

        logger.info(
            "Ollama response metadata: %s",
            metadata,
        )

        if not raw_answer:

            logger.warning(
                "Ollama returned an empty response."
            )

            return (
                "The AI model did not generate a response.",
                "incomplete",
            )

        # ------------------------------------------
        # CHECK TRUNCATION
        # ------------------------------------------

        if is_response_truncated(response):

            logger.warning(
                "Ollama response was truncated by generation limit."
            )

            return (
                "The AI-generated response was incomplete "
                "because the generation limit was reached. "
                "Please try again.",
                "incomplete",
            )

        cleaned_answer = clean_llm_response(
            raw_answer
        )

        if not cleaned_answer:
            return (
                "The AI model did not generate a readable response.",
                "incomplete",
            )

        # ------------------------------------------
        # RESPONSE VALIDATION
        # ------------------------------------------
        validation_started = time.perf_counter()
        is_valid, validation_issues = (
            validate_medical_response(
                answer=cleaned_answer,
                documents=documents,
                question=question,
            )
        )
        validation_ms = (time.perf_counter() - validation_started) * 1000
        logger.info(
            "Agent stage timings | prompt_ms=%.2f ollama_ms=%.2f "
            "validation_ms=%.2f "
            "response_chars=%s",
            prompt_ms,
            generation_ms,
            validation_ms,
            len(cleaned_answer),
        )

        if not is_valid:

            logger.warning(
                "Medical response validation failed."
            )

            for issue in validation_issues:
                logger.warning(
                    "Validation issue: %s",
                    issue,
                )

            fallback = (
                "The AI-generated response was withheld "
                "because safety validation detected "
                "potentially unsupported medical claims."
            )

            return (
                fallback,
                "validation_failed",
            )

        # ------------------------------------------
        # VALID RESPONSE
        # ------------------------------------------

        logger.info(
            "Response passed rule-based validation."
        )

        return (
            cleaned_answer,
            "completed",
        )

    except Exception:

        logger.exception(
            "Ollama response generation failed."
        )

        return (
            "Unable to generate an AI response at this time.",
            "incomplete",
        )


# ==================================================
# HELPER: FORMAT ML PREDICTION
# ==================================================

def format_prediction(
    prediction: dict | None,
) -> str:
    """Format ML classification separately."""

    if not prediction:
        return ""

    label = prediction.get(
        "prediction",
        "unavailable",
    )

    ckd_score = prediction.get(
        "ckd_probability"
    )

    notckd_score = prediction.get(
        "notckd_probability"
    )

    explanation = prediction.get(
        "explanation",
        "The model generated a classification result.",
    )

    try:

        ckd_text = (
            f"{float(ckd_score):.2%}"
        )

        notckd_text = (
            f"{float(notckd_score):.2%}"
        )

    except (TypeError, ValueError):

        ckd_text = "Unavailable"
        notckd_text = "Unavailable"

    return f"""
### ML Model Output

**Model classification:** {label}

**CKD classification score:** {ckd_text}

**NotCKD classification score:** {notckd_text}

{explanation}

**Important interpretation:**

These are model-generated classification scores.
They are not calibrated clinical probabilities,
validated clinical risk estimates, or medical diagnoses.

The result cannot confirm or rule out CKD.
Professional medical evaluation is necessary for
clinical interpretation.
"""


# ==================================================
# HELPER: FORMAT SOURCES
# ==================================================

def format_sources(
    documents: list,
) -> tuple[list[dict], str]:
    """Create unique document references."""

    sources = []
    seen = set()

    for document in documents:

        source_name = get_source_name(
            document
        )

        chunk_index = get_chunk_number(
            document,
            fallback=-1,
        )

        key = (
            source_name,
            chunk_index,
        )

        if key in seen:
            continue

        seen.add(key)

        sources.append({
            "source": source_name,
            "chunk_index": chunk_index,
        })

    if not sources:
        return (
            [],
            "\n\n### Retrieved Document References\n"
            "No medical document references were retrieved.",
        )

    lines = []

    for source in sources:

        lines.append(
            f"- {source['source']} "
            f"(Chunk: {source['chunk_index']})"
        )

    section = (
        "\n\n### Retrieved Document References\n"
        + "\n".join(lines)
    )

    return sources, section


# ==================================================
# NODE 4: RESPONSE GENERATION
# ==================================================

def response_node(state: dict) -> dict:
    """Generate the final agent response."""
    stage_started = time.perf_counter()

    question = (
        state.get("question") or ""
    ).strip()

    documents = deduplicate_documents(
        state.get("retrieved_documents") or []
    )

    prediction = state.get(
        "prediction"
    )

    errors = []

    if state.get("error"):
        errors.append(
            str(state["error"])
        )

    if not question and not prediction:
        return {
            "answer": (
                "Please provide a question or patient data "
                "to use the CKD Research Assistant."
            ),
            "sources": [],
            "status": "incomplete",
        }

    try:

        generation_status = "completed"

        # ------------------------------------------
        # MEDICAL INFORMATION GENERATION
        # ------------------------------------------

        if question:

            if not documents:

                llm_answer = (
                    "### Answer\n\n"
                    "I could not generate an evidence-based "
                    "answer because no relevant medical "
                    "evidence was retrieved."
                )

                generation_status = "incomplete"

            else:

                (
                    generated_answer,
                    generation_status,
                ) = generate_grounded_response(
                    question=question,
                    documents=documents,
                )

                llm_answer = (
                    "### Answer\n\n"
                    + generated_answer
                )

        else:

            llm_answer = (
                "### Answer\n\n"
                "No medical information question was provided."
            )

        # ------------------------------------------
        # ML PREDICTION
        # ------------------------------------------

        prediction_section = format_prediction(
            prediction
        )

        # ------------------------------------------
        # SOURCES
        # ------------------------------------------

        sources, source_section = format_sources(
            documents
        )

        # ------------------------------------------
        # MEDICAL EVIDENCE
        # ------------------------------------------

        evidence_section = ""

        if documents:

            evidence_section = (
                "\n\n### Medical Evidence\n\n"
                + format_medical_evidence(documents)
            )

        # ------------------------------------------
        # DISCLAIMER
        # ------------------------------------------

        disclaimer_section = (
            "\n\n### Medical Disclaimer\n\n"
            + MEDICAL_DISCLAIMER
        )

        # ------------------------------------------
        # SERVICE NOTICES
        # ------------------------------------------

        error_section = ""

        if errors:

            error_section = (
                "\n\n### Service Notice\n\n"
                "Some processing services encountered an issue. "
                "The available results may be incomplete.\n\n"
                + "\n".join(errors)
            )

        # ------------------------------------------
        # FINAL RESPONSE
        # ------------------------------------------

        final_answer = llm_answer

        if prediction_section:
            final_answer += (
                "\n\n" + prediction_section
            )

        final_answer += evidence_section
        final_answer += source_section
        final_answer += disclaimer_section
        final_answer += error_section

        # ------------------------------------------
        # FINAL STATUS
        # ------------------------------------------

        if generation_status == "validation_failed":
            final_status = "validation_failed"

        elif generation_status != "completed":
            final_status = "incomplete"

        elif errors:
            final_status = "completed_with_warnings"

        else:
            final_status = "completed"

        return {
            "answer": final_answer,
            "sources": sources,
            "status": final_status,
            "timings_ms": {
                **(state.get("timings_ms") or {}),
                "response_formatting_ms": round(
                    (time.perf_counter() - stage_started) * 1000,
                    2,
                ),
            },
        }

    except Exception as error:

        logger.exception(
            "Response node failed."
        )

        return {
            "answer": (
                "Unable to generate an AI response at this time. "
                "Please check the agent services and try again."
            ),
            "sources": [],
            "error": str(error),
            "status": "response_failed",
        }