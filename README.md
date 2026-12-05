# MENA Report Verification Agents

**When several sources report on the same event in the Middle East and North Africa, which claims are corroborated
by independent sources and which rest on a single report?**

Version `0.1.0` (prototype) · Python 3.9+ · standard library only

This is neutral report comparison for analysts and journalists. It does not judge which side is right, and it never
labels a claim true or false. It only records who reported what.

## What works in v0.1
| Agent | Role |
|---|---|
| ClaimAgent | extracts each source's claims |
| CompareAgent | groups identical claims (after normalisation) and records which sources support each |
| BriefingAgent | writes a brief that marks each claim multi-source or single-source, citing the sources |

4 tests are included, and the demo uses invented example reports.

## Next (v0.2)
- Match claims by meaning, not only identical wording, with multilingual sentence embeddings for Arabic, English and
  French.
- Count sources as independent only when they are not copies of one another, for example syndicated wire stories.
- Evaluate on a public multilingual fact-checking or claim-matching dataset, and report precision and recall of
  "corroborated".

## Run
```bash
python3 -m pytest -q
python3 app.py
```

## Licence and citation
MIT. See `CITATION.cff`.
