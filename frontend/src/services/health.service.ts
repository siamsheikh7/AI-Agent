import { api } from './api';

export interface SystemHealth {
  status: 'healthy' | 'degraded';
  timestamp: string;
  services: {
    retrieval: {
      status: string;
      document_count: number;
      has_reranker: boolean;
    };
    knowledge_base: {
      status: string;
      chunk_count: number;
    };
    ml_prediction: {
      status: string;
    };
  };
}

export async function getSystemHealth(): Promise<SystemHealth> {
  const { data } = await api.get<SystemHealth>('/api/v1/health');
  return data;
}
