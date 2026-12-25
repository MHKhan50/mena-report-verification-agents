"""Language-agnostic claim similarity and source-independence checks.

* Claim similarity: cosine of character 2-5-gram TF-IDF vectors after light normalisation (Arabic letter variants
  and diacritics are unified), so it works for Arabic, English and French without a tokenizer or a model download.
* Source independence: two reports are treated as one origin when their word 3-shingles overlap strongly
  (Jaccard >= 0.6), as with syndicated wire copy.
"""

from __future__ import annotations

import re
from typing import List, Sequence

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

DIAC = re.compile(r"[\u064B-\u0652\u0640]")
WORD = re.compile(r"\w+", re.UNICODE)


def normalise(s: str) -> str:
    s = DIAC.sub("", str(s)).lower()
    s = re.sub("[إأآا]", "ا", s).replace("ى", "ي").replace("ة", "ه")
    return " ".join(s.split())


class ClaimSimilarity:
    def __init__(self, ngram_range=(2, 5)):
        self.vec = TfidfVectorizer(
            analyzer="char_wb", ngram_range=ngram_range, sublinear_tf=True, preprocessor=normalise
        )

    def fit(self, corpus: Sequence[str]) -> "ClaimSimilarity":
        self.vec.fit(list(corpus))
        return self

    def matrix(self, texts: Sequence[str]) -> np.ndarray:
        X = self.vec.transform(list(texts))
        return (X @ X.T).toarray()

    def pairwise(self, a: Sequence[str], b: Sequence[str]) -> np.ndarray:
        A, B = self.vec.transform(list(a)), self.vec.transform(list(b))
        return np.asarray(A.multiply(B).sum(axis=1)).ravel()


def shingles(text: str, n: int = 3) -> set:
    w = WORD.findall(normalise(text))
    return {tuple(w[i : i + n]) for i in range(max(1, len(w) - n + 1))}


def same_origin(a: str, b: str, threshold: float = 0.6) -> bool:
    A, B = shingles(a), shingles(b)
    return bool(A and B) and len(A & B) / len(A | B) >= threshold


def origins(texts: List[str], threshold: float = 0.6) -> List[int]:
    """Origin id per text: texts that are near-copies of each other (transitively) share an id."""
    parent = list(range(len(texts)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(len(texts)):
        for j in range(i + 1, len(texts)):
            if same_origin(texts[i], texts[j], threshold):
                parent[find(j)] = find(i)
    return [find(i) for i in range(len(texts))]
