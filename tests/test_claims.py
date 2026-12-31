from mena_verify import claims as C
from mena_verify.claims_cli import main

FEED = """<?xml version="1.0"?><rss><channel><title>Fictional Wire</title>
<item><title>Clinic closed</title><link>https://example.org/1</link><pubDate>Thu, 14 May 2026 08:00:00 GMT</pubDate>
<description>&lt;p&gt;The Northside clinic closed after shelling in Rivertown, officials said.&lt;/p&gt;</description></item>
</channel></rss>"""

R = [
    {
        "source": "Local Bulletin",
        "date": "2026-05-10",
        "url": "https://example.org/a",
        "text": "Residents said 12 civilians were killed in Rivertown on Monday when the market was shelled.",
    },
    {
        "source": "Wire One",
        "date": "2026-05-11",
        "url": "https://example.org/b",
        "text": "According to Local Bulletin, 12 civilians were killed in Rivertown on Monday when the market was shelled.",
    },
    {
        "source": "Hospital Office",
        "date": "2026-05-12",
        "url": "",
        "text": "The hospital office said 19 people were killed in Rivertown after the market shelling, among them a man "
        "named Omar Haddad. Call +44 7700 900123.",
    },
    {
        "source": "Ministry",
        "date": "2026-05-12",
        "url": "",
        "text": "The ministry denied that civilians were killed in Rivertown market shelling.",
    },
]


def test_extract_and_mask():
    cl = C.extract(R)
    assert cl[0]["number"] == 12 and cl[0]["where"] == "Rivertown" and cl[0]["when"] == "Monday"
    assert all("Omar" not in c["sentence"] and "7700" not in c["sentence"] for c in cl)


def test_pickups_cards_history():
    e = C.pickups(R)
    assert any(x["from"] == "Local Bulletin" and x["to"] == "Wire One" and x["named"] for x in e)
    cs = C.cards(R)
    top = cs[0]
    assert set(top["sources"]) >= {"Local Bulletin", "Wire One", "Hospital Office"}
    assert top["independent_sources"] == len(top["sources"]) - 1
    assert top["range"] == [12, 19] and [h["number"] for h in top["figure_history"]] == [12, 19]
    assert top["first_reported"]["source"] == "Local Bulletin" and top["confidence"] == "disputed"


def test_feed_numbers_fake_sources_outputs(tmp_path):
    f = C.read_feed(FEED)
    assert f[0]["date"] == "2026-05-14" and f[0]["source"] == "Fictional Wire" and "<p>" not in f[0]["text"]
    assert C.numbers_kept("19 killed, 3 injured", "قتل ١٩ شخصا") == ["3"]
    t = C.fake_source_test(R)
    assert t["held"]
    cs = C.cards(R)
    assert "<svg" in C.graph_svg(C.pickups(R), [r["source"] for r in R]) and C.RED in C.confidence_chart_svg(cs)
    assert "tasdeeq" in C.summary(cs, "ur") and "مؤكد" in C.summary(cs, "ar")
    import json

    p = tmp_path / "r.json"
    p.write_text(json.dumps(R))
    x = tmp_path / "f.xml"
    x.write_text(FEED)
    assert main([str(p), str(x), "--docx", "--out", str(tmp_path / "o")]) == 0
    for n in ("cards.csv", "cards.docx", "sources.svg", "archive.jsonl", "summary.txt"):
        assert (tmp_path / "o" / n).exists()


def test_fact_checker_agreement():
    cs = C.cards(R)
    r = C.compare_labels(cs, {"12 civilians were killed": "false", "nothing like this": "true"})
    assert r["matched"] == 1 and r["agreement"] == 1.0
