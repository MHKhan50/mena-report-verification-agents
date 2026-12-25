"""Three agents: extract claims, group them across sources, write a neutral brief.

CompareAgent groups claims whose similarity is at least ``threshold`` (single link), counts **independent origins**
rather than raw sources (near-copies count once), and, if a ``stance`` function is given, only lets a claim
corroborate another when the stance function says the two agree. The study in ``corroboration_study`` shows why that
last step matters: corrupted or contradicting claims are as similar on the surface as faithful paraphrases.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional

from .similarity import ClaimSimilarity, origins

Stance = Callable[[str, str], bool]  # (claim a, claim b) -> do they agree?


@dataclass
class Finding:
    claim: str
    sources: List[str]
    independent_origins: int
    status: str
    contradicted_by: List[str] = field(default_factory=list)


class ClaimAgent:
    def run(self, reports: List[Dict[str, str]]) -> List[Dict[str, str]]:
        return [{"source": x["source"], "claim": " ".join(x["claim"].split())} for x in reports if x["claim"].strip()]


class CompareAgent:
    def __init__(self, threshold: float = 0.5, stance: Optional[Stance] = None, copy_threshold: float = 0.6):
        self.threshold, self.stance, self.copy_threshold = threshold, stance, copy_threshold

    def run(self, claims: List[Dict[str, str]]) -> List[Finding]:
        if not claims:
            return []
        texts = [c["claim"] for c in claims]
        S = ClaimSimilarity().fit(texts).matrix(texts)
        parent = list(range(len(texts)))

        def find(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i

        contradictions: Dict[int, List[int]] = {}
        for i in range(len(texts)):
            for j in range(i + 1, len(texts)):
                if S[i, j] < self.threshold:
                    continue
                if self.stance is None or self.stance(texts[i], texts[j]):
                    parent[find(j)] = find(i)
                else:
                    contradictions.setdefault(i, []).append(j)
                    contradictions.setdefault(j, []).append(i)
        groups: Dict[int, List[int]] = {}
        for i in range(len(texts)):
            groups.setdefault(find(i), []).append(i)
        org = origins(texts, self.copy_threshold)
        out = []
        for members in groups.values():
            n_orig = len({org[i] for i in members})
            against = sorted(
                {claims[j]["source"] for i in members for j in contradictions.get(i, []) if find(j) != find(members[0])}
            )
            status = "corroborated" if n_orig > 1 else "single-origin"
            if against:
                status += ", disputed"
            out.append(
                Finding(
                    claim=texts[members[0]],
                    sources=sorted({claims[i]["source"] for i in members}),
                    independent_origins=n_orig,
                    status=status,
                    contradicted_by=against,
                )
            )
        return out


class BriefingAgent:
    def run(self, findings: List[Finding]) -> str:
        lines = []
        for f in findings:
            extra = f"; disputed by {', '.join(f.contradicted_by)}" if f.contradicted_by else ""
            lines.append(
                f"{f.status}: {f.claim} ({', '.join(f.sources)}; {f.independent_origins} independent "
                f"origin{'s' if f.independent_origins != 1 else ''}{extra})"
            )
        return "\n".join(lines)
