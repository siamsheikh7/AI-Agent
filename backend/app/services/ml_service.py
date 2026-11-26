
from pathlib import Path

import joblib
import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[2]
MODEL_PATH = BASE_DIR / "models" / "best_ckd_model.joblib"

NUMERIC_FEATURES = [
    "age", "bp", "sg", "al", "su", "bgr", "bu",
    "sc", "sod", "pot", "hemo", "pcv", "wc", "rc"
]

CATEGORICAL_FEATURES = [
    "rbc", "pc", "pcc", "ba", "htn",
    "dm", "cad", "appet", "pe", "ane"
]

FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES


class CKDModelService:

    def __init__(self):
        if not MODEL_PATH.exists():
            raise FileNotFoundError(
                f"Trained model not found: {MODEL_PATH}"
            )

        self.model = joblib.load(MODEL_PATH)

    def predict(self, patient_data: dict):

        cleaned_data = {}

        for feature in NUMERIC_FEATURES:
            cleaned_data[feature] = patient_data.get(feature)

        for feature in CATEGORICAL_FEATURES:
            value = patient_data.get(feature)

            if isinstance(value, str):
                value = value.strip().lower()

            cleaned_data[feature] = value

        input_df = pd.DataFrame(
            [cleaned_data],
            columns=FEATURES
        )

        predicted_class = self.model.predict(input_df)[0]

        probabilities = self.model.predict_proba(input_df)[0]

        ckd_index = list(self.model.classes_).index("ckd")

        ckd_probability = float(probabilities[ckd_index])

        return {
            "prediction": str(predicted_class),
            "ckd_probability": round(ckd_probability, 4),
            "notckd_probability": round(1 - ckd_probability, 4)
        }


ckd_service = CKDModelService()
