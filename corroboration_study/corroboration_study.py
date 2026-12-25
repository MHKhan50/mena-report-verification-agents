"""Does surface similarity count a contradiction as corroboration?

Data: ANS stance (Khouja, FEVER 2020; Apache 2.0): Arabic news titles (s1) paired with a paraphrase that agrees, a
corrupted version that disagrees, or an unrelated "other" claim (s2). Official splits; agree and disagree pairs only
for the main analysis (the "other" class has 7 test pairs).

1. Similarity: character n-gram cosine between s1 and s2 (``mena_verify.similarity``), fitted on the train titles.
   How well does it separate agree from disagree pairs (AUROC)?
2. Similarity-only corroboration: a pair counts as corroboration when similarity >= t, with t set on train+dev so
   that 90% of agreeing pairs are matched. What share of disagreeing test pairs is then counted as corroboration?
3. Stance-gated corroboration: the same rule, but a pair also has to be classified "agree" by a stance classifier
   trained on train+dev (character n-grams of source and claim plus overlap features, from ``ans_study``).
Intervals: bootstrap over test pairs (2,000 resamples).
"""

from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "ans_study"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import ans_study as an  # noqa: E402
from mena_verify.similarity import ClaimSimilarity  # noqa: E402

BLUE, YELLOW, RED, GREEN = "#1f4e9c", "#e8b100", "#c8102e", "#7bc96f"


def threshold_for_recall(sim: np.ndarray, target: float = 0.9) -> float:
    """Largest t such that at least ``target`` of the given (agreeing) pairs have sim >= t."""
    return float(np.quantile(sim, 1 - target))


def boot_rate(x: np.ndarray, n: int = 2000, seed: int = 0) -> list:
    rng = np.random.default_rng(seed)
    m = x[rng.integers(0, len(x), (n, len(x)))].mean(1)
    return [float(np.quantile(m, 0.025)), float(np.quantile(m, 0.975))]


def run(splits: dict, out: str, recall: float = 0.9) -> dict:
    os.makedirs(out, exist_ok=True)
    tr = an.prep(pd.concat([splits[k] for k in splits if k in ("train", "validation")]))
    te = an.prep(splits["test"])
    sim_model = ClaimSimilarity().fit(list(tr.s1) + list(tr.s2))
    tr["sim"] = sim_model.pairwise(tr.s1, tr.s2)
    te["sim"] = sim_model.pairwise(te.s1, te.s2)
    t = threshold_for_recall(tr.loc[tr.label == "agree", "sim"].to_numpy(), recall)
    stance_pred = an.fit_score(tr, te, "pair")
    te["stance_agree"] = stance_pred == "agree"
    ad = te[te.label.isin(["agree", "disagree"])].copy()
    y = (ad.label == "agree").to_numpy()
    sim_match = (ad.sim >= t).to_numpy()
    gated = sim_match & ad.stance_agree.to_numpy()
    res = {
        "train_pairs": int(len(tr)),
        "test_pairs": int(len(te)),
        "test_agree": int(y.sum()),
        "test_disagree": int((~y).sum()),
        "similarity_auroc_agree_vs_disagree": float(roc_auc_score(y, ad.sim)),
        "median_similarity": {k: float(ad.loc[ad.label == k, "sim"].median()) for k in ("agree", "disagree")},
        "threshold": t,
        "target_recall": recall,
        "similarity_only": {
            "agree_counted": float(sim_match[y].mean()),
            "agree_counted_ci": boot_rate(sim_match[y]),
            "disagree_counted_as_corroboration": float(sim_match[~y].mean()),
            "disagree_counted_ci": boot_rate(sim_match[~y]),
        },
        "stance_gated": {
            "agree_counted": float(gated[y].mean()),
            "agree_counted_ci": boot_rate(gated[y]),
            "disagree_counted_as_corroboration": float(gated[~y].mean()),
            "disagree_counted_ci": boot_rate(gated[~y]),
        },
    }
    with open(os.path.join(out, "summary.json"), "w") as fh:
        json.dump(res, fh, indent=1)
    figure(ad, res, os.path.join(out, "corroboration.png"))
    print(json.dumps(res, indent=1))
    return res


def figure(ad: pd.DataFrame, res: dict, path: str) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
    bins = np.linspace(0, 1, 26)
    axes[0].hist(
        ad.loc[ad.label == "disagree", "sim"], bins=bins, color=RED, histtype="step", lw=2, label="disagree (corrupted)"
    )
    axes[0].hist(
        ad.loc[ad.label == "agree", "sim"], bins=bins, color=GREEN, histtype="step", lw=2, label="agree (paraphrase)"
    )
    axes[0].axvline(res["threshold"], color=BLUE, ls="--", lw=1.5, label=f"match threshold {res['threshold']:.2f}")
    axes[0].set_xlabel("similarity between source and claim")
    axes[0].set_ylabel("test pairs")
    axes[0].set_title(f"AUROC agree vs disagree: {res['similarity_auroc_agree_vs_disagree']:.2f}", fontsize=10)
    axes[0].legend(frameon=False, fontsize=8)
    names = ["similarity only", "similarity + stance gate"]
    keys = ["similarity_only", "stance_gated"]
    x = np.arange(2)
    for off, (k2, c, lab) in zip(
        (-0.18, 0.18),
        (
            ("agree_counted", GREEN, "agreeing pairs counted"),
            ("disagree_counted_as_corroboration", RED, "contradictions counted as corroboration"),
        ),
    ):
        v = [res[k][k2] * 100 for k in keys]
        ci_key = "agree_counted_ci" if k2 == "agree_counted" else "disagree_counted_ci"
        ci = np.array([res[k][ci_key] for k in keys]) * 100
        axes[1].bar(
            x + off, v, width=0.36, color=c, label=lab, yerr=[np.array(v) - ci[:, 0], ci[:, 1] - np.array(v)], capsize=3
        )
        for xi, vi, top in zip(x + off, v, ci[:, 1]):
            axes[1].text(xi, top + 2, f"{vi:.0f}%", ha="center", fontsize=8)
    axes[1].set_xticks(x, names)
    axes[1].set_ylim(0, 110)
    axes[1].set_ylabel("share of test pairs (%)")
    axes[1].legend(frameon=False, fontsize=8, loc="upper right")
    for ax in axes:
        ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default="corroboration_study/results")
    a = ap.parse_args()
    run(an.load(), a.out)


if __name__ == "__main__":
    main()
