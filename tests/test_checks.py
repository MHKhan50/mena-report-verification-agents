from datetime import date

from mena_verify import checks as K
from mena_verify import claims as C


def test_report_dated_before_the_event_and_time_sensitive_claims():
    reports = [{"source": "A", "date": "2026-07-30", "text": "At least 12 people were killed in Aleppo on 2 August 2026."},
               {"source": "B", "date": "2026-08-03", "text": "At least 12 people were killed in Aleppo on 2 August 2026."},
               {"source": "C", "date": "2026-05-01", "text": "The road to Idlib is still closed, officials said."}]
    cl = C.extract(reports)
    res = {t["claim"][:20]: t for t in K.time_check(C.cards(reports), cl, today=date(2026, 9, 1))}
    st = {t["status"] for t in res.values()}
    assert "before the event" in st and "time-sensitive" in st
    assert any("A dated before 2026-08-02" in t["why"] for t in res.values())


def test_format_artefacts_are_flagged_and_stripped():
    t = "## Fact check\\n**Verdict:** debunked\\n- point one\\n- point two"
    t = t.replace("\\\\n", "\\n").replace("\\n", "\n")
    a = K.artefacts(t)
    assert {"markdown heading", "bold markers", "verdict word", "bullet list"} <= set(a)
    assert "##" not in K.strip_artefacts(t) and "**" not in K.strip_artefacts(t)
