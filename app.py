class ClaimAgent:
    def run(self, reports):
        return [{"source": x["source"], "claim": x["claim"].strip()} for x in reports]


class CompareAgent:
    def run(self, claims):
        # Group by a normalised key, but show the claim as the first source wrote it.
        groups, text = {}, {}
        for x in claims:
            k = " ".join(x["claim"].lower().split())
            groups.setdefault(k, set()).add(x["source"])
            text.setdefault(k, x["claim"])
        return [
            {"claim": text[k], "sources": sorted(v), "status": "multi-source" if len(v) > 1 else "single-source"}
            for k, v in groups.items()
        ]


class BriefingAgent:
    def run(self, findings):
        return "\n".join(f"{x['status']}: {x['claim']} ({', '.join(x['sources'])})" for x in findings)


def workflow():
    reports = [
        {"source": "Demo A", "claim": "Shipping delays were reported."},
        {"source": "Demo B", "claim": "Shipping delays were reported."},
    ]
    return BriefingAgent().run(CompareAgent().run(ClaimAgent().run(reports)))


if __name__ == "__main__":
    print(workflow())
