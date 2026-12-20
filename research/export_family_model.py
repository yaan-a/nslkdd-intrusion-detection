#!/usr/bin/env python3
"""Train the multiclass attack-family model and export a second bundle.

Classes: normal, DoS, Probe, R2L, U2R (mapping in analyze_attack_types.py).

Protocol: OFFICIAL. The model is trained on KDDTrain+ only. Nothing is tuned
on KDDTest+: the model settings below are fixed in advance, and KDDTest+ is
used once, for the final report.

Preprocessing is NOT refitted. The script loads the binary bundle
(ml-service/model/nslkdd_model.pkl) and reuses its label encoders, RobustScaler and 34
kept features, so the API turns one request into one feature vector and feeds
it to both models. The binary bundle is never modified.

Model: RandomForestClassifier with class_weight="balanced_subsample", because
U2R has 52 training rows against 67,343 normal rows. A single forest (not the
stacking ensemble) keeps the bundle small and allows feature-level inspection
later.

Two evaluations are written:
  1. "train_holdout": a stratified 80:20 split of KDDTrain+ (fit on 80%,
     evaluate on 20%). Attack types are shared between the two parts.
  2. "official": refit on all of KDDTrain+, evaluate on KDDTest+, which
     contains 17 attack types that never appear in training.

Outputs:
  ml-service/model/nslkdd_family_model.pkl     the family bundle used by the API
  research/results/family_metrics.json       both evaluations, per-class metrics
  research/results/family_confusion_official.csv

Run from the repository root:  python research/export_family_model.py
"""
import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score,
                             precision_recall_fscore_support)
from sklearn.model_selection import train_test_split

from analyze_attack_types import ATTACK_FAMILY

FAMILIES = ["normal", "DoS", "Probe", "R2L", "U2R"]


def to_family(attack_class):
    name = str(attack_class).strip().lower()
    if name == "normal":
        return "normal"
    if name not in ATTACK_FAMILY:
        raise SystemExit(f"Attack type '{attack_class}' has no family mapping. "
                         "Add it to ATTACK_FAMILY in analyze_attack_types.py.")
    return ATTACK_FAMILY[name]


def transform(frame, binary_bundle):
    """The binary bundle's preprocessing, applied to raw NSL-KDD rows."""
    data = frame.copy()
    for column in binary_bundle["categorical_columns"]:
        data[column] = binary_bundle["encoders"][column].transform(
            data[column].astype(str))
    names = list(binary_bundle["feature_names"])
    scaled = pd.DataFrame(binary_bundle["scaler"].transform(data[names]),
                          columns=names, index=data.index)
    return scaled[list(binary_bundle["kept_features"])].to_numpy(dtype=np.float32)


def build_model(seed):
    return RandomForestClassifier(
        n_estimators=200,
        class_weight="balanced_subsample",
        random_state=seed,
        n_jobs=-1,
    )


def evaluate(y_true, y_pred):
    precision, recall, f1, support = precision_recall_fscore_support(
        y_true, y_pred, labels=FAMILIES, zero_division=0)
    matrix = confusion_matrix(y_true, y_pred, labels=FAMILIES)
    return {
        "rows": int(len(y_true)),
        "accuracy": round(100 * accuracy_score(y_true, y_pred), 2),
        "macro_f1": round(100 * f1_score(y_true, y_pred, labels=FAMILIES,
                                         average="macro", zero_division=0), 2),
        "per_class": {
            family: {
                "precision": round(100 * float(precision[i]), 2),
                "recall": round(100 * float(recall[i]), 2),
                "f1": round(100 * float(f1[i]), 2),
                "support": int(support[i]),
            }
            for i, family in enumerate(FAMILIES)
        },
        "confusion_matrix": {
            "labels": FAMILIES,
            "rows_are": "true family",
            "columns_are": "predicted family",
            "matrix": matrix.tolist(),
        },
    }


def recall_by_seen(test, y_pred, train_types):
    """Recall per family, split by whether the attack type was in training."""
    frame = pd.DataFrame({
        "attack_type": test["class"].str.lower().to_numpy(),
        "true": test["family"].to_numpy(),
        "pred": y_pred,
    })
    frame = frame[frame["true"] != "normal"]
    frame["seen"] = frame["attack_type"].isin(train_types)
    out = {}
    for (family, seen), group in frame.groupby(["true", "seen"]):
        out.setdefault(family, {})["seen_in_training" if seen else "not_in_training"] = {
            "records": int(len(group)),
            "attack_types": int(group["attack_type"].nunique()),
            "recall": round(100 * float((group["pred"] == family).mean()), 2),
            "flagged_as_any_attack": round(
                100 * float((group["pred"] != "normal").mean()), 2),
        }
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--train", default="dataset/KDDTrain+.csv")
    parser.add_argument("--test", default="dataset/KDDTest+.csv")
    parser.add_argument("--binary-bundle", default="ml-service/model/nslkdd_model.pkl")
    parser.add_argument("--out", default="ml-service/model/nslkdd_family_model.pkl")
    parser.add_argument("--metrics-out", default="research/results/family_metrics.json")
    parser.add_argument("--confusion-out",
                        default="research/results/family_confusion_official.csv")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    binary_bundle = joblib.load(args.binary_bundle)
    train = pd.read_csv(args.train)
    test = pd.read_csv(args.test)
    for frame in (train, test):
        frame["family"] = frame["class"].map(to_family)

    X_train = transform(train, binary_bundle)
    X_test = transform(test, binary_bundle)
    y_train = train["family"].to_numpy()
    y_test = test["family"].to_numpy()

    # 1. Hold-out inside KDDTrain+ (no KDDTest+ rows involved).
    X_fit, X_hold, y_fit, y_hold = train_test_split(
        X_train, y_train, test_size=0.2, stratify=y_train, random_state=args.seed)
    holdout_model = build_model(args.seed).fit(X_fit, y_fit)
    holdout = evaluate(y_hold, holdout_model.predict(X_hold))
    del holdout_model

    # 2. Official protocol: all of KDDTrain+ -> KDDTest+.
    model = build_model(args.seed).fit(X_train, y_train)
    y_pred = model.predict(X_test)
    official = evaluate(y_test, y_pred)
    train_types = set(train["class"].str.lower())
    official["recall_by_seen_type"] = recall_by_seen(test, y_pred, train_types)

    metrics = {
        "model_name": "Random Forest attack-family model",
        "model_settings": {"n_estimators": 200,
                           "class_weight": "balanced_subsample",
                           "random_state": args.seed},
        "classes": FAMILIES,
        "training_class_counts": {f: int((y_train == f).sum()) for f in FAMILIES},
        "train_holdout": holdout,
        "official": official,
        "scikit_learn": sklearn.__version__,
    }

    bundle = {
        "model_name": "Random Forest attack-family model",
        "protocol": "official",
        "model": model,
        "classes": [str(c) for c in model.classes_],
        "kept_features": list(binary_bundle["kept_features"]),
        "preprocessing_from": "ml-service/model/nslkdd_model.pkl",
        "family_map": dict(ATTACK_FAMILY),
        "metrics": {"train_holdout": holdout, "official": official},
    }

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, out, compress=3)
    Path(args.metrics_out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.metrics_out).write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    pd.DataFrame(official["confusion_matrix"]["matrix"],
                 index=[f"true_{f}" for f in FAMILIES],
                 columns=[f"pred_{f}" for f in FAMILIES]
                 ).to_csv(args.confusion_out)

    print(json.dumps({k: metrics[k] for k in ("training_class_counts",)}, indent=2))
    for name, block in (("KDDTrain+ 80:20 hold-out", holdout),
                        ("Official KDDTest+", official)):
        print(f"\n{name}: accuracy {block['accuracy']}%, macro-F1 {block['macro_f1']}%")
        for family, row in block["per_class"].items():
            print(f"  {family:<7} P {row['precision']:6.2f}  R {row['recall']:6.2f}"
                  f"  F1 {row['f1']:6.2f}  n={row['support']}")
    print("\nOfficial recall by seen / unseen attack type:")
    print(json.dumps(official["recall_by_seen_type"], indent=2))
    print(f"\nSaved model:   {out.resolve()} ({out.stat().st_size / 1e6:.1f} MB)")
    print(f"Saved metrics: {Path(args.metrics_out).resolve()}")


if __name__ == "__main__":
    main()
