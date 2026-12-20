#!/usr/bin/env python3
"""
Convert NSL-KDD's raw .txt files (KDDTrain+.txt, KDDTest+.txt) into proper
headered CSVs. The .txt files are already comma-separated -- they are just
missing a header row and use a .txt extension. This script adds the 43
official column names (41 features + class label + difficulty level) and
writes real .csv files.

Usage:
    python dataset/scripts/convert_nslkdd.py

Expects:
    dataset/KDDTrain+.txt
    dataset/KDDTest+.txt

Produces:
    dataset/KDDTrain+.csv
    dataset/KDDTest+.csv
"""
from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parents[1]

# Official 41 NSL-KDD feature names, in order, plus the two trailing columns
# ("class" = attack label or "normal"; "difficulty_level" = a KDD-assigned
# difficulty score for that row, not a feature to train on).
COLUMNS = [
    "duration", "protocol_type", "service", "flag", "src_bytes", "dst_bytes",
    "land", "wrong_fragment", "urgent", "hot", "num_failed_logins",
    "logged_in", "num_compromised", "root_shell", "su_attempted", "num_root",
    "num_file_creations", "num_shells", "num_access_files", "num_outbound_cmds",
    "is_host_login", "is_guest_login", "count", "srv_count", "serror_rate",
    "srv_serror_rate", "rerror_rate", "srv_rerror_rate", "same_srv_rate",
    "diff_srv_rate", "srv_diff_host_rate", "dst_host_count", "dst_host_srv_count",
    "dst_host_same_srv_rate", "dst_host_diff_srv_rate",
    "dst_host_same_src_port_rate", "dst_host_srv_diff_host_rate",
    "dst_host_serror_rate", "dst_host_srv_serror_rate", "dst_host_rerror_rate",
    "dst_host_srv_rerror_rate", "class", "difficulty_level",
]  # 43 columns total


def convert(txt_path: Path, csv_path: Path):
    if not txt_path.exists():
        raise SystemExit(f"Missing input file: {txt_path.resolve()}")
    df = pd.read_csv(txt_path, names=COLUMNS)
    print(f"{txt_path.name}: loaded {df.shape[0]:,} rows x {df.shape[1]} columns")
    df.to_csv(csv_path, index=False)
    print(f"  -> wrote {csv_path.resolve()}")


def main():
    convert(DATA_DIR / "KDDTrain+.txt", DATA_DIR / "KDDTrain+.csv")
    convert(DATA_DIR / "KDDTest+.txt", DATA_DIR / "KDDTest+.csv")
    print("\nDone. Now run verify_nslkdd.py to sanity-check the output.")


if __name__ == "__main__":
    main()
