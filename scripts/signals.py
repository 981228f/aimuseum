"""Find public X links via independent indexes. Leads never become verified articles here."""
import json
import re
import sys
from pathlib import Path
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from urllib.parse import urlencode
from xml.etree import ElementTree
from collect import fetch

PATH = Path(__file__).resolve().parents[1] / 'data' / 'signals.json'
QUERIES = [
    'site:x.com/1337isnot1337',
    'site:x.com ("using AI" OR "with Claude" OR "with GPT") ("discovered" OR "proved" OR "disproven") (planet OR conjecture OR telescope OR theorem OR fossil OR astronomy OR geometry)',
    'site:x.com ("machine learning" OR "AI") ("discovered" OR "uncovered" OR "identified") (galaxies OR archaeological OR species OR exoplanet OR astronomy)',
]
TOPIC = re.compile(r'conjectur|theorem|erdős|collatz|exoplanet|dwarf planet|galax|archaeolog|fossil|geoglyph|new species|asteroid|supernova|black hole|prime numbers',re.I)
RESULT = re.compile(r'\b(solved|disproved|discovered|is false|is true|counterexample|proved|uncovered|identified|detected|found|refuted|proven|resolved)\b',re.I)
EXCLUDE = re.compile(r'\?|\b(fuck|breaking|claims?|hoax|fake|might|could|predicts?|bet|crypto|token|stock|buy|launch|joke|imagine|shamelessly|riemann|hype|situation detected|rumor|trying|allegedly|challenge)\b',re.I)

def headline(title):
    text = ' '.join(re.sub(r'https?://\S+|@\w+| - X$', '', title).split())
    if not TOPIC.search(text) or not RESULT.search(text) or EXCLUDE.search(text):
        return None
    return text if len(text) <= 128 else text[:128].rsplit(' ',1)[0]+'…'

def rss(query):
    xml = fetch('https://news.google.com/rss/search?'+urlencode({'q':query,'hl':'en-US','gl':'US','ceid':'US:en'}))
    for item in ElementTree.fromstring(xml).findall('./channel/item'):
        url = item.findtext('link','')
        title = item.findtext('title','')
        if not url.startswith('https://news.google.com/rss/articles/') or not title.endswith(' - X'):
            continue
        label = headline(title)
        if label:
            yield dict(title=label, url=url, date=parsedate_to_datetime(item.findtext('pubDate')).date().isoformat())

def hackernews():
    params = urlencode({'query':'1337isnot1337','restrictSearchableAttributes':'url'})
    for hit in json.loads(fetch('https://hn.algolia.com/api/v1/search_by_date?'+params))['hits']:
        found = re.fullmatch(r'https://(?:x|twitter)\.com/1337isnot1337/status/(\d+)',hit.get('url') or '')
        label = headline(hit.get('title') or '')
        if found and label:
            post = found[1]
            stamp = ((int(post) >> 22)+1288834974657)/1000
            yield dict(title=label,url='https://x.com/1337isnot1337/status/'+post,date=datetime.fromtimestamp(stamp,timezone.utc).date().isoformat())

def main():
    old = json.loads(PATH.read_text()) if PATH.exists() else []
    rows = []
    success = 0
    for name, source in [('Hacker News',hackernews()), *[(q,rss(q)) for q in QUERIES]]:
        try:
            batch = list(source)
            rows.extend(batch)
            print(name[:35],len(batch),'leads')
            success += 1
        except (OSError,ValueError,KeyError,ElementTree.ParseError) as exc:
            print('::warning::X index unavailable',str(exc)[:140],file=sys.stderr)
    if not success:
        raise RuntimeError('X indexes unavailable')
    now = datetime.now(timezone.utc).date()
    unique = {}
    for row in old + rows:
        if (now-timedelta(days=60)).isoformat() <= row['date'] <= now.isoformat():
            title = row['title']
            if EXCLUDE.search(title) or title.startswith(('−','these are the discriminants')):
                continue
            key = 'planet' if re.search(r'dwarf planet|planet 9',title,re.I) else title.casefold()[:65]
            # Public indexes sometimes surface several posts reporting the same discovery.
            if key not in unique or row['date'] > unique[key]['date']:
                unique[key] = row
    final = sorted(unique.values(),key=lambda x:x['date'],reverse=True)[:30]
    if final:
        PATH.write_text(json.dumps(final,ensure_ascii=False,indent=2)+'\n')

if __name__ == '__main__':
    main()
