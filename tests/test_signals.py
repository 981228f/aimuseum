import json
import sys
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import signals

POST = 'https://x.com/GoogleResearch/status/2127502796509651115'
KEY = '2611.32334'
TITLE = 'Hadwiger’s Covering Conjecture in Three Dimensions'
ABSTRACT = 'We prove that eight copies suffice to cover any convex body in three dimensions.'
TEXT = ('We solved the Hadwiger covering conjecture. Solvers on top of Gemini 4 found '
        'a new geometric argument. https://arxiv.org/abs/' + KEY)


def author_record(text=TEXT):
    return {'url': POST, 'author_name': 'Google Research', 'author_url': 'https://x.com/GoogleResearch',
            'html': '<blockquote><p lang="en">' + text + '</p></blockquote>'}


def preprint():
    return TITLE, ABSTRACT, date(2026, 11, 24), ['Aiger, Dror']


class IndexTests(unittest.TestCase):
    def test_x_links_only(self):
        html = ('https://twitter.com/1337isnot1337/status/2125235237471080565?s=20 '
                'https://x.com.invalid/1337isnot1337/status/2125235237471080565 '
                'https://x.com/1337isnot1337/status/not-a-number')
        url, = signals.posts(html)
        self.assertEqual(url, 'https://x.com/1337isnot1337/status/2125235237471080565')
        self.assertEqual(str(signals.submitted(url)), '2026-11-24')

    def test_news_roundup_is_a_link_index(self):
        rss = f"""<rss xmlns:content="http://purl.org/rss/1.0/modules/content/"><channel><item>
        <content:encoded><![CDATA[<li>New theorem <a href="{POST}">Read</a></li>
        <li>New video <a href="{POST}">Watch</a></li>]]></content:encoded></item></channel></rss>"""
        with patch.object(signals, 'fetch', return_value=rss):
            self.assertEqual(list(signals.roundup()), [POST])

    def test_cannot_substitute_another_authors_embed(self):
        bad = dict(author_record(), author_url='https://x.com/other')
        with patch.object(signals, 'fetch', return_value=json.dumps(bad)):
            self.assertIsNone(signals.report(POST))

    def test_reject_rewritten_or_mismatched_long_posts(self):
        intro = author_record('We solved the Hadwiger covering conjecture.…')
        mirror = {'tweet': {'id': POST.split('/')[-1], 'author': {'screen_name': 'GoogleResearch'},
                            'text': 'Actually an unrelated theorem.'}}
        with patch.object(signals, 'fetch', side_effect=map(json.dumps, (intro, mirror))):
            self.assertIsNone(signals.report(POST))

    def test_round_trip(self):
        pages = [json.dumps(author_record()), ''.join(
            f'<meta name="citation_{name}" content="{field}">' for name, field in (
                ('arxiv_id', KEY), ('title', TITLE), ('abstract', ABSTRACT),
                ('author', 'Aiger, Dror'), ('date', '2026/11/24')))]
        with patch.object(signals, 'fetch', side_effect=pages):
            article = signals.article(POST, *signals.report(POST), KEY)
        self.assertEqual(article['status'], 'Author report')
        self.assertIn('eight copies', article['summary'])
        self.assertIn('Gemini 4', article['role'])
        self.assertEqual(article['related'][0]['url'], 'https://arxiv.org/abs/' + KEY)
        self.assertNotIn('…', json.dumps(article, ensure_ascii=False))

    @patch.object(signals, 'metadata', return_value=preprint())
    def test_weak_or_contradictory_evidence(self, _):
        for bad in (TEXT.replace('found', 'advertised'), TEXT.replace('Gemini 4', 'Our lab'),
                    TEXT.replace('Hadwiger covering', 'Unrelated'), TEXT + ' Retraction: paper withdrawn.',
                    TEXT.replace('Gemini 4', 'Maybe Gemini 4')):
            with self.subTest(text=bad):
                self.assertIsNone(signals.article(POST, 'Google Research', bad, KEY))
        self.assertIsNone(signals.article(POST.replace('GoogleResearch', 'Other'), 'Some Person', TEXT, KEY))

    @patch.object(signals, 'metadata', return_value=preprint())
    def test_paper_takes_precedence_even_after_publication(self, _):
        report = signals.article(POST, 'Google Research', TEXT, KEY)
        paper = {'id': 'other', 'url': 'https://arxiv.org/abs/' + KEY + 'v2', 'title': 'Updated title'}
        merged = signals.merge([paper], [report], [report])
        self.assertEqual(merged, [{'story': 'other', 'url': POST, 'label': 'Google Research on X'}])
        self.assertEqual(merged, signals.merge([paper], merged, [report]))
        paper['related'] = merged
        self.assertEqual(signals.merge([paper], merged, [report]), [])

    def test_preserve_curated_post(self):
        collection = signals.read(signals.DATA / 'collection.json')
        record = next(r for r in collection if r['id'] == 'two-numbers')
        link = next(link for link in record['related'] if 'x.com/' in link['url'])
        self.assertTrue(link['url'].endswith('/2125235237471080565'))
        self.assertEqual(signals.merge(collection, [], [dict(link, story='two-numbers')]), [])

    def test_archive_idempotent(self):
        existing = signals.read(signals.DATA / 'collection.json') + signals.read(signals.DATA / 'automatic.json')
        current = json.loads(signals.PATH.read_text())
        self.assertEqual(current, signals.merge(existing, current, current))

class CatalogueMatches(unittest.TestCase):
    @patch('collect.research_version',return_value='b'*40)
    def test_numbered_author_report(self,_):
        url='https://x.com/1337isnot1337/status/2131797120118116416'
        claim='Astra swarm solved Erdős problem #1035.'
        line='| [Cube problem](results/erdos-1035-cube/) | A spanning cube exists. | [Proof](results/erdos-1035-cube/proof.md) |'
        with patch.object(signals,'fetch',return_value=line):
            report = signals.davis_result(url,claim)
            self.assertIn('erdos-1035-cube',report['related'][0]['url'])
            self.assertIsNone(signals.davis_result(POST,claim))
            self.assertIsNone(signals.davis_result(url,'If '+claim))
            self.assertIsNone(signals.davis_result(url,claim.replace('1035','105')))
        with patch.object(signals,'fetch',return_value=line.replace('A spanning','A partial')):
            self.assertIsNone(signals.davis_result(url,claim))
