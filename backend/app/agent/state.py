
from typing import Any, TypedDict


class CKDAgentState(TypedDict, total=False):

    # User input
    question: str

    # Patient information
    patient_data: dict[str, Any]

    # ML prediction result
    prediction: dict[str, Any]

    # Retrieved medical documents
    retrieved_documents: list[dict[str, Any]]

    # Medical evidence sources
    sources: list[dict[str, Any]]

    # Agent processing
    intent: str
    answer: str
    error: str

    # Workflow status
    status: str

    # Per-stage performance measurements in milliseconds
    timings_ms: dict[str, float]
