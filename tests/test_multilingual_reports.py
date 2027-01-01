import importlib

PKG = "mena_verify"


def test_reports_in_other_languages():
    C = importlib.import_module(PKG + ".claims")
    reports = [{"source": "Al Jazeera Arabic", "text": "أسفر القصف عن مقتل ٢٣ شخصاً وإصابة ٤٥ جريحاً."},
               {"source": "Suspilne", "text": "Внаслідок обстрілу загинули 5 людей."},
               {"source": "Le Monde", "text": "15 000 personnes déplacées en 2023."},
               {"source": "Reuters", "text": "At least 23 people were killed in Gaza City on Monday."}]
    got = {(c["source"], c["what"], c["number"]) for c in C.extract(reports)}
    assert {("Al Jazeera Arabic", "killed", 23), ("Al Jazeera Arabic", "injured", 45), ("Suspilne", "killed", 5),
            ("Le Monde", "displaced", 15000)} <= got, got
    assert any(s == "Reuters" for s, _, _ in got)
