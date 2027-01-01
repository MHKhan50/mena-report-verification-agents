# MENA Report Verification Agents

[![CI](https://github.com/MHKhan50/mena-report-verification-agents/actions/workflows/ci.yml/badge.svg)](https://github.com/MHKhan50/mena-report-verification-agents/actions/workflows/ci.yml)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25134077.svg)](https://doi.org/10.5281/zenodo.25134077)

**When several sources report on the same event in the Middle East and North Africa, which claims are corroborated
by independent sources, and which rest on a single report? And can a corroboration counter tell a source that
repeats a claim from one that contradicts it?**

Version `0.2.0` · Python 3.10+ · numpy, pandas, scikit-learn, scipy, matplotlib · CPU, under a minute

This is neutral report comparison for analysts and journalists. It does not judge which side is right, and it never
labels a claim true or false. It records who reported what, how many independent origins stand behind each claim,
and which sources dispute it.

## Easy start (no terminal needed)

1. Download this repository (green **Code** button → **Download ZIP**) and unzip it, or clone it.
2. On a Mac, double-click **`start.command`** (the first time, right-click → Open, because it was downloaded).
   On Windows or Linux, run `python -m mena_verify.ui` after `pip install -r requirements.txt`.
3. A page opens in your browser. Pick the task, choose your files, press **Run**. The result and every file it
   writes appear on the page, with download links.

The page runs only on your computer and needs the private link printed in the window; nothing is uploaded anywhere.
It is built from the command line, so it always offers exactly what the tool can do.

## Key findings

1. **Surface similarity counts most contradictions as corroboration.** On real Arabic news claims (ANS), a corrupted
   claim that contradicts its source is almost as similar to the source as a faithful paraphrase (AUROC 0.67).
   - A similarity threshold that catches 92% of agreeing pairs also counts 83% of contradicting pairs as
     corroboration (95% interval 79% to 88%).
2. **A stance check cuts false corroboration by two thirds, at a cost.** Requiring a stance classifier to say "agree"
   lowers contradictions counted as support from 83% to 29% (interval 23% to 34%). It also drops the agreeing pairs
   counted from 92% to 57%. The classical stance model is now the weak link. A pretrained Arabic encoder is the next
   step.
3. **Copies are not independent sources.** Near-identical wire copy (word 3-shingle Jaccard of 0.6 or more) counts as
   one origin, so two outlets that print the same text do not "corroborate" each other.
4. **The claim alone gives away the label (earlier study, below).** Claim-only models reach macro-F1 0.40 without
   reading the source. ANS scores should be reported next to a claim-only baseline.

## How it works

| Agent | Role |
|---|---|
| ClaimAgent | extracts and tidies each source's claims |
| CompareAgent | groups claims by language-agnostic similarity (character n-grams, Arabic normalisation); counts independent origins, not raw sources; with a stance function, a claim that matches but disagrees is recorded as a dispute instead of support |
| BriefingAgent | writes one line per claim: corroborated or single-origin, the sources, the number of independent origins and who disputes it |

```text
$ python app.py
Similarity only:
corroborated: Port operations resumed on Monday after a two-day closure. (Demo A, Demo B, Demo C, Demo D; 3 independent origins)

With a stance check:
corroborated, disputed: Port operations resumed on Monday after a two-day closure. (Demo A, Demo B, Demo C; 2 independent origins; disputed by Demo D)
single-origin, disputed: Port operations did not resume on Monday after the closure. (Demo D; 1 independent origin; disputed by Demo A, Demo B)
```

The demo reports are invented. Without a stance check, Demo D's denial is counted as support. Demo B is a near-copy of
Demo A, so the two count as one origin.

## Use it: brief a folder of reports

```bash
python -m mena_verify.brief examples/reports --out brief.md
```

One text file per source (the file name is the source). Each sentence is a claim; the brief is a table of claims
with their status, sources, number of independent origins and who disputes them. Following the findings above,
near-copies count as one origin (finding 3), and a claim only corroborates another when a stance check agrees
(finding 2): here a transparent rule, one claim negated or **different numbers for the same event**, in English
and Arabic digits. On the example reports, two wire copies of "12 people were killed" count as one origin and are
marked disputed by the channel that reports 30; the rescue claim, reported independently, is corroborated.

Limits: the stance rule misses disagreements without negation or numbers (for example "had no permit" against
"did not lack a permit" is not linked), and claim splitting is by sentence; a trained Arabic stance model is the
next step named in finding 2.

## Real-data study: does similarity count a contradiction as corroboration?

`corroboration_study/corroboration_study.py` uses ANS stance (Khouja, FEVER 2020; Apache 2.0; downloaded from the
authors' GitHub repository, not committed). Each pair is an Arabic news title (the source) and a claim that agrees
(a paraphrase), disagrees (a corrupted version) or is unrelated. The study uses the official splits: 3,407 training
pairs, and 372 agree or disagree test pairs (130 agree, 242 disagree).
- **Similarity:** character n-gram cosine between source and claim, fitted on the training titles.
- **Similarity-only corroboration:** a pair counts when similarity is at least `t`. `t` is set on the training pairs
  so that 90% of agreeing pairs match.
- **Stance-gated corroboration:** the pair must also be classified "agree" by the source-and-claim classifier from
  the earlier study, trained on the training pairs.

| Rule | Agreeing pairs counted | Contradicting pairs counted as corroboration |
|---|---|---|
| similarity only (t = 0.34) | 91.5% (86.9–96.2) | **83.5% (78.5–88.0)** |
| similarity + stance gate | 56.9% (48.5–65.4) | **28.5% (23.1–34.3)** |

95% intervals from a bootstrap over test pairs.

![Corroboration study](corroboration_study/results/corroboration.png)

**Limits.** In ANS the "contradictions" are machine-made corruptions of one headline, not independent outlets
reporting the same event. The study measures whether a corroboration counter can tell agreeing from contradicting
wording. It does not measure how often real outlets disagree.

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

## Run

```bash
pip install -r requirements-dev.txt
pytest -q
python app.py
python corroboration_study/corroboration_study.py       # downloads ANS from GitHub
python ans_study/ans_study.py
```

## Changelog

- **0.2.0:**
  - added similarity-based claim grouping with Arabic normalisation
  - independent-origin counting
  - stance-gated corroboration with dispute tracking
  - the corroboration study on ANS
  - ANS is downloaded from the authors' GitHub repository
  - 11 tests
- **0.1.0:** exact-match prototype and the claim-only study on ANS.

## Licence and citation
MIT. See `CITATION.cff`.

## Development

```bash
make install   # dependencies
make test      # unit tests
make lint      # ruff lint and format check
```

Every push runs lint and tests on GitHub Actions.

## Limits

- The brief compares numbers and negations; it does not read numbers written as words ("twelve") or judge sources.
- A matching report is a reason to look, not proof: two outlets can copy the same wrong figure.
- Tested on English and Arabic text only; other languages are not checked.

### Command line

```bash
pip install -e .
mena-verify --help
```

`mena-verify` is installed as a command; the page (`app.py` or `start.command`) works as before.

## One claims ledger with the other research tools

SentinelAid, ConflictLens and MENA verification can write to one shared file:

```bash
python -m mena_verify.claims_cli reports.json --ledger shared.json
```

A claim that another tool has already recorded is joined rather than added again: the same place, and at least half
of the meaningful words in common. The joined entry keeps:
- every source, link and figure;
- which tools found it;
- the most cautious confidence. When the tools disagree, the entry is marked for a person to check.

The ledger counts a claim once across the three tools. It does not decide whether the claim is true.

## Researcher's page

```bash
python -m mena_verify.claims_cli reports.json --page          # out/cards.html
```

`cards.html` is one offline page with every claim card. It has:
- filters by confidence and place, and a search box;
- each card's sources, first report, figure history, contradictions and links (only http and https links are made
  clickable);
- a notes box for each card, kept in the browser.


## Use it as an MCP server

MCP (Model Context Protocol) is the open standard agents and AI apps use to find and call each other's tools.
`mena-verify-mcp` (or `python -m mena_verify.mcp_server`) starts mena_verify as an MCP server over stdio, with no extra packages:
its commands become tools that MUAVİN, other agents, or any MCP client can call. Commands that serve, send, publish
or delete are not offered, so a person still takes those steps. A client configuration looks like:

```json
{"mcpServers": {"mena-verify": {"command": "mena-verify-mcp"}}}
```

## Authors

**Muzammal Hussain**

Software engineer, data scientist and AI researcher based in Glasgow, United Kingdom (ORCID: [0009-0001-2570-5686](https://orcid.org/0009-0001-2570-5686)).

## Claim cards across sources

A code-only tool for the reports you have collected (CSV/JSON with `source,date,url,text`, or saved RSS and Atom
files):

```bash
python -m mena_verify.claims_cli reports.csv saved_feed.xml --names private_names.txt --labels verdicts.json --docx --out out
```

- claims pulled from each report (who says it, what, how many, where, when) and joined when they describe the same
  event in different words
- who carries whose story, from named citations or shared wording; copies never count as independent sources, and a
  test adds copy sites to check that the count holds
- first source to report each claim, the figure range, and how the figure changed over time
- a card per claim with sources, contradictions and confidence; a source graph and confidence chart in the four
  project colours; a timeline
- figures checked across translations (Arabic and Persian digits read), private names masked, a dated and hashed
  archive of every source
- agreement with fact-checkers' verdicts when you supply them (`--labels`)
- CSV, Word and a short summary in English, Roman Urdu and Arabic

## Reports in other languages

Counts of people killed, injured and displaced are also read from reports in Arabic, Persian, Urdu, Turkish,
Russian, Ukrainian and French. Arabic-Indic and Persian digits are converted and words for thousand and million
applied; each claim keeps the sentence in its original words so a reader of the language can check it. The keyword
lists in `figures_ml.py` are open to correction by native speakers.

## Time and format checks (from the ChronoFact and artefacts papers)

Every run writes `checks.md`:

- **Dates**, after ChronoFact-AgentBench ([doi:10.5281/zenodo.24356041](https://doi.org/10.5281/zenodo.24356041)):
  a report dated before the claimed event cannot support it, and a claim in present-time wording ("still",
  "currently", "as of") whose newest report is over 30 days old is marked time-sensitive.
- **Format artefacts**, after "Reading the Format, Not the Facts"
  ([doi:10.5281/zenodo.24370943](https://doi.org/10.5281/zenodo.24370943)): Markdown headings, bullet lists, bold,
  verdict words and summary phrases are flagged and stripped before claims are compared, so no report is weighed
  for its format.

## Everything on this computer

MENA makes no network calls: reports are read from files, the page runs on 127.0.0.1, and a test runs the whole
pipeline with the network switched off.
