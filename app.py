"""Demo: three invented reports, one of them a near-copy of another and one contradicting them."""

from mena_verify.agents import BriefingAgent, ClaimAgent, CompareAgent

NEGATION = ("not", "no", "never", "did not", "didn't", "denied", "لا", "لم", "لن", "ليس", "دون")


def negation_stance(a: str, b: str) -> bool:
    """A toy stance check for the demo: two claims disagree when exactly one of them is negated."""
    neg = lambda s: any(f" {w} " in f" {s.lower()} " for w in NEGATION)  # noqa: E731
    return neg(a) == neg(b)


def workflow(stance=None) -> str:
    reports = [
        {"source": "Demo A", "claim": "Port operations resumed on Monday after a two-day closure."},
        {"source": "Demo B", "claim": "Port operations resumed on Monday after a two-day closure, officials said."},
        {"source": "Demo C", "claim": "After a two-day closure, the port reopened on Monday."},
        {"source": "Demo D", "claim": "Port operations did not resume on Monday after the closure."},
    ]
    return BriefingAgent().run(CompareAgent(threshold=0.45, stance=stance).run(ClaimAgent().run(reports)))


if __name__ == "__main__":
    print("Similarity only:")
    print(workflow())
    print("\nWith a stance check:")
    print(workflow(negation_stance))
