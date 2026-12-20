from app import ClaimAgent, CompareAgent, workflow


def test_extract():
    assert ClaimAgent().run([{"source": "A", "claim": " x "}])[0]["claim"] == "x"


def test_compare():
    assert (
        CompareAgent().run([{"source": "A", "claim": "x"}, {"source": "B", "claim": "x"}])[0]["status"]
        == "multi-source"
    )


def test_workflow():
    assert "Shipping" in workflow()


def test_case_kept_and_one_line_per_claim():
    out = workflow()
    assert out == "multi-source: Shipping delays were reported. (Demo A, Demo B)"
    two = CompareAgent().run([{"source": "A", "claim": "x"}, {"source": "B", "claim": "y"}])
    assert [f["status"] for f in two] == ["single-source", "single-source"]
