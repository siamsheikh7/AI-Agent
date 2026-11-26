import { api } from './api';
import type { PredictionRequest, PredictionResponse } from '../types';

export interface PredictionModelInfo {
  status: string;
  selected_model: string;
  logistic_regression?: {
    cv_auc: number;
    test_auc: number;
    balanced_accuracy: number;
  };
  random_forest?: {
    cv_auc: number;
    test_auc: number;
    balanced_accuracy: number;
  };
}

export async function predictCkd(input: PredictionRequest): Promise<PredictionResponse> {
  const { data } = await api.post<PredictionResponse>('/api/v1/prediction/predict', input);
  return data;
}

export async function getPredictionModelInfo(): Promise<PredictionModelInfo> {
  const { data } = await api.get<PredictionModelInfo>('/api/v1/prediction/model-info');
  return data;
}
