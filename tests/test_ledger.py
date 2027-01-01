from mena_verify import ledger as L


def test_same_claim_from_two_tools_is_counted_once(tmp_path):
    a = L.entry("Residents said 12 civilians were killed in Rivertown when the market was shelled.", "ConflictLens",
                where="Rivertown", sources=["Local Bulletin"], low=12, high=12, confidence="corroborated")
    b = L.entry("12 civilians killed in Rivertown market shelling, residents said.", "MENA verification",
                where="Rivertown", sources=["Wire One"], low=12, high=19, confidence="disputed")
    path = tmp_path / "shared.json"
    L.update(path, [a])
    n = L.update(path, [b])
    assert n["claims"] == 1 and n["joined"] == 1 and n["disagree"] == 1
    import json
    e = json.loads(path.read_text())[0]
    assert e["agents"] == ["ConflictLens", "MENA verification"] and e["confidence"] == "disputed"
    assert e["sources"] == ["Local Bulletin", "Wire One"] and e["range"] == [12, 19]


def test_different_place_is_a_different_claim():
    a = L.entry("12 civilians were killed when the market was shelled", "x", where="Rivertown")
    b = L.entry("12 civilians were killed when the market was shelled", "y", where="Hilltown")
    assert len(L.merge([a], [b])) == 2
