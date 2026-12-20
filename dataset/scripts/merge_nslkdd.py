#!/usr/bin/env python3
"""Merge the NSL-KDD train and test CSV files with provenance metadata."""
from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parents[1]
TRAIN_PATH = DATA_DIR / "KDDTrain+.csv"
TEST_PATH = DATA_DIR / "KDDTest+.csv"
OUTPUT_PATH = DATA_DIR / "NSL-KDD_merged.csv"


def load_csv(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise SystemExit(f"Missing input file: {path.resolve()}")
    return pd.read_csv(path)


def main():
    train = load_csv(TRAIN_PATH)
    test = load_csv(TEST_PATH)

    if list(train.columns) != list(test.columns):
        raise SystemExit(
            "Column mismatch: KDDTrain+.csv and KDDTest+.csv must have "
            "identical column names in identical order."
        )

    train = train.copy()
    test = test.copy()
    train["source_file"] = "train"
    test["source_file"] = "test"
    merged = pd.concat([train, test], ignore_index=True)

    expected_rows = len(train) + len(test)
    if len(merged) != expected_rows:
        raise SystemExit(
            f"Merge verification failed: expected {expected_rows:,} rows, "
            f"got {len(merged):,}."
        )

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    merged.to_csv(OUTPUT_PATH, index=False)

    saved = pd.read_csv(OUTPUT_PATH)
    if len(saved) != expected_rows:
        raise SystemExit(
            f"Save verification failed: expected {expected_rows:,} rows, "
            f"got {len(saved):,}."
        )

    print(f"Saved: {OUTPUT_PATH.resolve()}")
    print(f"Total rows: {len(saved):,}")
    print(f"Columns: {len(saved.columns):,}")
    print("Rows by source_file:")
    print(saved["source_file"].value_counts().to_string())
    print("Class value counts:")
    print(saved["class"].value_counts().to_string())


if __name__ == "__main__":
    main()
