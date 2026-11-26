import { api } from './api';
import type {
  KnowledgeBaseStats,
  KnowledgeDocumentDetail,
  KnowledgeDocumentListResponse,
  KnowledgeSearchResponse,
} from '../types';

export async function getKnowledgeDocuments(): Promise<KnowledgeDocumentListResponse> {
  const { data } = await api.get<KnowledgeDocumentListResponse>('/api/v1/knowledge-base/documents');
  return data;
}

export async function getKnowledgeDocument(
  name: string,
  offset = 0,
  limit = 20,
): Promise<KnowledgeDocumentDetail> {
  const { data } = await api.get<KnowledgeDocumentDetail>(
    `/api/v1/knowledge-base/documents/${encodeURIComponent(name)}`,
    { params: { offset, limit } },
  );
  return data;
}

export async function searchKnowledgeBase(query: string, topK = 5): Promise<KnowledgeSearchResponse> {
  const { data } = await api.get<KnowledgeSearchResponse>('/api/v1/knowledge-base/search', {
    params: { q: query, top_k: topK },
  });
  return data;
}

export async function getKnowledgeBaseStats(): Promise<KnowledgeBaseStats> {
  const { data } = await api.get<KnowledgeBaseStats>('/api/v1/knowledge-base/stats');
  return data;
}
