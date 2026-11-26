import re
from collections import defaultdict
from typing import Any

from app.schemas.knowledge import (
    KnowledgeBaseStats,
    KnowledgeChunk,
    KnowledgeDocumentDetail,
    KnowledgeDocumentListResponse,
    KnowledgeDocumentSummary,
    KnowledgeSearchResponse,
    KnowledgeSearchResult,
)
from app.services.rag.vector_store import retrieval_service


_BLOCKED_KEY_FRAGMENTS = (
    "path",
    "directory",
    "secret",
    "token",
    "password",
    "credential",
    "email",
    "phone",
    "patient",
    "address",
)
_PATH_VALUE_PATTERN = re.compile(
    r"^(?:[a-zA-Z]:[\\/]|/|\\\\|file://)|"
    r"(?:^|[\\/])(?:[^\\/]+[\\/])+[^\\/]+\.[a-zA-Z0-9]{1,8}$",
    re.IGNORECASE,
)
_SOURCE_KEYS = ("source", "filename", "file_name")


def _safe_filename(value: Any) -> str | None:
    if not isinstance(value, str) or not value.strip():
        return None
    filename = value.strip().replace("\\", "/").rsplit("/", 1)[-1]
    if filename in ("", ".", ".."):
        return None
    return filename


def _metadata_key_is_safe(key: str) -> bool:
    normalized_key = key.lower()
    return not any(fragment in normalized_key for fragment in _BLOCKED_KEY_FRAGMENTS)


def _safe_metadata(metadata: Any) -> dict[str, str | int | float | bool]:
    if not isinstance(metadata, dict):
        return {}

    safe_values: dict[str, str | int | float | bool] = {}
    for key, value in metadata.items():
        if not isinstance(key, str) or not _metadata_key_is_safe(key):
            continue

        if key.lower() in _SOURCE_KEYS:
            filename = _safe_filename(value)
            if filename:
                safe_values[key] = filename
            continue

        if isinstance(value, bool):
            safe_values[key] = value
        elif isinstance(value, (int, float)):
            safe_values[key] = value
        elif isinstance(value, str) and len(value) <= 500:
            if not _PATH_VALUE_PATTERN.search(value.strip()):
                safe_values[key] = value

    return safe_values


def _source_name(metadata: Any) -> str | None:
    if not isinstance(metadata, dict):
        return None
    for key in _SOURCE_KEYS:
        filename = _safe_filename(metadata.get(key))
        if filename:
            return filename
    return None


def _metadata_fields(metadata_rows: list[Any]) -> list[str]:
    fields = {
        key
        for metadata in metadata_rows
        if isinstance(metadata, dict)
        for key in metadata
        if isinstance(key, str) and _metadata_key_is_safe(key)
    }
    return sorted(fields)


def _chunk_sort_key(chunk: dict[str, Any]) -> tuple[int, int | str]:
    index = chunk.get("chunk_index")
    if isinstance(index, int):
        return (0, index)
    if isinstance(index, str) and index.isdigit():
        return (0, int(index))
    return (1, str(index or ""))


class KnowledgeBaseService:
    """Read the existing Chroma collection and reuse the configured retriever."""

    def __init__(self) -> None:
        self.collection = retrieval_service.collection

    def _all_metadata(self) -> tuple[list[str], list[Any]]:
        collection_data = self.collection.get(include=["metadatas"])
        ids = collection_data.get("ids") or []
        metadata = collection_data.get("metadatas") or []
        return ids, metadata

    def list_documents(self) -> KnowledgeDocumentListResponse:
        ids, metadata_rows = self._all_metadata()
        grouped: dict[str, list[Any]] = defaultdict(list)

        for index, metadata in enumerate(metadata_rows):
            name = _source_name(metadata)
            if name:
                grouped[name].append(metadata)
            elif index < len(ids):
                grouped["Unlabeled source"].append(metadata)

        documents = [
            KnowledgeDocumentSummary(
                name=name,
                chunk_count=len(rows),
                metadata_fields=_metadata_fields(rows),
            )
            for name, rows in sorted(grouped.items(), key=lambda item: item[0].lower())
        ]
        return KnowledgeDocumentListResponse(documents=documents, total=len(documents))

    def get_document(
        self,
        document_name: str,
        offset: int = 0,
        limit: int = 20,
    ) -> KnowledgeDocumentDetail | None:
        name = _safe_filename(document_name)
        if name != document_name:
            return None

        _, metadata_rows = self._all_metadata()
        document_metadata = [
            metadata
            for metadata in metadata_rows
            if _source_name(metadata) == name
        ]
        raw_sources = {
            metadata.get(key)
            for metadata in document_metadata
            if isinstance(metadata, dict)
            for key in _SOURCE_KEYS
            if isinstance(metadata.get(key), str)
        }
        if not raw_sources:
            return None

        filters = [
            {key: {"$in": sorted(raw_sources)}}
            for key in _SOURCE_KEYS
            if any(
                isinstance(metadata, dict) and isinstance(metadata.get(key), str)
                for metadata in document_metadata
            )
        ]
        where = filters[0] if len(filters) == 1 else {"$or": filters}

        matching = self.collection.get(
            where=where,
            include=["documents", "metadatas"],
        )
        all_documents = matching.get("documents") or []
        all_metadata = matching.get("metadatas") or []
        chunks = []
        for content, metadata in zip(all_documents, all_metadata):
            if _source_name(metadata) != name or not isinstance(content, str):
                continue
            clean_metadata = _safe_metadata(metadata)
            chunk_index = clean_metadata.get("chunk_index")
            chunks.append({
                "chunk_index": chunk_index if isinstance(chunk_index, (int, str)) else None,
                "content": content,
                "metadata": clean_metadata,
            })

        chunks.sort(key=_chunk_sort_key)
        return KnowledgeDocumentDetail(
            name=name,
            chunk_count=len(chunks),
            metadata_fields=_metadata_fields(document_metadata),
            chunks=[
                KnowledgeChunk(**chunk)
                for chunk in chunks[offset:offset + limit]
            ],
            offset=offset,
            limit=limit,
        )

    def get_stats(self) -> KnowledgeBaseStats:
        ids, metadata_rows = self._all_metadata()
        document_names = {
            name for metadata in metadata_rows
            if (name := _source_name(metadata)) is not None
        }
        return KnowledgeBaseStats(
            document_count=len(document_names),
            chunk_count=len(ids),
            metadata_fields=_metadata_fields(metadata_rows),
        )

    def search(self, query: str, top_k: int) -> KnowledgeSearchResponse:
        if self.collection.count() == 0:
            return KnowledgeSearchResponse(query=query, results=[], total=0)

        retrieved = retrieval_service.retrieve_documents(
            query=query,
            top_k=top_k,
        )
        results = []
        for item in retrieved:
            metadata = item.get("metadata")
            if not isinstance(metadata, dict):
                metadata = {}
            source = _source_name(metadata)
            content = item.get("content") or item.get("page_content")
            if not source or not isinstance(content, str):
                continue

            score = item.get("final_score")
            chunk_index = metadata.get("chunk_index")
            if chunk_index is None:
                chunk_index = metadata.get("chunk_id")
            results.append(KnowledgeSearchResult(
                source=source,
                chunk_index=(
                    chunk_index
                    if isinstance(chunk_index, (int, str))
                    else None
                ),
                content=content,
                score=float(score) if isinstance(score, (int, float)) else None,
                metadata=_safe_metadata(metadata),
            ))
        return KnowledgeSearchResponse(
            query=query,
            results=results,
            total=len(results),
        )


knowledge_base_service = KnowledgeBaseService()
