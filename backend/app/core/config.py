from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]

MODEL_PATH = BASE_DIR / "models" / "best_ckd_model.joblib"

APP_NAME = "CKD AI Agent"
APP_VERSION = "1.0.0"
API_PREFIX = "/api/v1"
