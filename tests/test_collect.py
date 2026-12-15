"""Offline fixtures exercise the live adapters and the publication boundary."""

from datetime import date
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import collect as c


def paper():
    return dict(id="distant-star", field="astronomy", title="A previously unknown star",
                summary="The team found a distant star.", publication_date="2025-01-01",
                source_type="paper", verification_status="verified",
                source_review={"date": "2025-01-02"}, source_url="https://arxiv.org/abs/2501.12345",
                relevance={"validation": 3, "novelty": 4},
                evidence=dict(ai_role="The network detected the star.", tested="New images.",
                              unknown="Distance remains uncertain.", evidence_urls=["https://arxiv.org/abs/2501.12345"],
                              test_type="direct test", publication_status="Preprint"))


def proof(n):
    return dict(id=f"proof-{n}", source=c.MATH, title=f"Conjecture {n}", date=f"2025-01-{n:02}",
                url=f"https://github.com/{c.REPO}/tree/main/results/result-{n}/", body=["Proof."], related=[])


class Adapters(unittest.TestCase):
    def test_math_requires_lean_credit_date_and_complete_scope(self):
        slugs = ["yes", "partial", "unattributed", "pending", "external", "undated"]
        readme = "# Catalogue\n## Results\n" + "\n".join(
            f"| [Result](results/{s}/) | {'⬜' if s == 'pending' else '✅'} |" for s in slugs
            if s != "unattributed") + "\n## How to cite\nCinna Davis and GPT-6.2 Astra\nCredit [someone](results/external/)"
        contents = "\n".join(f"| [Finding](results/{s}/) | The result. | "
                             f"{'Partial' if s == 'partial' else 'Complete'} | Evidence |" for s in slugs)
        history = "## 4 July 2025 — Updates\n" + "\n".join(f"[Proof](results/{s}/)" for s in slugs[:-1])
        history += "\n## 2025-04-01 — Addition\n[First](results/yes/PROOF.md)"
        with patch.object(c, "fetch", side_effect=[json.dumps({"sha": "a"*40}), readme, contents, history]):
            rows = c.maths()
        self.assertEqual([(r["id"], r["date"]) for r in rows], [("proof-yes", "2025-04-01")])
        self.assertIn("a"*40, rows[0]["url"])

    def test_current_catalogue_attribution_and_credit_exclusions(self):
        readme = ("Notes curated by OpenAI Codex and [Cinna Davis](site).\n## Results\n"
                  "| [One](results/one/) | ✅ | [Two](results/two/) | ✅ |\n"
                  "## Checking\n### Contributor credits\nCredit [external](results/two/)")
        contents = "\n".join(f"| [Title](results/{s}/) | Finding. | Complete | Evidence |"
                             for s in ("one", "two"))
        history = "## 15 December 2026\n[One](results/one/) [Two](results/two/)"
        with patch.object(c, "fetch", side_effect=[json.dumps({"sha": "a"*40}), readme, contents, history]):
            rows = c.maths()
        self.assertEqual([r["id"] for r in rows], ["proof-one"])
        self.assertIn("curators", rows[0]["role"])

    def test_science_filters(self):
        wrong = [dict(title="A model launch"), dict(source_type="press release"),
                 dict(verification_status="needs verification"), dict(source_url="https://unknown.invalid/"),
                 dict(source_url="https://doi.org/10.1234/../redirect"),
                 dict(relevance={"validation": 5, "novelty": 3}), dict(source_review={})]
        inputs = [paper()] + [paper() | change for change in wrong]
        for key, value in (("test_type", "retrospective or benchmark"), ("ai_role", "Manuscript editing."),
                           ("publication_status", "Announcement only"), ("unknown", "")):
            item = paper()
            item["evidence"][key] = value
            inputs.append(item)
        with patch.object(c, "fetch", return_value=json.dumps(inputs)):
            self.assertEqual([x["id"] for x in c.papers()], ["science-distant-star"])

    def test_datacite_requires_matching_version(self):
        attributes = dict(doi="10.48550/arxiv.2501.12345", state="findable",
                          titles=[{"title": "A new star"}], creators=[{"familyName": "Doe"}],
                          dates=[dict(date="2025-01-01T02:00:00Z", dateType="Submitted", dateInformation="v1")])
        row = dict(url=paper()["source_url"], status="Preprint", date="2025-01-01")
        with patch.object(c, "fetch", return_value=json.dumps({"data": {"attributes": attributes}})):
            self.assertFalse(c.confirm(row | {"url": row["url"] + "v2"}))
            self.assertTrue(c.confirm(row))
        self.assertTrue(row["url"].endswith("v1"))
        self.assertEqual(row["author"], "Doe")

    def test_crossref_rejects_wrong_date_type_and_retracted_work(self):
        record = {"DOI": "10.1234/example", "type": "journal-article", "title": ["Discovery"],
                  "author": [{"family": "Doe"}], "published": {"date-parts": [[2025, 1, 1]]}}
        row = dict(url="https://doi.org/10.1234/example", status="Peer reviewed", date="2025-01-01")
        with patch.object(c, "fetch", return_value=json.dumps({"message": record})):
            self.assertTrue(c.confirm(row))
            self.assertFalse(c.confirm(row | {"date": "2025-01-02"}))
            self.assertFalse(c.confirm(row | {"status": "Preprint"}))
        record["title"] = ["Retracted article"]
        with patch.object(c, "fetch", return_value=json.dumps({"message": record})):
            self.assertFalse(c.confirm(row))


class Publication(unittest.TestCase):
    def setUp(self):
        source = patch.object(c, "openai_math", side_effect=OSError("test outage"))
        source.start()
        self.addCleanup(source.stop)
        printer = patch("builtins.print")
        printer.start()
        self.addCleanup(printer.stop)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.output = Path(folder.name) / "automatic.json"
        self.curated = Path(folder.name) / "collection.json"

    def test_idempotence_limits_future_dates_and_source_outage(self):
        rows = [proof(n) for n in range(1, 8)] + [proof(9) | {"date": "2900-01-01"}]
        with patch.object(c, "papers", side_effect=OSError("test outage")), patch.object(c, "maths", return_value=rows):
            self.assertEqual(c.collect(self.output, self.curated), [c.OPENAI, c.SCIENCE])
            original = self.output.read_bytes()
            self.assertEqual(len(c.read(self.output)), 5)
            c.collect(self.output, self.curated)
            self.assertEqual(original, self.output.read_bytes())
            rows.extend(proof(n) for n in range(10, 14))
            c.collect(self.output, self.curated)
            self.assertEqual(len(c.read(self.output)), 8)

    def test_failures_preserve_last_snapshot(self):
        original = json.dumps([proof(1)])
        self.output.write_text(original)
        with patch.object(c, "papers", return_value=[]), patch.object(c, "maths", side_effect=KeyError("schema")):
            with self.assertRaises(RuntimeError):
                c.collect(self.output, self.curated)
        self.assertEqual(original, self.output.read_text())
        with self.assertRaises(ValueError):
            c.collect(self.curated, self.curated)

    def test_dedup_curated_and_urls(self):
        curated = proof(1) | {"title": "Conjécture — 2", "related": [{"url": proof(3)["url"]}]}
        self.curated.write_text(json.dumps([curated]))
        with patch.object(c, "papers", return_value=[]), patch.object(c, "maths", return_value=list(map(proof, range(1, 5)))):
            c.collect(self.output, self.curated)
        self.assertEqual(c.read(self.output), [proof(4)])
        self.assertEqual(c.canonical("https://arxiv.org/pdf/2501.12345v2.pdf"), c.canonical(paper()["source_url"]))
        self.assertEqual(c.canonical(proof(1)["url"]), c.canonical(proof(1)["url"].replace("main", "abcdef")))
        self.assertEqual(c.canonical("https://www.nature.com/articles/abc"), c.canonical("https://doi.org/10.1038/abc"))
        self.assertEqual(c.canonical("https://www.science.org/doi/10.1126/abc"), c.canonical("https://doi.org/10.1126/abc"))

    def test_bulk_removal_rejected(self):
        with self.assertRaises(ValueError):
            c.sync(c.MATH, [proof(5)], {str(i): proof(i) for i in range(1, 5)}, set(), date.today())


class GitReference(unittest.TestCase):
    def test_read_only_fallback(self):
        limit = c.HTTPError("https://api.github.com",403,'rate limited',{},None)
        with patch.object(c,"fetch",side_effect=[limit,OSError("stop after first file")]) as fetch, \
             patch.object(c.subprocess,'check_output',return_value='c'*40+'\trefs/heads/main') as git:
            with self.assertRaisesRegex(OSError,'stop after first file'):
                c.maths()
            self.assertIn('ls-remote',git.call_args.args[0])
            self.assertIn('c'*40,fetch.call_args.args[0])


if __name__ == "__main__":
    unittest.main()
