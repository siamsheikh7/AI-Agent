
from pathlib import Path
import json

import joblib
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    roc_curve,
    roc_auc_score,
    precision_recall_curve,
    average_precision_score
)
from sklearn.inspection import permutation_importance


# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = BASE_DIR / "data" / "processed" / "splits"
MODEL_PATH = BASE_DIR / "models" / "best_ckd_model.joblib"

REPORT_DIR = BASE_DIR / "reports" / "model_evaluation"
REPORT_DIR.mkdir(parents=True, exist_ok=True)


def evaluate_model():

    print("Loading trained model...")

    model = joblib.load(MODEL_PATH)

    X_train = pd.read_csv(DATA_DIR / "X_train.csv")
    X_test = pd.read_csv(DATA_DIR / "X_test.csv")

    y_train = pd.read_csv(DATA_DIR / "y_train.csv").squeeze()
    y_test = pd.read_csv(DATA_DIR / "y_test.csv").squeeze()

    # Predict
    predictions = model.predict(X_test)

    # Get CKD probability
    ckd_index = list(model.classes_).index("ckd")
    probabilities = model.predict_proba(X_test)[:, ckd_index]

    # Binary target: CKD = 1
    y_true = (y_test == "ckd").astype(int)

    # Metrics
    auc = roc_auc_score(y_true, probabilities)

    average_precision = average_precision_score(
        y_true,
        probabilities
    )

    report = classification_report(
        y_test,
        predictions,
        output_dict=True,
        zero_division=0
    )

    matrix = confusion_matrix(
        y_test,
        predictions,
        labels=["ckd", "notckd"]
    )

    tp, fn, fp, tn = matrix.ravel()
    sensitivity = tp / (tp + fn) if (tp + fn) else 0
    specificity = tn / (tn + fp) if (tn + fp) else 0

    print("\n===== MODEL EVALUATION =====")

    print("ROC-AUC:", auc)
    print("PR-AUC (Average Precision):", average_precision)
    print("CKD Sensitivity:", sensitivity)
    print("Specificity:", specificity)

    print("\nClassification Report:")
    print(classification_report(y_test, predictions))

    print("Confusion Matrix:")
    print(matrix)

    # Save metrics
    metrics = {
        "roc_auc": float(auc),
        "pr_auc": float(average_precision),
        "sensitivity": float(sensitivity),
        "specificity": float(specificity),
        "classification_report": report,
        "confusion_matrix": matrix.tolist()
    }

    with open(REPORT_DIR / "metrics.json", "w") as file:
        json.dump(metrics, file, indent=4)

    # ROC Curve
    fpr, tpr, _ = roc_curve(y_true, probabilities)

    plt.figure(figsize=(8, 6))
    plt.plot(
        fpr,
        tpr,
        label=f"ROC-AUC = {auc:.3f}"
    )
    plt.plot([0, 1], [0, 1], linestyle="--", label="Random Classifier")

    plt.xlabel("False Positive Rate")
    plt.ylabel("True Positive Rate")
    plt.title("CKD Model ROC Curve")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()

    plt.savefig(REPORT_DIR / "roc_curve.png", dpi=300)
    plt.close()

    # Confusion Matrix Heatmap
    plt.figure(figsize=(7, 5))

    sns.heatmap(
        matrix,
        annot=True,
        fmt="d",
        cmap="Blues",
        xticklabels=["CKD", "Not CKD"],
        yticklabels=["CKD", "Not CKD"]
    )

    plt.xlabel("Predicted Label")
    plt.ylabel("Actual Label")
    plt.title("CKD Confusion Matrix")
    plt.tight_layout()

    plt.savefig(REPORT_DIR / "confusion_matrix.png", dpi=300)
    plt.close()

    # Precision-Recall Curve
    precision, recall, _ = precision_recall_curve(
        y_true,
        probabilities
    )

    plt.figure(figsize=(8, 6))
    plt.plot(
        recall,
        precision,
        label=f"Average Precision = {average_precision:.3f}"
    )

    plt.xlabel("Recall")
    plt.ylabel("Precision")
    plt.title("CKD Precision-Recall Curve")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()

    plt.savefig(REPORT_DIR / "precision_recall_curve.png", dpi=300)
    plt.close()

    # Permutation Feature Importance
    # Uses training data for exploratory interpretation.
    print("\nCalculating permutation feature importance...")

    importance = permutation_importance(
        model,
        X_train,
        y_train,
        scoring="roc_auc",
        n_repeats=10,
        random_state=42,
        n_jobs=1
    )

    importance_df = pd.DataFrame({
        "feature": X_train.columns,
        "importance_mean": importance.importances_mean,
        "importance_std": importance.importances_std
    }).sort_values(
        by="importance_mean",
        ascending=False
    )

    importance_df.to_csv(
        REPORT_DIR / "feature_importance.csv",
        index=False
    )

    # Feature Importance Chart
    top_features = importance_df.head(15).sort_values(
        by="importance_mean"
    )

    plt.figure(figsize=(10, 7))

    plt.barh(
        top_features["feature"],
        top_features["importance_mean"],
        xerr=top_features["importance_std"]
    )

    plt.xlabel("Decrease in Training ROC-AUC")
    plt.ylabel("Features")
    plt.title("Top 15 CKD Feature Importance (Permutation)")
    plt.tight_layout()

    plt.savefig(
        REPORT_DIR / "feature_importance.png",
        dpi=300
    )
    plt.close()

    print("\n===== EVALUATION COMPLETED =====")
    print("Reports saved at:", REPORT_DIR)

    print("\nGenerated files:")
    print("- metrics.json")
    print("- roc_curve.png")
    print("- confusion_matrix.png")
    print("- precision_recall_curve.png")
    print("- feature_importance.csv")
    print("- feature_importance.png")


if __name__ == "__main__":
    evaluate_model()
