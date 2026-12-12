import sys, unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import signals

class Leads(unittest.TestCase):
    def test_post(self):
        payload='{"hits":[{"title":"Caiolo–Ferroni–Hoster conjecture is false","url":"https://twitter.com/1337isnot1337/status/2125235237471080565"}]}'
        with patch.object(signals,'fetch',return_value=payload):
            lead, = signals.hackernews()
            self.assertEqual(lead['url'],'https://x.com/1337isnot1337/status/2125235237471080565')
            self.assertEqual(lead['date'],'2026-11-24')

    def test_noise(self):
        for line in ['New model launch','Did AI prove a conjecture?', 'Buy a token for a newly discovered galaxy']:
            self.assertIsNone(signals.headline(line))
