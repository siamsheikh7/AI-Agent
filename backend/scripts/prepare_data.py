
from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split


# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_FILE = BASE_DIR / "data" / "processed" / "kidney_disease_cleaned.csv"

OUTPUT_DIR = BASE_DIR / "data" / "processed" / "splits"


def prepare_data():

    print("Loading cleaned CKD dataset...")

    df = pd.read_csv(INPUT_FILE)

    # Separate features and target
    X = df.drop(columns=["classification"])
    y = df["classification"]

    print("\nDataset shape:", df.shape)

    # Split dataset: 80% training, 20% testing
    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.20,
        random_state=42,
        stratify=y
    )

    # Create output directory
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Save training and testing data
    X_train.to_csv(OUTPUT_DIR / "X_train.csv", index=False)
    X_test.to_csv(OUTPUT_DIR / "X_test.csv", index=False)

    y_train.to_csv(OUTPUT_DIR / "y_train.csv", index=False)
    y_test.to_csv(OUTPUT_DIR / "y_test.csv", index=False)

    print("\n===== DATA SPLIT COMPLETED =====")

    print("Training samples:", len(X_train))
    print("Testing samples:", len(X_test))

    print("\nTraining target distribution:")
    print(y_train.value_counts())

    print("\nTesting target distribution:")
    print(y_test.value_counts())

    print("\nSaved files:")
    print(OUTPUT_DIR)


if __name__ == "__main__":
    prepare_data()
