"""Claim tracking across public reports from the region, for verification research: who said what first, who repeated whom, which
claims are really the same claim in different words, how a figure moved over time, and a card per claim with its
sources, confidence and contradictions.

Code only, no model. Research use only: it never locates people or suggests any operational step. Names of private
people, e-mail addresses and phone numbers are masked before anything is written.
"""

from __future__ import annotations

import csv
import json
import re
import xml.etree.ElementTree as ET
from collections import defaultdict
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Dict, List, Optional

BLUE, YELLOW, GREEN, RED = "#1F5AA6", "#F2B705", "#5BAE5B", "#D62828"
WHAT = r"killed|dead|deaths|injured|wounded|displaced|detained|missing|attack(?:ed|s)?|shell(?:ed|ing)|strike|closed"
NUM = re.compile(r"(\d[\d,]*)\s+(?:[a-z-]+\s+){0,2}?(people|civilians|children|persons|families|" + WHAT + ")", re.I)
WHERE = re.compile(r"\b(?:in|near|at|around)\s+((?:[A-Z][\w'-]+)(?:\s+[A-Z][\w'-]+){0,2})")
WHEN = re.compile(
    r"\b(\d{4}-\d{2}-\d{2}|\d{1,2} (?:January|February|March|April|May|June|July|August|September|"
    r"October|November|December) \d{4}|(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday))\b"
)
WHO = re.compile(
    r"\b((?:the\s+)?(?:[A-Z][\w-]+\s+){0,3}(?:ministry|army|police|forces|agency|office|UN|WHO|OCHA|"
    r"ICRC|hospital|officials?|residents|witnesses|group|council))\b",
    re.I,
)


def read_reports(path: Path) -> List[Dict]:
    """CSV/JSON with source,date,url,text — or an RSS/Atom file the researcher saved (no fetching here)."""
    p = Path(path)
    if p.suffix.lower() in (".xml", ".rss", ".atom"):
        return read_feed(p.read_text(encoding="utf-8"))
    rows = (
        json.loads(p.read_text(encoding="utf-8"))
        if p.suffix.lower() == ".json"
        else list(csv.DictReader(open(p, encoding="utf-8-sig")))
    )
    return [dict(r, date=str(r.get("date", ""))[:10]) for r in rows]


def read_feed(xml_text: str, source: str = "") -> List[Dict]:
    root = ET.fromstring(xml_text)
    out = []
    items = root.findall(".//item") or root.findall(".//{http://www.w3.org/2005/Atom}entry")
    chan = root.findtext(".//channel/title") or root.findtext("{http://www.w3.org/2005/Atom}title") or source
    for it in items:

        def g(tag, it=it):
            return it.findtext(tag) or it.findtext("{http://www.w3.org/2005/Atom}" + tag) or ""

        when = g("pubDate") or g("updated") or g("published")
        try:
            day = parsedate_to_datetime(when).date().isoformat()
        except (TypeError, ValueError):
            day = when[:10]
        link = g("link")
        if not link:
            el = it.find("{http://www.w3.org/2005/Atom}link")
            link = el.get("href", "") if el is not None else ""
        text = re.sub(r"<[^>]+>", " ", g("title") + ". " + (g("description") or g("summary") or g("content")))
        out.append({"source": source or chan, "date": day, "url": link, "text": " ".join(text.split())})
    return out


def mask(text: str, names: Optional[List[str]] = None) -> str:
    text = re.sub(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", "[email]", text)
    text = re.sub(r"\+?\d[\d ()-]{8,}\d", "[phone]", text)
    text = re.sub(r"\b(?:named|called|identified as)\s+[A-Z][\w'-]+(?:\s+[A-Z][\w'-]+)?", "named [person]", text)
    for n in names or []:
        text = re.sub(re.escape(n), "[person]", text, flags=re.I)
    return text


def extract(reports: List[Dict], names: Optional[List[str]] = None) -> List[Dict]:
    """One claim per sentence that states an event: who says, what, how many, where, when."""
    out = []
    for r in reports:
        for s in re.split(r"(?<=[.!?؟۔])\s+", " ".join(r.get("text", "").split())):
            what = re.search(WHAT, s, re.I)
            if not what and not s.isascii():
                from .figures_ml import figures      # Arabic, Persian, Urdu, Turkish, Russian, Ukrainian, French

                for f in figures(s):
                    out.append({"source": r.get("source", ""), "date": r.get("date", ""), "url": r.get("url", ""),
                                "sentence": mask(s, names)[:300], "what": f["what"], "number": int(f["value"]),
                                "where": "", "when": "", "who_says": "", "language": "original wording kept"})
                continue
            if not what:
                continue
            n = NUM.search(s)
            where, when, who = WHERE.search(s), WHEN.search(s), WHO.search(s)
            out.append(
                {
                    "source": r.get("source", ""),
                    "date": r.get("date", ""),
                    "url": r.get("url", ""),
                    "sentence": mask(s, names)[:300],
                    "what": what.group(0).lower(),
                    "number": int(n.group(1).replace(",", "")) if n else None,
                    "where": where.group(1) if where else "",
                    "when": when.group(1) if when else "",
                    "who_says": who.group(1).strip() if who else "",
                }
            )
    return out


def _words(s: str) -> set:
    return {w for w in re.findall(r"[a-z]{4,}", s.lower())}


def group_claims(cl: List[Dict], threshold: float = 0.3) -> List[List[Dict]]:
    """Same event, different words: same place (or none), same kind of event, overlapping vocabulary."""
    groups: List[List[Dict]] = []
    for c in cl:
        for g in groups:
            h = g[0]
            stem = lambda w: w[:5]  # noqa: E731
            same_kind = stem(h["what"]) == stem(c["what"]) or bool(re.search("kill|dead|death", h["what"] + c["what"]))
            same_place = (h["where"] == c["where"]) or not (h["where"] and c["where"])
            a, b = _words(h["sentence"]), _words(c["sentence"])
            need = threshold / 2 if (h["where"] and h["where"] == c["where"]) else threshold
            if same_kind and same_place and a and b and len(a & b) / len(a | b) >= need:
                g.append(c)
                break
        else:
            groups.append([c])
    return groups


def _shingles(t: str, k: int = 6) -> set:
    w = re.findall(r"\w+", t.lower())
    return {" ".join(w[i : i + k]) for i in range(max(1, len(w) - k + 1))}


def pickups(reports: List[Dict], threshold: float = 0.35) -> List[Dict]:
    """Who carries whose story: a later report sharing much of an earlier report's wording, or naming it."""
    rs = sorted(reports, key=lambda r: r.get("date", ""))
    edges = []
    for i, r in enumerate(rs):
        a = _shingles(r.get("text", ""))
        for e in rs[:i]:
            if e["source"] == r["source"]:
                continue
            named = re.search(
                r"\b(?:according to|citing|reported by|told)\s+" + re.escape(e["source"]), r.get("text", ""), re.I
            )
            b = _shingles(e.get("text", ""))
            share = len(a & b) / min(len(a), len(b)) if a and b else 0
            if named or share >= threshold:
                edges.append({"from": e["source"], "to": r["source"], "share": round(share, 2), "named": bool(named)})
    return edges


def independent(sources: List[str], edges: List[Dict]) -> int:
    origin = {}
    for e in edges:
        origin.setdefault(e["to"], e["from"])

    def root(s, seen=()):
        return root(origin[s], seen + (s,)) if s in origin and origin[s] not in seen else s

    return len({root(s) for s in sources})


def card(group: List[Dict], edges: List[Dict]) -> Dict:
    g = sorted(group, key=lambda c: c["date"])
    srcs = sorted({c["source"] for c in g})
    nums = [c["number"] for c in g if c["number"] is not None]
    indep = independent(srcs, edges)
    history = []
    for c in g:
        if c["number"] is not None and (not history or history[-1]["number"] != c["number"]):
            history.append({"date": c["date"], "number": c["number"], "source": c["source"]})
    spread = (max(nums) - min(nums)) / max(nums) if nums and max(nums) else 0
    contradictions = []
    if spread > 0.5:
        contradictions.append(f"figures differ widely: {min(nums):,} to {max(nums):,}")
    if any(re.search(r"\b(denied|false|did not|no one was)\b", c["sentence"], re.I) for c in g):
        contradictions.append("at least one source denies or disputes it")
    level = "unconfirmed" if indep < 2 else "corroborated" if not contradictions else "disputed"
    return {
        "claim": g[0]["sentence"],
        "what": g[0]["what"],
        "where": next((c["where"] for c in g if c["where"]), ""),
        "first_reported": {"date": g[0]["date"], "source": g[0]["source"]},
        "sources": srcs,
        "independent_sources": indep,
        "range": [min(nums), max(nums)] if nums else None,
        "figure_history": history,
        "contradictions": contradictions,
        "confidence": level,
        "links": sorted({c["url"] for c in g if c["url"]}),
    }


def cards(reports: List[Dict], names: Optional[List[str]] = None) -> List[Dict]:
    edges = pickups(reports)
    out = [card(g, edges) for g in group_claims(extract(reports, names))]
    return sorted(out, key=lambda c: (-c["independent_sources"], c["first_reported"]["date"]))


def numbers_kept(original: str, translated: str) -> List[str]:
    """Figures in the original that are missing from a translation (Eastern Arabic and Persian digits read too)."""
    table = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
    a = {n.replace(",", "") for n in re.findall(r"\d[\d,]*", original.translate(table))}
    b = {n.replace(",", "") for n in re.findall(r"\d[\d,]*", translated.translate(table))}
    return sorted(a - b, key=lambda x: int(x))


def fake_source_test(reports: List[Dict], copies: int = 4) -> Dict:
    """Add several sites that copy one report word for word: the independent-source count must not rise."""
    base = cards(reports)
    fakes = [dict(reports[0], source=f"Copy site {i}", date=reports[0]["date"]) for i in range(copies)]
    after = cards(reports + fakes)
    top = lambda cs: max((c["independent_sources"] for c in cs), default=0)  # noqa: E731
    return {"before": top(base), "after": top(after), "held": top(after) <= top(base)}


def timeline(cs: List[Dict]) -> List[Dict]:
    rows = [
        {"date": h["date"], "claim": c["claim"][:120], "number": h["number"], "source": h["source"]}
        for c in cs
        for h in (c["figure_history"] or [dict(c["first_reported"], number=None)])
    ]
    return sorted(rows, key=lambda r: r["date"])


def graph_svg(edges: List[Dict], sources: List[str]) -> str:
    """Source graph: who picks up whom. Original sources blue, those repeating others yellow, named links green."""
    import math

    n = max(1, len(sources))
    pos = {
        s: (250 + 180 * math.cos(2 * math.pi * i / n), 220 + 170 * math.sin(2 * math.pi * i / n))
        for i, s in enumerate(sources)
    }
    repeaters = {e["to"] for e in edges}
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="500" height="450" font-family="sans-serif" '
        'font-size="11"><defs><marker id="a" markerWidth="8" markerHeight="8" refX="8" refY="4" '
        'orient="auto"><path d="M0,0 L8,4 L0,8 z" fill="#555"/></marker></defs>'
    ]
    for e in edges:
        (x1, y1), (x2, y2) = pos.get(e["from"], (0, 0)), pos.get(e["to"], (0, 0))
        parts.append(
            f'<line x1="{x1:.0f}" y1="{y1:.0f}" x2="{x2:.0f}" y2="{y2:.0f}" stroke="'
            f'{GREEN if e["named"] else "#888"}" stroke-width="2" marker-end="url(#a)"/>'
        )
    for s, (x, y) in pos.items():
        parts.append(
            f'<circle cx="{x:.0f}" cy="{y:.0f}" r="14" fill="{YELLOW if s in repeaters else BLUE}"/>'
            f'<text x="{x:.0f}" y="{y + 28:.0f}" text-anchor="middle">{s[:24]}</text>'
        )
    return "\n".join(parts + ["</svg>"])


def confidence_chart_svg(cs: List[Dict]) -> str:
    counts = defaultdict(int)
    for c in cs:
        counts[c["confidence"]] += 1
    colors = {"corroborated": GREEN, "unconfirmed": YELLOW, "disputed": RED}
    top = max(counts.values(), default=1)
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="420" height="180" font-family="sans-serif" font-size="12">'
    ]
    for i, k in enumerate(["corroborated", "unconfirmed", "disputed"]):
        w = 260 * counts[k] / top
        parts.append(
            f'<text x="0" y="{40 + i * 45}">{k}</text><rect x="110" y="{26 + i * 45}" width="{w:.0f}" '
            f'height="22" fill="{colors[k]}"/><text x="{116 + w:.0f}" y="{42 + i * 45}">{counts[k]}</text>'
        )
    return "\n".join(parts + ["</svg>"])


URDU = {"corroborated": "tasdeeq shuda", "unconfirmed": "ghair tasdeeq shuda", "disputed": "mutnaze"}
ARABIC = {"corroborated": "مؤكد", "unconfirmed": "غير مؤكد", "disputed": "متنازع عليه"}


def summary(cs: List[Dict], lang: str = "en") -> str:
    n = len(cs)
    k = defaultdict(int)
    for c in cs:
        k[c["confidence"]] += 1
    if lang == "ur":
        return (
            f"{n} dawe mile: {k['corroborated']} {URDU['corroborated']}, {k['unconfirmed']} "
            f"{URDU['unconfirmed']}, {k['disputed']} {URDU['disputed']}. Har dawe ke zaraye card mein hain; "
            "yeh sirf tehqeeq ke liye hai."
        )
    if lang == "ar":
        return (
            f"عدد الادعاءات: {n}. {ARABIC['corroborated']}: {k['corroborated']}، {ARABIC['unconfirmed']}: "
            f"{k['unconfirmed']}، {ARABIC['disputed']}: {k['disputed']}. للبحث فقط."
        )
    return (
        f"{n} claims: {k['corroborated']} corroborated, {k['unconfirmed']} unconfirmed, {k['disputed']} disputed. "
        "Each card lists its sources; for research only."
    )


def archive(reports: List[Dict], path: Path) -> None:
    """Keep the date, link and a hash of every source as seen, so the evidence can be checked later."""
    import hashlib

    with open(path, "a", encoding="utf-8") as f:
        for r in reports:
            f.write(
                json.dumps(
                    {
                        "source": r.get("source"),
                        "date": r.get("date"),
                        "url": r.get("url"),
                        "sha256": hashlib.sha256(r.get("text", "").encode()).hexdigest(),
                    }
                )
                + "\n"
            )


def to_csv(cs: List[Dict], path: Path) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "claim",
                "what",
                "where",
                "first_date",
                "first_source",
                "independent_sources",
                "low",
                "high",
                "confidence",
                "contradictions",
                "sources",
            ]
        )
        for c in cs:
            lo, hi = c["range"] or ("", "")
            w.writerow(
                [
                    c["claim"],
                    c["what"],
                    c["where"],
                    c["first_reported"]["date"],
                    c["first_reported"]["source"],
                    c["independent_sources"],
                    lo,
                    hi,
                    c["confidence"],
                    "; ".join(c["contradictions"]),
                    "; ".join(c["sources"]),
                ]
            )


def to_docx(cs: List[Dict], path: Path, title: str = "Claim cards") -> None:
    from docx import Document

    d = Document()
    d.add_heading(title, 1)
    d.add_paragraph(summary(cs))
    for c in cs:
        d.add_heading(c["claim"][:90], 2)
        d.add_paragraph(
            f"Confidence: {c['confidence']} · independent sources: {c['independent_sources']} · first: "
            f"{c['first_reported']['source']} on {c['first_reported']['date']}"
        )
        if c["range"]:
            d.add_paragraph(f"Figures: {c['range'][0]:,} to {c['range'][1]:,}")
        for x in c["contradictions"]:
            d.add_paragraph(x, style="List Bullet")
        d.add_paragraph("Sources: " + ", ".join(c["sources"]))
    d.save(str(path))


def compare_labels(cs: List[Dict], labels: Dict[str, str]) -> Dict:
    """Agreement with fact-checkers' verdicts. `labels` maps a phrase in the claim to the verdict a fact-checker gave
    (corroborated, unconfirmed, disputed or true, unproven, false)."""
    norm = {
        "true": "corroborated",
        "mostly true": "corroborated",
        "unproven": "unconfirmed",
        "false": "disputed",
        "misleading": "disputed",
    }
    rows = []
    for phrase, verdict in labels.items():
        c = next((c for c in cs if phrase.lower() in c["claim"].lower()), None)
        if c:
            v = norm.get(verdict.lower(), verdict.lower())
            rows.append(
                {"claim": c["claim"][:100], "tool": c["confidence"], "fact_checker": v, "agree": c["confidence"] == v}
            )
    n = len(rows)
    return {"matched": n, "agreement": round(sum(r["agree"] for r in rows) / n, 3) if n else None, "rows": rows}
