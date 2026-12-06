#!/usr/bin/env python3
"""Create the record pool behind the web form's "Load random record" button.

Draws a fixed-seed sample of real KDDTest+ records, the same number from each
family (normal, DoS, Probe, R2L, U2R), so attacks the models handle badly
appear as often as easy ones. Each record keeps its true attack type and family
so the form can show them next to the prediction.

Writes  frontend/public/assets/random_samples.json

Records are public benchmark data, not personal data.
Run from the repository root:  python backend/make_random_samples.py
"""
import json
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent
REPO_ROOT = BACKEND_DIR.parent
sys.path.insert(0, str(BACKEND_DIR))
sys.path.insert(1, str(REPO_ROOT))

from analyze_attack_types import ATTACK_FAMILY  # noqa: E402
from inference import feature_names  # noqa: E402
from make_payload import load_test, to_python  # noqa: E402

PER_FAMILY = 40
SEED = 42
FAMILIES = ["normal", "DoS", "Probe", "R2L", "U2R"]
OUT = REPO_ROOT / "frontend" / "public" / "assets" / "random_samples.json"


def main():
    kept = feature_names()
    test = load_test()
    test["attack_type"] = test["class"].str.lower()
    test["family"] = test["attack_type"].map(
        lambda c: "normal" if c == "normal" else ATTACK_FAMILY[c])

    parts = [
        test[test["family"] == family].sample(
            n=min(PER_FAMILY, int((test["family"] == family).sum())),
            random_state=SEED)
        for family in FAMILIES
    ]
    samples = [
        {
            "attack_type": row["attack_type"],
            "family": row["family"],
            "values": [to_python(row[name]) for name in kept],
        }
        for part in parts
        for _, row in part.iterrows()
    ]

    OUT.write_text(json.dumps({
        "source": "KDDTest+ (NSL-KDD official test set)",
        "per_family": PER_FAMILY,
        "seed": SEED,
        "features": kept,
        "samples": samples,
    }, separators=(",", ":")), encoding="utf-8")
    print(f"Wrote {len(samples)} records to {OUT} "
          f"({OUT.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
