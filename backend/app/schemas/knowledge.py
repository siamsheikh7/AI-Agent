from typing import TypeAlias

from pydantic import BaseModel


MetadataValue: TypeAlias = str | int | float | bool


class KnowledgeDocumentSummary(BaseModel):
    name: str
    chunk_count: int
    metadata_fields: list[str]


class KnowledgeDocumentListResponse(BaseModel):
    documents: list[KnowledgeDocumentSummary]
    total: int


class KnowledgeChunk(BaseModel):
    chunk_index: int | str | None = None
    content: str
    metadata: dict[str, MetadataValue]


class KnowledgeDocumentDetail(KnowledgeDocumentSummary):
    chunks: list[KnowledgeChunk]
    offset: int
    limit: int


class KnowledgeBaseStats(BaseModel):
    document_count: int
    chunk_count: int
    metadata_fields: list[str]


class KnowledgeSearchResult(BaseModel):
    source: str
    chunk_index: int | str | None = None
    content: str
    score: float | None = None
    metadata: dict[str, MetadataValue]


class KnowledgeSearchResponse(BaseModel):
    query: str
    results: list[KnowledgeSearchResult]
    total: int
