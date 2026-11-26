
from pathlib import Path
import json

import joblib
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier

from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    roc_auc_score,
    balanced_accuracy_score
)


# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = BASE_DIR / "data" / "processed" / "splits"
MODEL_DIR = BASE_DIR / "models"

MODEL_DIR.mkdir(parents=True, exist_ok=True)


# Feature definitions
NUMERICAL_FEATURES = [
    "age", "bp", "sg", "al", "su",
    "bgr", "bu", "sc", "sod", "pot",
    "hemo", "pcv", "wc", "rc"
]

CATEGORICAL_FEATURES = [
    "rbc", "pc", "pcc", "ba", "htn",
    "dm", "cad", "appet", "pe", "ane"
]


def load_data():

    X_train = pd.read_csv(DATA_DIR / "X_train.csv")
    X_test = pd.read_csv(DATA_DIR / "X_test.csv")

    y_train = pd.read_csv(DATA_DIR / "y_train.csv").squeeze()
    y_test = pd.read_csv(DATA_DIR / "y_test.csv").squeeze()

    return X_train, X_test, y_train, y_test


def create_preprocessor():

    numerical_pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler())
    ])

    categorical_pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("encoder", OneHotEncoder(handle_unknown="ignore"))
    ])

    preprocessor = ColumnTransformer([
        ("numerical", numerical_pipeline, NUMERICAL_FEATURES),
        ("categorical", categorical_pipeline, CATEGORICAL_FEATURES)
    ])

    return preprocessor


def train_models():

    print("Loading training and testing data...")

    X_train, X_test, y_train, y_test = load_data()

    print("Training samples:", len(X_train))
    print("Testing samples:", len(X_test))

    models = {
        "logistic_regression": LogisticRegression(
            max_iter=2000,
            class_weight="balanced",
            random_state=42
        ),

        "random_forest": RandomForestClassifier(
            n_estimators=300,
            class_weight="balanced",
            random_state=42
        )
    }

    cv = StratifiedKFold(
        n_splits=5,
        shuffle=True,
        random_state=42
    )

    results = {}

    for name, model in models.items():

        print(f"\n===== {name.upper()} =====")

        pipeline = Pipeline([
            ("preprocessor", create_preprocessor()),
            ("classifier", model)
        ])

        # Cross-validation using training data only
        cv_scores = cross_val_score(
            pipeline,
            X_train,
            y_train,
            cv=cv,
            scoring="roc_auc"
        )

        print("CV ROC-AUC scores:", cv_scores)
        print("Mean CV ROC-AUC:", cv_scores.mean())

        # Fit using complete training data
        pipeline.fit(X_train, y_train)

        # Evaluate on unseen test data
        predictions = pipeline.predict(X_test)
        ckd_index = list(pipeline.classes_).index("ckd")
        probabilities = pipeline.predict_proba(X_test)[:, ckd_index]
        auc = roc_auc_score(
             (y_test == "ckd").astype(int),
               probabilities
       )

        auc = roc_auc_score(
            (y_test == "ckd").astype(int),
            probabilities
        )

        balanced_acc = balanced_accuracy_score(
            y_test,
            predictions
        )

        print("\nTest ROC-AUC:", auc)
        print("Balanced Accuracy:", balanced_acc)

        print("\nClassification Report:")
        print(classification_report(y_test, predictions))

        print("Confusion Matrix:")
        print(confusion_matrix(
            y_test,
            predictions,
            labels=["ckd", "notckd"]
        ))

        results[name] = {
            "pipeline": pipeline,
            "cv_auc": float(cv_scores.mean()),
            "test_auc": float(auc),
            "balanced_accuracy": float(balanced_acc)
        }

    # Select model using training cross-validation only
    best_name = max(
        results,
        key=lambda name: results[name]["cv_auc"]
    )

    best_model = results[best_name]["pipeline"]

    # Save best pipeline
    model_path = MODEL_DIR / "best_ckd_model.joblib"
    joblib.dump(best_model, model_path)

    # Save evaluation results
    metrics = {
        name: {
            "cv_auc": result["cv_auc"],
            "test_auc": result["test_auc"],
            "balanced_accuracy": result["balanced_accuracy"]
        }
        for name, result in results.items()
    }

    metrics["selected_model"] = best_name

    with open(MODEL_DIR / "evaluation_metrics.json", "w") as file:
        json.dump(metrics, file, indent=4)

    print("\n===== MODEL TRAINING COMPLETED =====")
    print("Selected model:", best_name)
    print("Saved model:", model_path)


if __name__ == "__main__":
    train_models()
