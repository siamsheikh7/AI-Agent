import logging

from fastapi import APIRouter, HTTPException, Query

from app.schemas.knowledge import (
    KnowledgeBaseStats,
    KnowledgeDocumentDetail,
    KnowledgeDocumentListResponse,
    KnowledgeSearchResponse,
)
from app.services.knowledge_service import knowledge_base_service


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/v1/knowledge-base",
    tags=["Knowledge Base"],
)


@router.get("/documents", response_model=KnowledgeDocumentListResponse)
def list_knowledge_documents() -> KnowledgeDocumentListResponse:
    try:
        return knowledge_base_service.list_documents()
    except Exception as error:
        logger.exception("Knowledge-base document listing failed")
        raise HTTPException(
            status_code=503,
            detail="Knowledge-base documents are temporarily unavailable.",
        ) from error


@router.get("/documents/{document_name}", response_model=KnowledgeDocumentDetail)
def get_knowledge_document(
    document_name: str,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
) -> KnowledgeDocumentDetail:
    try:
        document = knowledge_base_service.get_document(
            document_name=document_name,
            offset=offset,
            limit=limit,
        )
    except Exception as error:
        logger.exception("Knowledge-base document detail lookup failed")
        raise HTTPException(
            status_code=503,
            detail="Knowledge-base document details are temporarily unavailable.",
        ) from error

    if document is None:
        raise HTTPException(status_code=404, detail="Knowledge-base document not found.")
    return document


@router.get("/search", response_model=KnowledgeSearchResponse)
def search_knowledge_base(
    q: str = Query(min_length=2, max_length=2000),
    top_k: int = Query(default=5, ge=1, le=20),
) -> KnowledgeSearchResponse:
    try:
        return knowledge_base_service.search(query=q, top_k=top_k)
    except Exception as error:
        logger.exception("Knowledge-base search failed")
        raise HTTPException(
            status_code=503,
            detail="Knowledge-base search is temporarily unavailable.",
        ) from error


@router.get("/stats", response_model=KnowledgeBaseStats)
def get_knowledge_base_stats() -> KnowledgeBaseStats:
    try:
        return knowledge_base_service.get_stats()
    except Exception as error:
        logger.exception("Knowledge-base statistics lookup failed")
        raise HTTPException(
            status_code=503,
            detail="Knowledge-base statistics are temporarily unavailable.",
        ) from error
