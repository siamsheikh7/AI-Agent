import { api } from './api';
import type { AssistantRequest, AssistantResponse } from '../types';

export async function askAssistant(
  question: string,
  signal?: AbortSignal,
): Promise<AssistantResponse> {
  const request: AssistantRequest = { question, patient_data: null };
  const { data } = await api.post<AssistantResponse>(
    '/api/v1/agent/chat',
    request,
    { signal },
  );
  return data;
}
