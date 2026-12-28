"""Brief a folder of reports: one text file per source, claims compared across sources.

    python -m mena_verify.brief reports/ [--out brief.md] [--threshold 0.45]

Each file is one source (the file name is the source name). Sentences are claims. The brief lists every claim
with its status: corroborated (two or more independent origins) or single-origin, and disputed when another
source matches it but negates it, or reports a **different number** for the same event (casualties, dates and
amounts are where reports most often differ). Near-identical wire copy counts as one origin.

The stance check is the study's rule of thumb (negation words in English and Arabic), not a trained model, so the
brief states that. It compares reports; it does not say which source is right.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path
from typing import Dict, List

from .agents import ClaimAgent, CompareAgent

NEGATION = (
    "not",
    "no",
    "never",
    "did not",
    "didn't",
    "denied",
    "denies",
    "لا",
    "لم",
    "لن",
    "ليس",
    "نفى",
    "تنفي",
    "دون",
)
DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
NUM = re.compile(r"\d+(?:[.,]\d+)?")
SPLIT = re.compile(r"(?<=[.!?؟。])\s+|\n+")


def numbers(s: str) -> set:
    return {n.replace(",", "") for n in NUM.findall(s.translate(DIGITS))}


def negated(s: str) -> bool:
    return any(f" {w} " in f" {s.lower()} " for w in NEGATION)


def stance(a: str, b: str) -> bool:
    """Agree unless exactly one is negated, or both give numbers and the numbers differ."""
    if negated(a) != negated(b):
        return False
    na, nb = numbers(a), numbers(b)
    return not (na and nb and na != nb)


def read_folder(folder) -> List[Dict[str, str]]:
    out = []
    for f in sorted(Path(folder).glob("*.txt")):
        for s in SPLIT.split(f.read_text(encoding="utf-8")):
            if len(s.split()) >= 4:
                out.append({"source": f.stem, "claim": s.strip()})
    return out


def brief(folder, threshold: float = 0.45) -> str:
    claims = ClaimAgent().run(read_folder(folder))
    fs = CompareAgent(threshold=threshold, stance=stance).run(claims)
    order = {"corroborated": 0, "corroborated, disputed": 1, "single-origin, disputed": 2, "single-origin": 3}
    fs.sort(key=lambda f: (order.get(f.status, 9), -f.independent_origins))
    srcs = sorted({c["source"] for c in claims})
    out = [
        f"# Report comparison: {len(srcs)} sources, {len(claims)} claims",
        "",
        "| Status | Claim | Sources | Independent origins | Disputed by |",
        "|---|---|---|---|---|",
    ]
    for f in fs:
        out.append(
            f"| {f.status} | {f.claim.replace('|', '/')} | {', '.join(f.sources)} | {f.independent_origins} | "
            f"{', '.join(f.contradicted_by) or '-'} |"
        )
    out += [
        "",
        "Disputes are found by a simple rule (one claim negated, or different numbers for the same event), "
        "not a trained stance model; check each one. This compares reports; it does not decide which is true.",
    ]
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(prog="mena_verify.brief")
    ap.add_argument("folder")
    ap.add_argument("--out")
    ap.add_argument("--threshold", type=float, default=0.45)
    a = ap.parse_args(argv)
    md = brief(a.folder, a.threshold)
    if a.out:
        Path(a.out).write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
