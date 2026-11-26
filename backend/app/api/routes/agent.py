
import logging
import time

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.agent.graph import ckd_agent


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/v1/agent",
    tags=["AI Agent"]
)

# Statuses that are acceptable completed outcomes
ACCEPTABLE_STATUSES = {
    "completed",
    "completed_with_warnings",
    "incomplete",
    "validation_failed",
}


class AgentRequest(BaseModel):
    question: str = Field(
        ...,
        min_length=2,
        max_length=2000
    )

    patient_data: dict | None = None


class AgentResponse(BaseModel):
    question: str
    intent: str | None = None
    answer: str
    sources: list[dict] = Field(default_factory=list)
    status: str
    generation_time_ms: int | None = None
    timings_ms: dict[str, float] = Field(default_factory=dict)


@router.post("/chat", response_model=AgentResponse)
def chat_with_agent(request: AgentRequest):
    """
    Run the CKD AI agent and return an evidence-grounded response.

    Returns HTTP 500 only for hard failures (agent crash, retrieval failure).
    Soft outcomes like incomplete or validation_failed are returned as 200
    so the frontend can display the status and appropriate messaging.
    """

    start_time = time.monotonic()

    try:
        result = ckd_agent.invoke({
            "question": request.question,
            "patient_data": request.patient_data
        })

        elapsed_ms = int((time.monotonic() - start_time) * 1000)

        status = result.get("status") or "unknown"

        # Hard failure — agent never produced an answer
        if status not in ACCEPTABLE_STATUSES and not result.get("answer"):
            logger.warning(
                "Agent returned unacceptable status '%s' with no answer.",
                status,
            )
            raise HTTPException(
                status_code=503,
                detail="AI Agent could not complete the request.",
            )

        logger.info(
            "Agent completed in %s ms with status '%s' timings=%s",
            elapsed_ms,
            status,
            result.get("timings_ms") or {},
        )

        return AgentResponse(
            question=request.question,
            intent=result.get("intent"),
            answer=result.get("answer", ""),
            sources=result.get("sources", []),
            status=status,
            generation_time_ms=elapsed_ms,
            timings_ms=result.get("timings_ms") or {},
        )

    except HTTPException:
        raise

    except Exception:
        logger.exception("Agent endpoint failed.")
        raise HTTPException(
            status_code=503,
            detail="The AI Agent is temporarily unavailable.",
        ) from None
