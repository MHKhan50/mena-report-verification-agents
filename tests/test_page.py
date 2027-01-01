from mena_verify.page import research_page

CARD = {"claim": "12 civilians were killed in Rivertown", "where": "Rivertown", "confidence": "disputed",
        "sources": ["A", "B"], "independent_sources": 2, "links": ["https://example.org/1", "javascript:alert(1)"],
        "figure_history": [{"date": "2026-05-14", "number": 12, "source": "A"}], "contradictions": ["B denies it"],
        "first_reported": {"date": "2026-05-14", "source": "A"}}


def test_page_has_filters_notes_and_safe_links():
    page = research_page([CARD, {**CARD, "where": "Hilltown", "confidence": "corroborated", "claim": "<b>x</b>"}])
    assert "all places" in page and "<option>Hilltown</option>" in page and "localStorage" in page
    assert 'href="https://example.org/1"' in page and "javascript:alert" not in page
    assert "<b>x</b>" not in page
