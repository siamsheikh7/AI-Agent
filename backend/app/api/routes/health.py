
import logging
from datetime import UTC, datetime

from fastapi import APIRouter

from app.services.ml_service import ckd_service
from app.services.rag.vector_store import retrieval_service


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/v1",
    tags=["Health"],
)


@router.get("/health")
def health_check():
    """
    Detailed health check for the NephroAI backend.

    Returns the status of each major subsystem:
    - ChromaDB / retrieval service
    - ML prediction service
    - Overall system health
    """

    # Retrieval service health
    retrieval_ok = retrieval_service.initialized
    retrieval_doc_count = (
        len(retrieval_service.documents)
        if retrieval_ok
        else 0
    )
    retrieval_has_reranker = (
        retrieval_service.reranker is not None
        if retrieval_ok
        else False
    )

    # ChromaDB health
    try:
        chroma_count = (
            retrieval_service.collection.count()
            if retrieval_ok
            else 0
        )
        chroma_ok = chroma_count > 0
    except Exception:
        chroma_count = 0
        chroma_ok = False

    # ML service health
    try:
        ml_ok = ckd_service.model is not None
    except Exception:
        ml_ok = False

    all_ok = retrieval_ok and chroma_ok and ml_ok

    return {
        "status": "healthy" if all_ok else "degraded",
        "timestamp": datetime.now(UTC).isoformat(),
        "services": {
            "retrieval": {
                "status": "ok" if retrieval_ok else "unavailable",
                "document_count": retrieval_doc_count,
                "has_reranker": retrieval_has_reranker,
            },
            "knowledge_base": {
                "status": "ok" if chroma_ok else "unavailable",
                "chunk_count": chroma_count,
            },
            "ml_prediction": {
                "status": "ok" if ml_ok else "unavailable",
            },
        },
    }
