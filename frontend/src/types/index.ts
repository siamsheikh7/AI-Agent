export interface Activity {
  id: string;
  type: string;
  date: string;
  time: string;
  status: 'Completed' | 'Pending' | 'Failed';
}

export interface AssistantSource {
  source: string;
  chunk_index: string | number;
}

export interface AssistantRequest {
  question: string;
  patient_data: Record<string, unknown> | null;
}

export interface AssistantResponse {
  question: string;
  intent?: string | null;
  answer: string;
  sources: AssistantSource[];
  status: string;
  generation_time_ms?: number | null;
  timings_ms?: Record<string, number>;
}

export interface PredictionRequest {
  age?: number | null;
  bp?: number | null;
  sg?: number | null;
  al?: number | null;
  su?: number | null;
  bgr?: number | null;
  bu?: number | null;
  sc?: number | null;
  sod?: number | null;
  pot?: number | null;
  hemo?: number | null;
  pcv?: number | null;
  wc?: number | null;
  rc?: number | null;
  rbc?: string | null;
  pc?: string | null;
  pcc?: string | null;
  ba?: string | null;
  htn?: string | null;
  dm?: string | null;
  cad?: string | null;
  appet?: string | null;
  pe?: string | null;
  ane?: string | null;
}

export interface PredictionResponse {
  prediction: string;
  ckd_probability: number;
  notckd_probability: number;
  disclaimer: string;
}

export type KnowledgeMetadataValue = string | number | boolean;

export interface KnowledgeDocumentSummary {
  name: string;
  chunk_count: number;
  metadata_fields: string[];
}

export interface KnowledgeDocumentListResponse {
  documents: KnowledgeDocumentSummary[];
  total: number;
}

export interface KnowledgeChunk {
  chunk_index: number | string | null;
  content: string;
  metadata: Record<string, KnowledgeMetadataValue>;
}

export interface KnowledgeDocumentDetail extends KnowledgeDocumentSummary {
  chunks: KnowledgeChunk[];
  offset: number;
  limit: number;
}

export interface KnowledgeBaseStats {
  document_count: number;
  chunk_count: number;
  metadata_fields: string[];
}

export interface KnowledgeSearchResult {
  source: string;
  chunk_index: number | string | null;
  content: string;
  score: number | null;
  metadata: Record<string, KnowledgeMetadataValue>;
}

export interface KnowledgeSearchResponse {
  query: string;
  results: KnowledgeSearchResult[];
  total: number;
}
