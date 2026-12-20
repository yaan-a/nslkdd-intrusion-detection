#!/usr/bin/env python3
"""Draw the paper's figures from the saved results (no retraining).

Reads research/results/family_metrics.json and research/results/per_attack_recall.csv and writes
paper/figures/family_confusion.png and paper/figures/seen_unseen_recall.png.

Run from the repository root:  python paper/make_figures.py
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))
from analyze_attack_types import ATTACK_FAMILY  # noqa: E402

OUT = ROOT / "paper" / "figures"
OUT.mkdir(parents=True, exist_ok=True)

TEXT = "#191919"
TEXT_2 = "#666666"
GRID = "#e6e6e6"
BLUE = "#257de0"     # categorical slot 1: binary stacking model
ORANGE = "#f47230"   # categorical slot 2: family model
SEQ = ["#ffffff", "#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 8, "text.color": TEXT,
    "axes.labelcolor": TEXT, "xtick.color": TEXT_2, "ytick.color": TEXT_2,
    "axes.edgecolor": GRID, "axes.linewidth": 0.8, "savefig.dpi": 300,
})

metrics = json.loads((ROOT / "research" / "results" / "family_metrics.json").read_text())
official = metrics["official"]
labels = official["confusion_matrix"]["labels"]


def family_confusion():
    counts = np.array(official["confusion_matrix"]["matrix"])
    share = counts / counts.sum(axis=1, keepdims=True)
    cmap = matplotlib.colors.LinearSegmentedColormap.from_list("seq_blue", SEQ)
    fig, ax = plt.subplots(figsize=(3.4, 3.0))
    ax.imshow(share, cmap=cmap, vmin=0, vmax=1)
    for i in range(len(labels)):
        for j in range(len(labels)):
            dark = share[i, j] > 0.55
            ax.text(j, i, f"{share[i, j]:.0%}\n({counts[i, j]:,})", ha="center",
                    va="center", fontsize=6.3, color="#ffffff" if dark else TEXT)
    ax.set_xticks(range(len(labels)), labels)
    ax.set_yticks(range(len(labels)), [f"{l} (n={counts[i].sum():,})"
                                       for i, l in enumerate(labels)])
    ax.set_xlabel("Predicted family")
    ax.set_ylabel("True family")
    ax.tick_params(length=0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    fig.tight_layout()
    fig.savefig(OUT / "family_confusion.png", bbox_inches="tight")
    plt.close(fig)


def seen_unseen():
    binary = pd.read_csv(ROOT / "research" / "results" / "per_attack_recall.csv")
    seen_col = next(c for c in binary.columns if "train" in c.lower())
    binary["seen"] = binary[seen_col].astype(str).str.lower().isin(["true", "yes", "1"])
    fam_seen = official["recall_by_seen_type"]
    families = ["DoS", "Probe", "R2L", "U2R"]

    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.4), sharey=True)
    for ax, seen, title in ((axes[0], True, "Attack type seen in training"),
                            (axes[1], False, "Attack type not in training")):
        b_vals, f_vals, n_vals = [], [], []
        for fam in families:
            part = binary[(binary["family"] == fam) & (binary["seen"] == seen)]
            b_vals.append(100 * part["n_detected"].sum() / part["n_records"].sum())
            key = "seen_in_training" if seen else "not_in_training"
            f_vals.append(fam_seen[fam][key]["recall"])
            n_vals.append(int(part["n_records"].sum()))
        x = np.arange(len(families))
        w = 0.36
        for offset, vals, color, name in ((-w / 2 - 0.01, b_vals, BLUE, "Binary model: flagged as attack"),
                                          (w / 2 + 0.01, f_vals, ORANGE, "Family model: correct family")):
            bars = ax.bar(x + offset, vals, width=w, color=color, label=name, zorder=2)
            for bar, v in zip(bars, vals):
                ax.text(bar.get_x() + bar.get_width() / 2, v + 2, f"{v:.0f}%",
                        ha="center", va="bottom", fontsize=6.5, color=TEXT)
        ax.set_xticks(x, [f"{f}\nn={n:,}" for f, n in zip(families, n_vals)])
        ax.set_title(title, fontsize=8, color=TEXT, loc="left")
        ax.set_ylim(0, 112)
        ax.yaxis.grid(True, color=GRID, linewidth=0.6, zorder=0)
        ax.tick_params(length=0)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
    axes[0].set_ylabel("Recall on KDDTest+ (%)")
    handles, names = axes[0].get_legend_handles_labels()
    fig.legend(handles, names, loc="upper center", ncol=2, frameon=False,
               bbox_to_anchor=(0.5, 1.07), fontsize=7.5)
    fig.tight_layout()
    fig.savefig(OUT / "seen_unseen_recall.png", bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    family_confusion()
    seen_unseen()
    print(f"Wrote figures to {OUT}")
