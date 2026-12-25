"""Arabic news claims: can a model judge a claim against its source without reading the source?

Data: ANS (Khouja, FEVER 2020; Apache 2.0): Arabic news titles (s1) paired with paraphrased or corrupted versions
(s2), each labelled agree / disagree / other (stance of s2 towards s1). Loaded from the authors' GitHub repository
(github.com/latynt/ans), with the Hugging Face copy `strombergnlp/ans-stance` as a fallback.

A verifier should compare the claim with the source. The same classifier (character 2-5-gram TF-IDF, logistic
regression), trained on the official train split and scored on the official test split, is given:
  majority      the most common label
  claim only    s2 alone (the source is hidden)
  source only   s1 alone
  pair          s1 and s2 together, plus word-overlap features between them
A claim-only score well above majority shows annotation cues in how the corrupted claims were written. A cue scan
lists the claim-side tokens most tied to "disagree" (for example negation words), and the claim-only model is
re-scored with those tokens removed.
"""

from __future__ import annotations

import argparse
import json
import os
import re

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix, hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score

SEED = 0
LABELS = {0: "disagree", 1: "agree", 2: "other"}
TOKEN = re.compile(r"\w+", re.UNICODE)
DIAC = re.compile(r"[ً-ْـ]")


def norm(s: str) -> str:
    s = DIAC.sub("", str(s))
    return re.sub("[إأآا]", "ا", s).replace("ى", "ي").replace("ة", "ه")


GITHUB = "https://raw.githubusercontent.com/latynt/ans/master/data/stance/{}.csv"


def load() -> dict:
    """ANS stance splits: the authors' GitHub repository first, then the Hugging Face copy."""
    try:
        return {
            k: pd.read_csv(GITHUB.format(f)) for k, f in (("train", "train"), ("validation", "dev"), ("test", "test"))
        }
    except Exception as e:  # noqa: BLE001
        print("GitHub download failed, trying Hugging Face:", e, flush=True)
    try:
        from datasets import load_dataset

        d = load_dataset("strombergnlp/ans-stance")
        return {k: d[k].to_pandas() for k in d}
    except Exception as e:  # noqa: BLE001
        print("datasets load failed, using the parquet export:", e, flush=True)
    import urllib.request

    try:
        with urllib.request.urlopen(
            "https://huggingface.co/api/datasets/strombergnlp/ans-stance/parquet", timeout=120
        ) as r:
            index = json.loads(r.read())
        cfg = next(iter(index.values()))
        return {k: pd.concat([pd.read_parquet(u) for u in v]) for k, v in cfg.items()}
    except Exception as e:  # noqa: BLE001
        print("parquet export failed, reading the raw CSV files:", e, flush=True)
    base = "https://huggingface.co/datasets/strombergnlp/ans-stance/resolve/main/ans_{}.csv"
    return {k: pd.read_csv(base.format(f)) for k, f in (("train", "train"), ("validation", "dev"), ("test", "test"))}


def prep(df: pd.DataFrame) -> pd.DataFrame:
    out = pd.DataFrame({"s1": df["s1"].map(norm), "s2": df["s2"].map(norm)})
    lab = df["stance"]
    out["label"] = lab.map(LABELS) if pd.api.types.is_numeric_dtype(lab) else lab.astype(str).str.strip().str.lower()
    return out


def overlap(df: pd.DataFrame) -> csr_matrix:
    f = []
    for a, b in zip(df.s1, df.s2):
        A, B = set(TOKEN.findall(a)), set(TOKEN.findall(b))
        j = len(A & B) / max(1, len(A | B))
        f.append([j, len(B - A) / max(1, len(B)), len(A - B) / max(1, len(A)), abs(len(a) - len(b)) / max(1, len(a))])
    return csr_matrix(np.array(f) * 3.0)


def fit_score(tr, te, inp: str, drop: set | None = None):
    ytr = tr.label.to_numpy()
    if inp == "majority":
        v, c = np.unique(ytr, return_counts=True)
        return np.full(len(te), v[np.argmax(c)])

    def txt(d, col):
        s = d[col]
        if drop:
            s = s.map(lambda x: " ".join(w for w in TOKEN.findall(x) if w not in drop))
        return s

    vec = lambda: TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), min_df=2, sublinear_tf=True)  # noqa: E731
    if inp in ("claim", "source"):
        col = "s2" if inp == "claim" else "s1"
        v = vec()
        Xtr = v.fit_transform(txt(tr, col))
        Xte = v.transform(txt(te, col))
    else:
        v1, v2 = vec(), vec()
        Xtr = hstack([v1.fit_transform(tr.s1), v2.fit_transform(tr.s2), overlap(tr)]).tocsr()
        Xte = hstack([v1.transform(te.s1), v2.transform(te.s2), overlap(te)]).tocsr()
    m = LogisticRegression(max_iter=3000, C=4.0, class_weight="balanced").fit(Xtr, ytr)
    return m.predict(Xte)


def cue_scan(tr: pd.DataFrame, k: int = 15) -> list:
    """Claim-side words most over-represented in 'disagree' claims and absent from their sources."""
    rows = []
    dis = tr[tr.label == "disagree"]
    rest = tr[tr.label != "disagree"]

    def rate(d, w):
        return np.mean([(w in TOKEN.findall(b)) and (w not in TOKEN.findall(a)) for a, b in zip(d.s1, d.s2)])

    vocab = pd.Series([w for b in dis.s2 for w in set(TOKEN.findall(b))]).value_counts()
    for w in vocab.index[:300]:
        r1, r0 = rate(dis, w), rate(rest, w)
        if r1 >= 0.02:
            rows.append(
                {
                    "word": w,
                    "added_in_disagree": float(r1),
                    "added_elsewhere": float(r0),
                    "ratio": float((r1 + 1e-3) / (r0 + 1e-3)),
                }
            )
    return sorted(rows, key=lambda r: -r["ratio"])[:k]


def boot(y, p, n=2000):
    rng = np.random.default_rng(SEED)
    idx = np.arange(len(y))
    v = []
    for _ in range(n):
        s = rng.choice(idx, len(idx))
        v.append(f1_score(y[s], p[s], average="macro"))
    return [float(np.quantile(v, 0.025)), float(np.quantile(v, 0.975))]


def run(splits: dict, out: str) -> dict:
    os.makedirs(out, exist_ok=True)
    tr = prep(pd.concat([splits[k] for k in splits if k in ("train", "validation")] or [splits["train"]]))
    te = prep(splits["test"])
    y = te.label.to_numpy()
    res = {
        "train": int(len(tr)),
        "test": int(len(te)),
        "test_label_share": {k: float((y == k).mean()) for k in sorted(set(y))},
        "results": {},
    }
    cues = cue_scan(tr)
    res["cues"] = cues
    for inp in ("majority", "source", "claim", "pair"):
        p = fit_score(tr, te, inp)
        res["results"][inp] = {
            "accuracy": float(accuracy_score(y, p)),
            "macro_f1": float(f1_score(y, p, average="macro")),
            "macro_f1_ci": boot(y, p),
            "per_label_f1": {k: float(f1_score(y, p, labels=[k], average="macro")) for k in sorted(set(y))},
        }
    top = {c["word"] for c in cues[:10]}
    p = fit_score(tr, te, "claim", drop=top)
    res["results"]["claim without top cue words"] = {
        "accuracy": float(accuracy_score(y, p)),
        "macro_f1": float(f1_score(y, p, average="macro")),
        "macro_f1_ci": boot(y, p),
        "removed": sorted(top),
    }
    for k, r in res["results"].items():
        print(f"{k:28s} acc {r['accuracy']:.3f} macro-F1 {r['macro_f1']:.3f}", flush=True)
    print("top cues:", [c["word"] for c in cues[:10]], flush=True)
    with open(os.path.join(out, "summary.json"), "w") as fh:
        json.dump(res, fh, indent=1, ensure_ascii=False)
    return res


def figure(res: dict, path: str):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    keys = list(res["results"])
    names = {
        "majority": "Majority",
        "source": "Source only",
        "claim": "Claim only",
        "pair": "Source + claim",
        "claim without top cue words": "Claim only,\ncue words removed",
    }
    v = [res["results"][k]["macro_f1"] for k in keys]
    ci = np.array([res["results"][k]["macro_f1_ci"] for k in keys])
    col = ["#9e9e9e", "#7cc47c", "#d62728", "#1f5fbf", "#f2c12e"]
    fig, ax = plt.subplots(figsize=(8.5, 4.2))
    ax.bar(
        range(len(keys)),
        v,
        color=col[: len(keys)],
        edgecolor="white",
        yerr=[np.array(v) - ci[:, 0], ci[:, 1] - np.array(v)],
        capsize=3,
    )
    ax.set_xticks(range(len(keys)))
    ax.set_xticklabels([names[k] for k in keys])
    ax.set_ylim(0, 1)
    ax.set_ylabel("Macro-F1 (95% CI)")
    ax.set_title(f"ANS Arabic claim stance, test n = {res['test']}")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=160)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="ans_study/results")
    a = ap.parse_args()
    s = load()
    print({k: len(v) for k, v in s.items()}, flush=True)
    res = run(s, a.out)
    figure(res, os.path.join(a.out, "ans_inputs.png"))


if __name__ == "__main__":
    main()
