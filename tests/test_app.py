from app import negation_stance, workflow
from mena_verify.agents import BriefingAgent, ClaimAgent, CompareAgent
from mena_verify.similarity import ClaimSimilarity, normalise, origins, same_origin


def test_extract_drops_empty_and_tidies_space():
    out = ClaimAgent().run([{"source": "A", "claim": "  x   y "}, {"source": "B", "claim": "   "}])
    assert out == [{"source": "A", "claim": "x y"}]


def test_arabic_normalisation():
    assert normalise("إِسلامٌ") == "اسلام"
    assert normalise("مدرسة") == normalise("مدرسه")


def test_similarity_is_higher_for_paraphrases():
    s = ClaimSimilarity().fit(["port reopened monday", "port reopened on monday", "football match tonight"])
    sims = s.pairwise(["port reopened monday", "port reopened monday"], ["port reopened on monday", "football match"])
    assert sims[0] > 0.5 > sims[1]


def test_near_copies_share_an_origin():
    a = "Port operations resumed on Monday after a two-day closure."
    b = "Port operations resumed on Monday after a two-day closure, officials said."
    c = "After a two-day closure, the port reopened on Monday."
    assert same_origin(a, b) and not same_origin(a, c)
    assert origins([a, b, c]) == [0, 0, 2]


def test_copies_do_not_count_as_independent_corroboration():
    claims = [
        {"source": "A", "claim": "Ceasefire talks resumed in Cairo on Sunday."},
        {"source": "B", "claim": "Ceasefire talks resumed in Cairo on Sunday."},
    ]
    f = CompareAgent().run(claims)
    assert len(f) == 1 and f[0].independent_origins == 1 and f[0].status == "single-origin"


def test_stance_gate_turns_a_contradiction_into_a_dispute():
    plain = workflow()
    gated = workflow(negation_stance)
    assert "Demo D" in plain and "disputed" not in plain  # similarity alone counts the denial as support
    assert "disputed by Demo D" in gated
    assert "3 independent origins" in plain and "2 independent origins" in gated


def test_brief_format():
    claims = ClaimAgent().run([{"source": "A", "claim": "x happened"}, {"source": "B", "claim": "y happened later"}])
    text = BriefingAgent().run(CompareAgent(threshold=0.99).run(claims))
    assert text.count("\n") == 1 and "single-origin" in text
