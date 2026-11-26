
import json
from pathlib import Path
import logging

from fastapi import APIRouter, HTTPException

from app.schemas.prediction import (
    CKDPredictionRequest,
    CKDPredictionResponse
)

from app.services.ml_service import ckd_service


router = APIRouter(
    prefix="/api/v1/prediction",
    tags=["CKD Prediction"]
)
logger = logging.getLogger(__name__)

METRICS_PATH = Path(__file__).resolve().parents[3] / "models" / "evaluation_metrics.json"


@router.get("/model-info")
def get_model_info():
    """Return evaluation metrics and metadata for the trained CKD ML model."""
    if not METRICS_PATH.exists():
        raise HTTPException(status_code=404, detail="Model evaluation metrics not found.")
    try:
        with open(METRICS_PATH, "r", encoding="utf-8") as f:
            metrics = json.load(f)
        return {
            "status": "available",
            **metrics,
        }
    except Exception as error:
        logger.exception("Failed to read CKD model metadata.")
        raise HTTPException(
            status_code=503,
            detail="CKD model information is temporarily unavailable.",
        ) from error


@router.post("/predict", response_model=CKDPredictionResponse)
def predict_ckd(patient: CKDPredictionRequest):

    try:
        result = ckd_service.predict(
            patient.model_dump()
        )

        return {
            **result,
            "disclaimer": (
                "This prediction is for research and screening support "
                "only. It is not a medical diagnosis. Consult a qualified "
                "healthcare professional for clinical interpretation."
            )
        }

    except Exception as error:
        logger.exception("CKD prediction request failed.")
        raise HTTPException(
            status_code=503,
            detail="The CKD prediction service is temporarily unavailable.",
        )
