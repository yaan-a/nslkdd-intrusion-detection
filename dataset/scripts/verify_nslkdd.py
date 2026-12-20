#!/usr/bin/env python3
"""
Sanity-check dataset/KDDTrain+.csv and dataset/KDDTest+.csv against NSL-KDD's known,
published statistics. If any of these checks fail, you likely downloaded a
different/partial version of the dataset (e.g. the 20% subset, or a
Kaggle mirror with a different row count) -- stop and investigate before
building anything on top of it.

Usage:
    python dataset/scripts/verify_nslkdd.py
"""
from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parents[1]

# Published NSL-KDD statistics (Tavallaee et al. 2009; widely reported figures)
EXPECTED = {
    "KDDTrain+.csv": {"rows": 125_973, "cols": 43},
    "KDDTest+.csv": {"rows": 22_544, "cols": 43},
}


def check(name, expected_rows, expected_cols):
    path = DATA_DIR / name
    if not path.exists():
        print(f"[MISSING] {name} not found at {path.resolve()}")
        return

    df = pd.read_csv(path)
    ok = True
    print(f"\n--- {name} ---")

    # 1. Shape
    if df.shape[0] == expected_rows:
        print(f"[OK]  row count = {df.shape[0]:,} (matches published {expected_rows:,})")
    else:
        print(f"[MISMATCH] row count = {df.shape[0]:,}  expected {expected_rows:,}")
        ok = False

    if df.shape[1] == expected_cols:
        print(f"[OK]  column count = {df.shape[1]} (matches published {expected_cols})")
    else:
        print(f"[MISMATCH] column count = {df.shape[1]}  expected {expected_cols}")
        ok = False

    # 2. No missing values (NSL-KDD has none by design)
    n_missing = df.isna().sum().sum()
    if n_missing == 0:
        print("[OK]  no missing values")
    else:
        print(f"[MISMATCH] found {n_missing} missing values (should be 0)")
        ok = False

    # 3. protocol_type should only ever be tcp / udp / icmp
    protos = set(df["protocol_type"].unique())
    if protos == {"tcp", "udp", "icmp"}:
        print(f"[OK]  protocol_type categories = {sorted(protos)}")
    else:
        print(f"[MISMATCH] protocol_type categories = {sorted(protos)} (expected tcp/udp/icmp)")
        ok = False

    # 4. class label distribution -- just report it, since the two files are
    #    NOT expected to match each other (see note below)
    print("class label counts (top 10):")
    print(df["class"].value_counts().head(10).to_string())
    print(f"  ({df['class'].nunique()} distinct classes total in this file)")

    # 5. difficulty_level should be a small positive integer range
    lvl_min, lvl_max = df["difficulty_level"].min(), df["difficulty_level"].max()
    print(f"difficulty_level range: {lvl_min}-{lvl_max}")

    print("RESULT:", "ALL CHECKS OK" if ok else "SOME CHECKS FAILED -- see MISMATCH lines above")


def main():
    for name, spec in EXPECTED.items():
        check(name, spec["rows"], spec["cols"])

    print(
        "\nNote: KDDTest+.csv is EXPECTED to contain several attack types that never "
        "appear in KDDTrain+.csv (NSL-KDD was deliberately built this way, to test "
        "whether models generalize to unseen attacks -- it's not a conversion bug)."
    )


if __name__ == "__main__":
    main()
