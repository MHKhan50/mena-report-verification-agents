# MENA Report Verification Agents

[![CI](https://github.com/MHKhan50/mena-report-verification-agents/actions/workflows/ci.yml/badge.svg)](https://github.com/MHKhan50/mena-report-verification-agents/actions/workflows/ci.yml)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25134077.svg)](https://doi.org/10.5281/zenodo.25134077)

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

## Real-data study: can a claim be judged without reading its source?

`ans_study/ans_study.py` uses ANS (Khouja, FEVER 2020; Apache 2.0; loaded from `strombergnlp/ans-stance`): Arabic
news titles (the source) paired with paraphrased or corrupted versions (the claim), labelled agree, disagree or
other. A verifier should compare the claim with its source. The same classifier (character 2-5-gram TF-IDF,
logistic regression) is trained on the official train and dev splits (3,407 pairs) and scored on the test split
(379 pairs: disagree 64%, agree 34%, other 2%), given different inputs. Macro-F1 with a 95% bootstrap
interval.

| Input | Accuracy | Macro-F1 |
|---|---|---|
| Majority label | 0.639 | 0.260 (0.25-0.27) |
| Source only | 0.520 | 0.362 (0.32-0.42) |
| Claim only | 0.607 | 0.400 (0.37-0.43) |
| Source + claim | 0.631 | 0.530 (0.42-0.63) |
| Claim only, top cue words removed | 0.591 | 0.387 (0.35-0.42) |

![ANS inputs](ans_study/results/ans_inputs.png)

Findings:

1. **The claim alone carries most of what the classifier uses.** Claim-only macro-F1 is 0.40, against 0.26 for
   the majority label and 0.36 for the source alone; it tells agree from disagree without the source
   (agree F1 0.52, disagree 0.68). The corrupted claims are written in a recognisable way.
2. **The cue is not a few words.** Words added more often to "disagree" claims than to others include دون (without)
   and رغم (despite), but removing the ten most tied words barely changes the claim-only score (0.39). The
   signal is spread across the wording.
3. **Reading both helps, but the gain is uncertain.** Source + claim reaches 0.53, with a wide interval
   (0.42-0.63) because the "other" class has only 7 test pairs; most of the gain is on that class.
4. For Arabic claim verification, scores on ANS should be reported next to a claim-only baseline.

Limits: one classical classifier, not a pretrained Arabic model; a small test split. Kaggle CPU notebook:
`notebooks/ans_claims_cpu.ipynb`.

## Licence and citation
MIT. See `CITATION.cff`.

## Development

```bash
make install   # dependencies
make test      # unit tests
make lint      # ruff lint and format check
```

Every push runs lint and tests on Python 3.10 and 3.12 (GitHub Actions).

## Authors

**Muzammal Hussain**

Software engineer, data scientist and AI researcher based in Glasgow, United Kingdom (ORCID: [0009-0001-2570-5686](https://orcid.org/0009-0001-2570-5686)).
