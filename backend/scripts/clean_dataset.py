
from pathlib import Path
import pandas as pd

# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent
RAW_FILE = BASE_DIR / "data" / "raw" / "kidney_disease.csv"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
OUTPUT_FILE = PROCESSED_DIR / "kidney_disease_cleaned.csv"


def clean_dataset():
    print("Loading CKD dataset...")

    df = pd.read_csv(RAW_FILE)

    print("Original dataset shape:", df.shape)

    # Remove unnecessary ID column
    df = df.drop(columns=["id"], errors="ignore")

    # Clean whitespace from string columns
    for col in df.select_dtypes(include=["str", "object"]).columns:
        df[col] = df[col].str.strip()

    # Normalize target labels
    df["classification"] = df["classification"].str.lower()

    # Convert numeric columns stored as strings
    numeric_columns = ["pcv", "wc", "rc"]

    for col in numeric_columns:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # Convert invalid target values to missing
    df.loc[
        ~df["classification"].isin(["ckd", "notckd"]),
        "classification"
    ] = pd.NA

    # Remove rows with missing target
    df = df.dropna(subset=["classification"])

    # Create processed directory
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    # Save cleaned dataset
    df.to_csv(OUTPUT_FILE, index=False)

    print("\nCleaning completed successfully!")
    print("Cleaned dataset shape:", df.shape)
    print("Missing values:\n", df.isnull().sum())
    print("\nTarget distribution:\n", df["classification"].value_counts())
    print("\nSaved to:", OUTPUT_FILE)


if __name__ == "__main__":
    clean_dataset()
