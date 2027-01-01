"""One shared claims ledger for SentinelAid, ConflictLens and MENA verification.

Each agent adds the claims it found to the same JSON file (`--ledger shared.json`). A claim already there from
another agent is joined, not added again: same place (when both name one) and at least half of the meaningful
words in common. The joined entry keeps every source, link and figure, the agents that found it, and the most
cautious confidence; when the agents disagree on confidence, the entry says so for a person to check.

This counts a claim once across the three tools; it does not decide whether the claim is true.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, List

STOP = {"the", "a", "an", "of", "in", "on", "at", "to", "and", "or", "was", "were", "is", "are", "said", "says",
        "that", "by", "for", "with", "from", "as", "it", "its", "this", "has", "have", "had", "be", "been", "after"}
CAUTION = ["disputed", "single source", "unverified", "reported", "corroborated", "confirmed"]


def _words(text: str) -> set:
    return {w for w in re.findall(r"[\w\u0600-\u06FF]+", text.lower()) if w not in STOP and len(w) > 2}


def same(a: Dict, b: Dict, threshold: float = 0.5) -> bool:
    if a.get("where") and b.get("where") and a["where"].lower() != b["where"].lower():
        return False
    wa, wb = _words(a["claim"]), _words(b["claim"])
    if not wa or not wb:
        return False
    return len(wa & wb) / min(len(wa), len(wb)) >= threshold


def _caution(levels: List[str]) -> str:
    known = [c for c in levels if c in CAUTION]
    return min(known, key=CAUTION.index) if known else (levels[0] if levels else "")


def entry(claim: str, agent: str, *, what: str = "", where: str = "", date: str = "", sources=(), links=(),
          low=None, high=None, confidence: str = "") -> Dict:
    return {"claim": claim, "what": what, "where": where, "first_reported": date, "sources": sorted(set(sources)),
            "links": sorted(set(links)), "range": [low, high] if low is not None else [],
            "confidence": confidence, "agents": [agent], "confidence_by_agent": {agent: confidence}}


def join(a: Dict, b: Dict) -> Dict:
    out = dict(a)
    out["sources"] = sorted(set(a["sources"]) | set(b["sources"]))
    out["links"] = sorted(set(a["links"]) | set(b["links"]))
    out["agents"] = sorted(set(a["agents"]) | set(b["agents"]))
    out["confidence_by_agent"] = {**a.get("confidence_by_agent", {}), **b.get("confidence_by_agent", {})}
    vals = [v for v in (a.get("range") or []) + (b.get("range") or []) if v is not None]
    out["range"] = [min(vals), max(vals)] if vals else []
    dates = [d for d in (a.get("first_reported"), b.get("first_reported")) if d]
    out["first_reported"] = min(dates) if dates else ""
    out["where"] = a.get("where") or b.get("where", "")
    out["what"] = a.get("what") or b.get("what", "")
    levels = list(out["confidence_by_agent"].values())
    out["confidence"] = _caution(levels)
    out["agents_disagree"] = len({x for x in levels if x}) > 1
    return out


def merge(ledger: List[Dict], new: List[Dict]) -> List[Dict]:
    out = [dict(e) for e in ledger]
    for n in new:
        for i, e in enumerate(out):
            if same(e, n):
                out[i] = join(e, n)
                break
        else:
            out.append(n)
    return out


def update(path: Path, new: List[Dict]) -> Dict:
    """Adds this run's claims to the shared ledger file; returns counts."""
    path = Path(path)
    old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    merged = merge(old, new)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(merged, indent=1, ensure_ascii=False), encoding="utf-8")
    joined = len(old) + len(new) - len(merged)
    return {"claims": len(merged), "new": len(merged) - len(old), "joined": joined,
            "disagree": sum(1 for e in merged if e.get("agents_disagree"))}
