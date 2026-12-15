# Where automatic entries come from

AImuseum keeps editor-selected articles in `data/collection.json`. The collector writes a separate `data/automatic.json`. Automatic entries are selected from published records using rules. They have no independent replication or peer review by AImuseum. An empty update is normal.

## OpenAI mathematics releases

The collector reads the [release history](https://github.com/openai/math/blob/main/history.md) and [manuscript map](https://github.com/openai/math/blob/main/CONTENTS.md) at one commit. It covers new families starting at 382 (December 12, 2026), including batches released on the same day. It uses the first dated family link, cites the first manuscript and links to the full family and any Lean scope notes. A release can precede an announcement on X. Work outside this catalogue needs another source.

An **Author report** describes a claim attributed to OpenAI’s internal model. Proof scope can differ between a manuscript and its formalization. The journal makes no determination of priority, correctness or prize eligibility. The catalogue supplies the title and opening finding when it can be rendered as plain text. Editorial versions in `data/edits.json` appear only when their source record exists. Check these on corrections. The collector skips families marked withdrawn or retracted and flags missing catalogue records for investigation.

## Solved Conjectures

[**Solved Conjectures**](https://github.com/1337isnot1337/solved-conjectures), curated by OpenAI Codex and [Cinna Davis](https://itsdavis.com/), supplies titles, findings and formalization scope. Each link pins the result directory to a Git commit. The repository [catalogue](https://github.com/1337isnot1337/solved-conjectures/blob/main/CONTENTS.md#primary-sources) lists the original conjectures and their authors.

The collector reads the ranked results, catalogue and history at one commit. It requires the completed Lean mark, a catalogue scope beginning with “Complete”, and an unambiguous dated history link. It skips entries with separate contributor credits, pending checks, conditional claims, unresolved scope or unsupported mathematical markup. The date is the earliest linked history entry the parser can date. It can differ from the first proof or the completion of formal verification.

**Formal proof** means the authors report a Lean formalization within the stated scope. AImuseum does not run Lean, check whether a formal statement exactly matches the original conjecture or establish priority. The byline identifies the catalogue curators. Earlier versions credited Cinna Davis and GPT-6.2 Astra. The specific division of work can be unknown.

## Scientific papers

Titles, findings, descriptions of the AI contribution and limitations are adapted from **AI Science Tracker, https://aisciencetracker.org/**, under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). AImuseum filters the [discovery catalogue](https://github.com/marcello-pichini/ai-science-tracker/blob/main/data/discoveries.json), shortens excerpts, maps fields and publication labels, and adds bylines and paper links. Each automatic paper links to its evidence page. The original publications retain their respective rights.

The collector checks for a source-reviewed paper in astronomy, biology, chemistry, climate, materials or physics. It requires a reported AI contribution, a test, an evidence link and a stated limitation. The tracker's novelty score must reach 4 of 5 and validation must reach 3 of 5. Eligible tests are direct, prospective, independent, replicated or operational. The collector skips benchmark-only evaluations, announcements, model launches and records awaiting source verification. These are rule-based filters and can miss valid work or admit an incorrect claim.

For each new paper, [Crossref](https://www.crossref.org/documentation/retrieve-metadata/rest-api/) or [DataCite](https://support.datacite.org/docs/api) supplies the byline and confirms the registered identifier and date. An arXiv link points to the matching submission version. These checks establish a bibliographic match. They cannot establish the validity of a result.

- **Peer reviewed** uses the tracker's publication classification and requires a Crossref journal article.
- **Preprint** requires a registered preprint or dated arXiv submission. The study may change before journal publication.

Some publishers restrict access or charge for full text. AImuseum does not require a subscription or API key to collect metadata.

## Refresh and corrections

Run from the project root using Python 3.10 or newer. No packages are required.

```sh
python3 -m unittest discover -s tests -p test_collect.py
python3 scripts/collect.py
```

To preview a fresh import, use `python3 scripts/collect.py --output /tmp/aimuseum-preview.json` with an unused file name. Subsequent runs read that file as the prior snapshot.

- Solved Conjectures and AI Science Tracker each start with up to five entries. Later runs add up to three per source, newer than its oldest retained entry. Late additions at or below that cutoff need manual review.
- Curated entries take precedence on matching IDs, normalized titles, primary URLs and related publication links. Different write-ups of the same finding can escape these checks.
- The collector checks at most 12 new or changed paper registrations per run. It reuses previously matched bylines for unchanged publication identifiers, dates and statuses. It checks the active catalogues again on every run. Corrections and withdrawals can lag upstream records.
- A failed source keeps its previous entries while other sources can update. A sudden loss of more than a quarter of one source's records, allowing at least one removal, triggers the same protection. A failed source causes the separate source-health job to fail even when the rest of the edition publishes. If all three sources fail or the entire existing archive would be emptied, the command fails without replacing the file. Inspect workflow warnings for skipped metadata or removals.
- To correct a result editorially, add a curated entry with the paper or proof link, then run the collector. Report underlying errors to the [math repository](https://github.com/1337isnot1337/solved-conjectures/issues) or [science catalogue](https://github.com/marcello-pichini/ai-science-tracker/issues).

## Solved Conjectures license

The following notice accompanies adapted material from [Solved Conjectures](https://github.com/1337isnot1337/solved-conjectures/blob/main/LICENSE).

```text
MIT License

Copyright (c) 2026 Repository contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## Research first reported on X

Public posts can provide either an article or an additional citation. The automated collector uses links indexed by [Latent Space](https://www.latent.space/feed) and [Hacker News](https://hn.algolia.com/api). It checks up to 20 unprocessed candidate links from the last 45 days per run, prioritizing Cinna Davis. The publisher and post ID must match X’s public oEmbed response. When a post appears truncated or contains shortened links, the collector checks the extended text from FxTwitter against the ID, author handle and visible opening.

A post alone does not qualify. Automated reports require a specific finding and an AI contribution. The usual route compares the author or institution, subject, title terms, date and a complete finding against a linked arXiv preprint. A narrow alternative matches a numbered Erdős claim by Cinna Davis to a single proof in the corresponding GitHub catalogue. Claims with ambiguous, partial or unsupported conditions are withheld. Existing journal entries take precedence when the source matches. Anthropic’s account of the dwarf planet candidate has a specific match rule. Topic and word filters can miss discoveries or pass inaccurate claims. An **Author report** is attributed to the source and has not been validated by AImuseum.

The first Vedamore and hypercube entries were written from the authors’ posts and public research. The Hadwiger article was selected automatically, with a plain-language display title added for the launch. The collector stores full records and additional source references in `data/signals.json`. All published reports use the main journal, archive and RSS. No raw social feed is published. The indexes are incomplete and can lag or change. Individual links may require an X account.

## Historical collection

The ten records in `data/origins.json` extend the journal back to 1976. Dates refer to publications or dated manuscripts. For the Robbins problem the January 1997 date belongs to the manuscript and the article describes the 1996 proof. Each article links to the original evidence. Some publishers limit unauthenticated requests, so these records include additional sources where available. The Atlas spaces discoveries equally in date order, irrespective of elapsed time.
