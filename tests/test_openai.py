from datetime import date
import unittest
from unittest.mock import patch

from scripts import collect as c


class Releases(unittest.TestCase):
    def setUp(self):
        output = patch("builtins.print")
        output.start()
        self.addCleanup(output.stop)

    def release(self, ids, withdrawn=(), sha="a"):
        history = "## December 14, 2026\nSee [update](CONTENTS.md#family-385)\n## December 12, 2026\n"
        contents = ""
        for key in ids:
            history += f"[family {key}](CONTENTS.md#family-{key})\n"
            label = "Withdrawn" if key in withdrawn else "Proves the stated conjecture."
            contents += (f'<a name="family-{key}"></a>**{key}. Result {key}.** {label} ([Lean](lean/docs/{key}.md))\n'
                         f'&emsp;[Primary](preprints/Claim-{key}/paper.pdf)\n'
                         f'&emsp;[Second](preprints/Other-{key}/paper.pdf)\n')
        with patch.object(c, "research_version", return_value=sha*40) as version, \
                patch.object(c, "fetch", side_effect=[history, contents]):
            result = c.openai_math()
        version.assert_called_once_with("openai/math")
        return result

    def test_grouping_first_date_and_proof_scope(self):
        rows = self.release([381, 384, 385], withdrawn=[384])
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["date"], "2026-12-12")
        self.assertEqual(row["status"], "Author report")
        self.assertTrue(row["url"].endswith("a"*40 + "/preprints/Claim-385/paper.pdf"))
        self.assertTrue(row["related"][-1]["url"].endswith("/lean/docs/385.md"))

    def test_all_same_day_releases_survive_repeated_refresh(self):
        today = date(2026, 12, 15)
        keys = list(range(382, 389))
        rows = c.sync(c.OPENAI, self.release(keys), {}, set(), today)
        self.assertEqual(len(rows), 7)
        old = {row["id"]: row for row in rows}
        self.assertEqual(rows, c.sync(c.OPENAI, self.release(keys, sha="b"), old, set(), today))
        self.assertEqual(c.sync(c.OPENAI, rows, {}, set(), date(2026, 12, 11)), [])

    def test_missing_family_fails_instead_of_quietly_skipping(self):
        with self.assertRaisesRegex(ValueError, "missing catalogue"):
            self.release([382])
