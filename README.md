# AI Perspectives Map

A database of who argues what about the development of AI. It records 17 camps (groups of organizations and
people who share a perspective), the organizations and people in them, the documents they have
published, and 50 claims that the debate turns on. For each camp and claim it records whether the camp's own
documents support, qualify or dispute the claim, with a verbatim quote from the document that says so.

The map started from a seed written by a person: a list of camps with their definitions, rules for the agents and
examples of how to extract information from a document. AI agents extended and structured it. Scripts check every
quote against an archived copy of its document. A human reviewed the result, and nobody has audited it row by row.
In a later step two models from other companies read the cited documents again, and fixed rules corrected the
positions from the three readings.
[How the map was made](#how-the-map-was-made) says what was checked by whom, and
[Limitations](#limitations) says what that leaves open.

[![Claims by camp: supports, qualifies, disputes](graph/agreement_matrix.png)](https://huggingface.co/spaces/kelkalot/ai-perspectives-map)

The picture links to the [explorer](https://huggingface.co/spaces/kelkalot/ai-perspectives-map), where the labels
can be read and every cell opens its quote.

The snapshot is from 2026-12-05. It is tagged `snapshot-2026-12-05` in this repository and in the dataset on
Hugging Face, so that this version stays retrievable when the tables change. The first release, from before the
independent check, is tagged `snapshot-2026-12-04`. `python scripts/validate.py` prints the counts:

```
961 entities: 17 camps, 228 orgs, 271 people, 395 documents, 50 claims; 2738 edges, 418 career stints, 416 positions
verified: orgs 219/228, people 265/271, careers 405/418, edges 2642/2738, positions 416/416
0 errors, 61 warnings
```

The warnings are 56 documents that have no extract, because only the outside models of the independent check
read them, and the five counts of `data/consistency.csv`.

## Where to start

| you want | open |
|---|---|
| the picture above as a page you can click through: the quote behind a cell, the documents cited for it and what each one says | `graph/index.html` (download the repository and open the file; it works offline) |
| that page without downloading anything | the Space at https://huggingface.co/spaces/kelkalot/ai-perspectives-map |
| the same as one long table | [graph/findings_summary.md](graph/findings_summary.md) |
| the stance of one camp on one claim | [data/positions.csv](data/positions.csv) |
| who works where, who funds whom, who wrote what | `graph/connections.html` |
| camps and claims as a network | `graph/claims_graph.html` |
| what a document says, in its own words | `data/extracts/<ID>.json`, or all of them in [data/key_findings.csv](data/key_findings.csv) |
| the tables in Python, with `load_dataset` | the dataset at https://huggingface.co/datasets/kelkalot/ai-perspectives-map |
| the same data in Gephi or Cytoscape | `graph/*.graphml` |
| to report a wrong row or a miscoded stance, or to ask for a removal | [Corrections](#corrections) |

## The camps

A camp is a group of organizations and people who share a perspective; the word does not imply opposing
sides. It is this map's grouping: the members argue from a shared position and cite each other. Nobody in
the data has signed up to a camp, and members of a camp disagree with each other on particular claims. The
camp of an organization or person is a classification made from the documents the map cites.

| ID | camp | orgs | people | documents | positions | of which one source |
|---|---|---|---|---|---|---|
| C1 | Measurement and safety ecosystem | 14 | 51 | 28 | 33 | 6 |
| C2 | AI as normal technology | 5 | 10 | 17 | 30 | 14 |
| C3 | Economists | 11 | 14 | 28 | 15 | 11 |
| C4 | Technical dissenters on the paradigm | 4 | 13 | 27 | 23 | 16 |
| C5 | Critical and sociotechnical | 13 | 23 | 23 | 24 | 6 |
| C6 | Practitioners and independent observers | 4 | 6 | 17 | 24 | 15 |
| C7 | Frontier labs and builders | 10 | 13 | 37 | 43 | 15 |
| C8 | Existential-risk and pause advocates | 6 | 11 | 18 | 27 | 13 |
| C9 | Accelerationists and techno-optimists | 6 | 13 | 18 | 26 | 14 |
| C10 | National-security and geopolitical strategists | 12 | 16 | 36 | 38 | 18 |
| C11 | Governance, regulators and standards bodies | 19 | 21 | 30 | 33 | 11 |
| C12 | Chinese AI ecosystem | 15 | 15 | 17 | 26 | 6 |
| C13 | Transformative-growth economists | 5 | 10 | 17 | 18 | 11 |
| C14 | AI welfare and moral status | 6 | 8 | 7 | 10 | 5 |
| C15 | Creators, rights-holders and organized labor | 16 | 10 | 13 | 8 | 6 |
| C16 | Global majority and AI for development | 10 | 18 | 15 | 18 | 7 |
| C17 | Faith and humanist institutions | 6 | 10 | 11 | 20 | 12 |

Another 66 organizations, 9 people and 36 documents have no camp: funders, universities, courts, journalists,
former employers, surveys. Public opinion is not a camp, so survey documents carry none.
"One source" counts the positions that rest on a single organization or author team
(see [Scope](#scope-how-much-of-the-camp-a-position-speaks-for)).

## Positions

A row in `data/positions.csv` says that a camp `supports`, `qualifies` or `disputes` a claim. `qualifies`
means the camp's documents accept part of the claim or accept it with a condition. Each row carries:

- `evidence_doc_ids`: the documents that state the stance,
- `quote_doc` and `quote`: one of those documents and the passage in which it states it,
- `locator`: the PDF page of the quote, computed from the archived text,
- `note`: who says what, in a sentence or two, with page numbers,
- `scope`: how much of the camp the row speaks for,
- `confidence`: `verified` if the quote was found in the archived text of `quote_doc`,
- `check` and `change`: how [the independent check](#the-independent-check) read the row and what it changed,
- `partial_doc_ids` and `dissent_doc_ids`: documents of the camp that state the stance in part or take another
  position, and documents that say the opposite. They are kept apart from the evidence,
- `quote_doc_2` and `quote_2`: a second quote from another source, where the check found one.
  `quote_chosen_by` and `quote_2_chosen_by` name the reader that picked each quote, and `quote_year` is the
  year of `quote_doc`.

A camp with no row for a claim has no stated position that the map found. That is different from having no
opinion.

### Scope: how much of the camp a position speaks for

One member's document is not the camp's view. The `scope` column says which case a row is, and the matrix
prints it under the stance.

| scope | meaning | in the matrix | rows |
|---|---|---|---|
| `camp` | documents from more than one member, or a statement many of them signed | no mark | 185 |
| `split` | members state different stances; the stance is `qualifies` and the note says who says what | *camp split* | 38 |
| `dissent` | the stance is the camp's main line and the note names a member who dissents | *with dissent* | 7 |
| `single` | all evidence comes from one organization or one author team; the rest of the camp is silent | *one source* | 186 |

Since the independent check, `scope` counts only the documents that the check confirmed for the row's stance.
A row whose second source was read as a partial statement is therefore `single`. So is a row whose second
source the check could not settle or could not read: nine `single` rows still list such a document in
`evidence_doc_ids`, one of them a book. A row the check left `unresolved` keeps the scope it was coded with.

### Claim status

The status in `data/claims.csv` is computed from the stances by `scripts/seed_claims.py`. With *s*, *q*, *d*
the number of camps that support, qualify and dispute, and *n* their sum:

| status | rule | claims |
|---|---|---|
| `agreed` | every camp with a position supports, and at least four camps have one | 3 |
| `mostly-agreed` | nobody disputes; supporters are at least as many as qualifiers | 11 |
| `qualified` | qualifiers are the largest group and nobody takes the opposite side, or both sides exist and qualifiers are more than half of the camps | 12 |
| `mostly-rejected` | nobody supports; disputers are at least as many as qualifiers | 2 |
| `rejected` | every camp with a position disputes | 0 |
| `leans-for` | supports and disputes both occur; the disputers are one camp or fewer than half the supporters | 6 |
| `leans-against` | the mirror image | 5 |
| `contested` | one camp supports and one disputes | 1 |
| `polarized` | supports and disputes both occur, at least two camps each, neither side more than double the other | 9 |
| `narrow` | two or three camps have a position and none opposes another: too few to call agreement | 1 |
| `single-camp` | fewer than two camps have a position | 0 |

The three `agreed` claims: closed models lead open-weight models by less than a year (K21), agents cannot be
reliably defended against prompt injection (K28), and developers cannot protect model weights against a
top-priority state actor (K34). The nine `polarized` claims include continuation of the exponential
capability trend through about 2030 (K02), arrival of transformative AI within about five years (K08),
catastrophic or existential risk this decade (K12), and whether alignment is on track (K36).

`status_multi_source` in `data/claims.csv` is the status computed without the one-source rows. It differs
from `status` for 32 of the 50 claims.

Read the status together with the row. The count is per camp, and a *camp split* cell counts as one
qualifier, so it can hide a member that rejects the claim: K23 has Anthropic, California and New York on
the other side from the rest of their camps. A claim states one thing; where camps accepted one half of an
earlier wording and not the other, the claim was split in two (K36 and K49, K44 and K50).

## How the map was made

The map started from a seed written by a person. The seed had three parts: a list of camps with their definitions, the
rules the agents work by (they are in [`CLAUDE.md`](CLAUDE.md), which has been extended since), and examples of
how to extract information from a document. The map has 17 camps now. The agents added the camps the seed did
not have, and the organizations, people, documents, claims and positions.

The work was done with [Claude Code](https://claude.com/claude-code), Anthropic's coding agent, working in this
repository under that person's direction. A lead agent wrote the scripts, planned the work and merged
the results. It handed reading and research to subagents (Claude Opus), each with a written brief and one
slice of the work: a set of documents to read, a camp to research, a set of rows to verify. A subagent
returned one result file and wrote nothing to the tables. The lead agent merged the result files with a
script that applies the rules below, and decided the cases the rules do not settle.

| step | done by | checked by |
|---|---|---|
| The seed: a list of camps with their definitions, the rules for the agents, examples of extracting information from a document | a person | the later steps |
| Extending the seed: further camps, and the organizations, people, documents and claims | lead agent and subagents, from searches and from the model's own knowledge; a row with no opened source behind it is `memory` | the later steps |
| Download of each document into `library/` | script (`fetch_papers.py`); a person downloaded the 11 documents whose sites refuse automated clients | file hashes in `data/library_manifest.csv` |
| Reading each document, recording its key findings with verbatim quotes | subagents, one extract per document (`data/extracts/`) | script: every quote must be in the archived text |
| Coding a camp's stance on a claim, choosing the quote | subagents propose, lead agent decides | script: the quote must be in the archived text, otherwise the row is not `verified` |
| Checking each further cited document against its row | a second subagent pass (`data/position_checks.csv`) | script for the quote; the verdict is the agent's |
| The independent check: every cited document read again, against every claim | two models from other companies (`jurors.json`), which see neither the camp nor the stance and quote on record; fixed rules in `jury_recode.py` combine their readings with the agent's | script: a new quote must be in the archived text; a row no rule settles keeps the stance, scope and quote it was coded with and is marked `unresolved` |
| Roles, employers, funders, links between organizations | subagents, from organization pages, papers and press | `verified` only if the agent opened the page in `evidence_url` and it states the fact |
| Search for missing groups, second sources for one-source rows | subagents | as above |
| Merging, camp assignment, claim wording, splits and dissents | lead agent | human review |
| Review of the data | a person | |

### What the scripts guarantee

- **IDs and references.** Every entity has one row in `data/core.csv`; every table and edge refers to an
  existing ID (`validate.py`).
- **Quotes.** The quote of each of the 416 positions and of each of the 2,004 key findings is found in the
  archived text of its document (`seed_claims.py`, `build_findings.py`). The search forgives layout only:
  whitespace, typographic quotes, line-break hyphens, margin line numbers in court filings, numbered citation
  marks, ligatures a PDF font drops, and one page header or footnote in the middle of a quote.
- **Quotations inside notes.** Every phrase in quotation marks in a position note is found in a document the
  row cites, or in a document of the same camp that the note uses as context (`check_note_quotes.py`: 432
  phrases, 0 not found). Notes that quote a Chinese source in English say that the quotation is translated,
  and those are not checked.
- **Status and confidence are computed.** Nobody types a claim's status or a position's confidence.
- **Sources.** `validate.py` warns when an `evidence_url` is on an aggregator, a mirror or Wikipedia. A site
  that refuses automated clients is not worked around; its rows stay `memory` or the file is downloaded by hand.

### What is an agent's judgement

A found quote shows that the document contains those words. These decisions were made by an AI agent and are
not guaranteed by any script:

- which camps exist, and which camp an organization, a person or a document belongs to;
- how a claim is worded, and when a claim is split in two;
- whether a quoted passage amounts to `supports`, `qualifies` or `disputes`. This is the one decision the
  independent check below tests;
- whether each further cited document states the same stance. `data/position_checks.csv` holds 675 such
  readings of a document against a claim: 410 `stated`, 222 `partly`, 41 `not_stated`, 2 `contradicted`.
  Documents judged `not_stated` were taken out of the row's evidence. Of the two `contradicted` ones, one is
  kept and named in the note as dissent inside the camp; the row of the other (K03/C6) was removed by the
  independent check. Five citations are to books, which are recorded but not
  archived, so nothing checks them;
- whether a web page states a role, a funder or a link (`confidence = verified` records that an agent opened
  the page and read the fact there).

### The independent check

Two models from other companies, `gpt-6.2-sol` (OpenAI) and `gemini-4-carbon` (Google), read 321 archived
documents against all 50 claims: every document that a position cited or that had been checked against one,
and the 56 documents of the search described below. The 64 archived documents that no position cites were not
read. The models saw the text and the claims. They did not see the camp, the stance or the quote the map had
recorded. Fixed rules in `scripts/jury_recode.py` then set their two readings of a document
next to Claude's. A reading stands when both outside models give it, or when one of them and Claude give it.
On documents of camp C7, which Anthropic belongs to, Claude has no vote. No agent decides what the rules leave
open: such a row keeps the stance, scope and quote it was coded with and is marked `unresolved`.

Of the 354 positions coded before the check, 313 kept their stance, 24 changed it, 4 split rows became a
single stance, and 13 were removed because the readings found no stance on the claim in the cited documents.
75 positions were added where both models found the same stance in a document of a camp that had no row.
Nine of them are split rows, because the camp's documents were read as different stances.
`scope` now counts only confirmed documents, which moved 57 rows from `camp` to `single`.

For the 41 one-source rows that decide a claim's status on their own, agents then searched for a second
document from another member of the camp. The two models read the 56 documents that were found and could be
archived. No agent read them for stance, so they have no extract, and they enter a row only through the rules
above.

| `check` | who reads a cited document as the row's stance | rows |
|---|---|---|
| `three_readers` | Claude and both outside models | 167 |
| `outside_agree` | both outside models; Claude read it differently or had no reading of it | 112 |
| `two_of_three` | Claude and one outside model | 76 |
| `split_confirmed` | a split row: the readers find two positions in the camp's documents | 13 |
| `unresolved` | the readers disagree and no rule settles it, or (one row) the quote they chose was not found; stance, scope and quote are as Claude coded them | 48 |

`change` says what the check did to a row: `none`, `relead` (a new lead quote), `scope_changed`,
`stance_changed`, `unsplit` or `added`.

The tables as they were before the check are in `data/history/` (`positions_before_check.csv`,
`claims_before_check.csv`). The removed rows are in `positions_removed.csv`, and the one correction that was
not applied is in `not_applied.csv`.
`python scripts/seed_claims.py --as-coded` writes the tables without the corrections. Every reading by the
two models, with its quote, is in `data/jury/jury_readings.csv`.

### Human review

A person wrote the seed, directed the work, downloaded the documents the fetcher was refused, read the
resulting data and wrote review comments. The agents revised the data in response. Review comments led, among other changes,
to the status rule for lopsided disagreements (`leans-for`, `leans-against`), to the `narrow` status for
claims that only two or three camps address, to the split of two compound claims, and to moving individual
people and rows to another camp.

The review was a reading of the data. It was not an audit: no person has compared each row with its source.

## Limitations

- **No row-by-row human check.** The quotes are in the documents; whether each quote carries the stance, and
  whether each person and organization is in the right camp, rests on agents' readings and one person's review.
  Read the quote before relying on a cell.
- **There is no sampling frame.** The map started from one person's list of camps. Agents searched for
  camps the seed did not have, and they took the organizations, people, documents and claims from searches
  and from the language model's own knowledge. What is in the map depends on that seed, on those searches
  and on what the model knows. Groups that publish
  little in English, or little at all, are thin or absent.
- **The agent's maker is in the map.** Claude is built by Anthropic, which is one of the organizations in
  camp C7. The classification rules are the same for every organization. In the independent check two models
  from other companies read the cited documents again, and on documents of camp C7 Claude has no vote. Which camp
  an organization belongs to and how a claim is worded were not part of that check.
- **Three models agreeing is not proof.** The independent check compares the readings of three language
  models, and they can share a mistake. No person has audited the corrected rows. The 48 rows the rules
  did not settle keep the stance Claude coded (`check = unresolved`).
- **Coverage is uneven.** C1 has 51 people and C14 has 8. C15 has 8 positions and C14 has 10.
  Most sources are from the US and the UK. Four Chinese-language documents are quoted in Chinese, and a
  note that gives such a passage in English says that it is a translation.
- **Almost half of the positions have one source.** 186 of 416 positions (45%) rest on one organization or
  author team and are marked *one source*. Before the independent check it was 100 of 354. The check counts
  only the documents it confirmed for a row's stance, and 50 of the 75 positions it added rest on one source.
  For C2 it is 14 of 30, because Narayanan and Kapoor write most of that camp's documents.
- **The matrix counts camps.** It does not measure how many people hold a view, and a camp with four
  organizations counts as much as a camp with nineteen.
- **Some rows are unverified.** 9 organizations, 6 people, 13 career stints and 36 edges are `memory`:
  written from the model's knowledge, or resting on a page that refuses automated clients. Funding links are
  verified only where an organization's own page, a public filing or a paper's acknowledgements state them.
  Another 60 `evidences` edges are `memory` because the row holds no quote from the document: the independent
  check put 39 of these documents into their row, and for the other 21 it replaced the row's quote, which had
  come from that document. The models' quotes are in `data/jury/jury_readings.csv`.
- **It is a snapshot.** Roles and web pages change. Dynamic pages are archived as they were when fetched;
  the signature counts of open letters are those of the fetch date in `data/library_manifest.csv`.
- **Eleven documents were checked against a hand-downloaded copy,** which for two of them is a different
  version from the URL in the row (the extract says which). One document, a Senate hearing record, has scanned pages
  that were read by OCR.

## What is in the repository

```
data/
  core.csv              one row per entity of any type, with its stable ID; everything else refers to it
  camps.csv             the camps and their core claim
  orgs.csv              organizations: type, founded, HQ, camp, funders, notes
  people.csv            people: current organization, role, earlier affiliations, camp
  careers.csv           one row per person and organization: role, dates, current / concurrent / former
  papers.csv            documents: title, year, authors, organization, camp, URL
  claims.csv            claims, with topic and computed status; status_multi_source is the status without one-source rows
  positions.csv         camp × claim: stance, evidence documents, quote, scope, and how the independent check read the row
  edges.csv             every relationship between two IDs (funds, co_authored, formerly_at, supports, ...)
  extracts/<ID>.json    one file per document that was read: key findings with verbatim quotes
  key_findings.csv      all findings from extracts/
  position_checks.csv   what each cited document says about each claim (stated / partly / not_stated / contradicted)
  library_manifest.csv  each archived document: URL, fetch date, SHA-256 of the file and of its text
  fetch_log.csv         log of fetch_papers.py
  consistency.csv       where a document's check and its row disagree; a list, nothing is resolved there
  history/              positions and claims as they were before the independent check, the rows it removed and the correction it did not apply
  jury/                 the independent check: each model's reading of each document and claim, and the corrections
graph/
  index.html            the explorer: claims × camps as one page; click a cell for its quote, its sources and their checks
  agreement_matrix.png  claims × camps, rows grouped by status
  findings_summary.md   the same as a table, then every claim with the quotes behind it
  claims_graph.html     camps and claims as a network; edge colour is the stance, the quote shows on hover
  connections.html      organizations, people and documents; filter by camp; career paths on hover
  connections_orgs_people.html   the same without documents
  *.png, *.graphml      static versions and exports for Gephi or Cytoscape
  vendor/               vis-network, vendored so the HTML files work offline
scripts/
  seed_data.py          the lists of camps, organizations, people, documents and edges; writes their CSVs
  seed_claims.py        claims and positions; computes status and confidence
  seed_careers.py       career stints; derives each person's current organization and role
  fetch_papers.py       downloads the documents into library/ and extracts their text
  build_findings.py     compiles extracts/ into key_findings.csv and position_checks.csv; checks every quote
  build_manifest.py     writes library_manifest.csv
  validate.py           checks IDs, references, relations, careers, evidence and quotes
  check_note_quotes.py  checks the quotations inside position notes
  consistency.py        writes consistency.csv
  jury_recode.py        the independent check: sends the documents to the models in jurors.json and applies the rules
  build_graph.py, build_claims_graph.py, camp_style.py   the charts
  build_explorer.py     writes graph/index.html
CLAUDE.md               the conventions the agents work under
jurors.json             the two outside models of the independent check and their settings
CITATION.cff            how to cite the map
.github/                the issue form for corrections
```

IDs are stable and their prefix gives the type: `C1` camps, `O_` organizations, `P_` people, `D_` documents,
`K01` claims. `confidence` is `verified` or `memory` in every table.

An extract has the document's key findings, its checks against positions (`positions_check`), and stances
the reader found that no position cites (`additional_stances`). `bibliographic.notes` says which version of
the document is archived and what its title page gives beyond the short citation in `papers.csv`.
`extracted_by` and `checked_by` are the labels of the subagent runs that wrote the extract and the check
(`g-...` read one camp's documents, `x-...` was a checking pass, `lead` is the lead agent).

The downloaded documents are not in the repository, because most of them are under their publishers'
copyright. `data/library_manifest.csv` lists each one with its URL, fetch date and hash, and the quotes and
findings taken from them are in `data/`.

### Relations in `edges.csv`

`funds` · `provides_access` · `provides_infrastructure` · `supplies_data` · `partners_with` · `spun_out` ·
`co_authored` · `investigated_with` · `part_of` · `sits_on_panel` · `chairs` · `secretariat` · `reviewed` ·
`builds_on` · `rebuts` · `attacks` · `amplifies` · `lineage` · `led_to` · `benchmark_adopted_by` · `reports_on` ·
`same_event` · `hosts` · `works_at` · `formerly_at` · `published` · `supports` · `qualifies` · `disputes` · `evidences`

- `published` is generated from `papers.org_id`: the organization that issued the document, or the lead
  authors' institution when the publisher is a journal or a press. A sole author's own essay also gets a
  `published` edge from the person.
- `part_of` links organizations (a lab inside a university, a member of a coalition). A person's second
  role is a `concurrent` career stint.
- `reviewed` is for organizations listed as reviewers of a report. They are not panel members.
- `attacks` covers lawsuits as well as written attacks; the note says which.
- `supports`, `qualifies`, `disputes` run from a camp to a claim; `evidences` runs from a document to a claim.

## Using and rebuilding

To read the data you need nothing but the files. To rebuild the charts:

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install networkx matplotlib numpy
python scripts/validate.py              # 0 errors expected
python scripts/build_graph.py           # graph/connections.*
python scripts/build_claims_graph.py    # graph/agreement_matrix.png, claims_graph.*, findings_summary.md
python scripts/build_explorer.py        # graph/index.html (needs no packages)
```

### Changing the data

The three `seed_*.py` scripts are generators: they overwrite their tables from the Python lists inside them.
To change a fact, edit the list and re-run, in this order:

```bash
python scripts/seed_data.py && python scripts/seed_claims.py && python scripts/seed_careers.py
python scripts/validate.py && python scripts/check_note_quotes.py && python scripts/consistency.py
python scripts/build_graph.py && python scripts/build_claims_graph.py && python scripts/build_explorer.py
```

- **A person**: a tuple in `people` in `seed_data.py` and their stints in `careers` in `seed_careers.py`,
  oldest first. `kind` is `former`, `concurrent` (a second role held now) or `current` (exactly one, last).
  The person's current organization, role and confidence are derived from the stints.
- **An organization**: a tuple in `orgs` in `seed_data.py`, also when it only matters as a former employer.
- **A document**: a tuple in `papers` in `seed_data.py`; prefer a direct PDF URL. Then fetch it, write
  `data/extracts/<ID>.json` in the shape of the existing files, and run `build_findings.py`.
  A book gets "(book)" in its title and is not fetched.
- **A claim or position**: `claims` and `positions` in `seed_claims.py`. A position is `(claim, camp, stance,
  evidence documents, note, quote_doc, quote, scope)`. Leave `scope` out unless the row is `split`,
  `dissent` or `single`. Claim IDs are permanent: append.
- **A relationship**: an `edge(...)` call in `seed_data.py`, with an `evidence_url`, and `verified` only if
  you opened it.

`seed_claims.py` applies the corrections of the independent check (`data/jury/corrections.csv` and
`new_positions.csv`) when it writes the tables. A position you edit in the list is used as you wrote it and
counts as `not_checked` until the check has run again. `python scripts/seed_claims.py --as-coded` writes the
tables without the corrections; `jury_recode.py` must only be run on tables written that way.

### Rebuilding the archive

The quote checks need the documents. Without `library/`, `validate.py` checks everything except the quotes
and says so, `seed_claims.py` keeps the result of the last check for a quote that has not changed, and
`build_findings.py` and `check_note_quotes.py` stop.

```bash
pip install requests pymupdf            # plus pdftotext (poppler); tesseract for the one document with scanned pages
python scripts/fetch_papers.py          # fetches every document that has no file yet
python scripts/build_findings.py        # checks every recorded quote against your copies
```

A page may have changed since the snapshot; compare your file's hash with `data/library_manifest.csv` when a
quote is reported missing. The fetcher identifies itself as an automated client and does not work around
sites that refuse it (ACM, OpenReview, senate.gov, the California legislature, a few institutes). For those,
download the file in a browser:

1. Save it under any name in `library/from_human/`.
2. Copy it to `library/<ID>.pdf`, with the document's ID from `data/papers.csv`.
3. Run `python scripts/fetch_papers.py --retry`. The script adopts the file and extracts its text.

The eleven documents obtained this way are marked `by hand` in the manifest.

Three repairs to text extraction are listed by document ID in `fetch_papers.py`: PDFs whose two columns
come out interleaved are read with PyMuPDF (`PYMUPDF_FIRST`), a PDF whose font drops ligatures has its text
rebuilt from glyph IDs (`GLYPH_FIX`), and scanned pages are read with tesseract and marked `[OCR]`
(`OCR_SCANS`). The quote check itself is the same for every document.

## People named in the data

The data names 271 people. It holds public professional information only: role, employer, earlier
employers, publications and public statements, taken from organization pages, papers and press. It does not
use LinkedIn and does not hold personal details. A career row gives a role and its dates, not the reason a
job ended, and a job known only from a report about a dismissal is left out. One link in `edges.csv` is an exception: it connects the paper "On the Dangers of Stochastic Parrots" to
the founding of DAIR, and its note gives both public accounts of how an author's time at Google ended.

The camp next to a name is this map's classification from the cited documents. It is not a self-description,
and the person may not agree with it. [Corrections](#corrections) says how to have a row changed or removed.

## Corrections

If a stance is miscoded, a quote does not say what its row claims, a camp is wrong, or a row about you or your
organization should be changed or removed:

- open an issue in this repository (there is a form for it: *Correction or removal*), or
- write to michael@simula.no if you would rather not write in public.

Name the row by its ID, or by claim and camp for a position (for example K08 and C7), and give a source where
there is one. Corrections with a source are applied to the seed lists, and the tables and charts are rebuilt.

## How to cite

If you use the data, cite the dataset:

> Riegler, M. A. (2026). AI Perspectives Map: A Database of Who Argues What About the Development of AI. Snapshot of 2026-12-05. Hugging Face. https://doi.org/10.57967/hf/12170

```bibtex
@misc{riegler2026aiperspectivesmap,
  author    = {Riegler, Michael A.},
  title     = {{AI Perspectives Map}: A Database of Who Argues What About the Development of {AI}},
  year      = {2026},
  publisher = {Hugging Face},
  url       = {https://huggingface.co/datasets/kelkalot/ai-perspectives-map},
  doi       = {10.57967/hf/12170},
  note      = {Snapshot of 2026-12-05}
}
```

The DOI belongs to the dataset on Hugging Face, which holds the tables. The scripts, the charts and the account
of the method are in this repository. `CITATION.cff` holds the same entry, and GitHub offers it under "Cite
this repository". To point at one cell, give the claim and camp IDs, for example K08 and C7: the IDs are
stable.

## Licence

Copyright 2026 Michael A. Riegler. The data in `data/` and the charts in `graph/` are under CC BY 4.0
(`LICENSE-DATA`). The code in `scripts/` is under the MIT licence (`LICENSE`). Quotations remain the work of
their authors and are reproduced as short excerpts with their source. `graph/vendor/` contains vis-network
under its own licence.
