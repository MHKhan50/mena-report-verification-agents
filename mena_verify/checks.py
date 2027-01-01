"""Two checks from Mr Hussain's papers, applied to the reports MENA reads.

Time (after ChronoFact-AgentBench, doi:10.5281/zenodo.24356041): a report can only support an event if its date
overlaps the event's time. Each claim's stated date is compared with every report's date:
  - "before the event": the report is dated before the claimed event, so it cannot support it;
  - "time-sensitive": the claim says current, still, now or as of, and the newest report is more than 30 days old;
  - "overlaps" otherwise. As in ChronoFact, the check is about the dates supplied, not whether the event happened.

Format artefacts (after "Reading the Format, Not the Facts", doi:10.5281/zenodo.24370943): text written for
machines (Markdown headings, bullet lists, bold, verdict words such as "debunked" or "false claim", "In summary")
can let a model guess a verdict without reading the facts. Reports with such artefacts are flagged so a reader does
not weigh them for their format; the artefacts are stripped before claims are compared.
"""

from __future__ import annotations

import re
from datetime import date, datetime
from typing import Dict, List, Optional

SENSITIVE = re.compile(r"\b(currently|still|now|as of|at present|ongoing|remains?|latest)\b|حالياً|لا يزال|hâlâ|şu anda",
                       re.I)
ARTEFACTS = {
    "markdown heading": r"(^|\n)\s*#{1,6}\s+\S",
    "bullet list": r"(^|\n)\s*(?:[-*•]|\d+[.)])\s+\S.*(\n\s*(?:[-*•]|\d+[.)])\s+\S.*){1,}",
    "bold markers": r"\*\*[^*]+\*\*",
    "verdict word": r"\b(debunked|false claim|fact[- ]check(ed)?|misleading|verdict|rating:|fake news|hoax)\b",
    "summary phrase": r"\b(in summary|in conclusion|key points?|tl;dr)\b",
}
MONTHS = "January February March April May June July August September October November December".split()


def _date(s: str) -> Optional[date]:
    s = (s or "").strip()
    try:
        return datetime.fromisoformat(s[:10]).date()
    except ValueError:
        pass
    m = re.match(r"(\d{1,2}) (\w+) (\d{4})", s)
    if m and m.group(2) in MONTHS:
        return date(int(m.group(3)), MONTHS.index(m.group(2)) + 1, int(m.group(1)))
    return None


def time_check(cards: List[Dict], claims: List[Dict], today: Optional[date] = None) -> List[Dict]:
    today = today or date.today()
    out = []
    for c in cards:
        rows = [x for x in claims if x["sentence"] in (c["claim"],) or (x["what"] == c["what"] and x["source"] in c["sources"])]
        when = next((_date(x["when"]) for x in rows if _date(x.get("when", ""))), None)
        dates = sorted(d for d in (_date(x["date"]) for x in rows) if d)
        status, why = "overlaps", ""
        if when and dates and dates[0] < when:
            early = [x["source"] for x in rows if _date(x["date"]) and _date(x["date"]) < when]
            status, why = "before the event", f"{', '.join(sorted(set(early)))} dated before {when}"
        elif SENSITIVE.search(c["claim"]) and dates and (today - dates[-1]).days > 30:
            status, why = "time-sensitive", f"claim uses present-time wording; newest report {dates[-1]}"
        out.append({"claim": c["claim"][:160], "status": status, "why": why})
    return out


def artefacts(text: str) -> List[str]:
    return [k for k, rx in ARTEFACTS.items() if re.search(rx, text or "", re.I | re.M)]


def strip_artefacts(text: str) -> str:
    t = re.sub(r"(^|\n)\s*#{1,6}\s+", r"\1", text or "")
    t = re.sub(r"(^|\n)\s*(?:[-*•]|\d+[.)])\s+", r"\1", t)
    return t.replace("**", "")


def markdown(times: List[Dict], arts: Dict[str, List[str]]) -> str:
    lines = ["# Time and format checks", "", "## Dates (after ChronoFact-AgentBench)", ""]
    lines += [f"- **{t['status']}**: {t['claim']}" + (f" ({t['why']})" if t["why"] else "")
              for t in times if t["status"] != "overlaps"] or ["- every report's date overlaps its claim's date"]
    lines += ["", "## Format artefacts (after \"Reading the Format, Not the Facts\")", ""]
    lines += [f"- {src}: {', '.join(a)}" for src, a in arts.items() if a] or ["- none found"]
    lines += ["", "Reports with artefacts are not weighed for their format; a person reads what they say."]
    return "\n".join(lines) + "\n"
