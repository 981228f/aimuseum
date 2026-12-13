"""Check every local destination and reject incomplete builds."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree
import json

root = Path('dist')
class Audit(HTMLParser):
    def handle_starttag(self,tag,attrs):
        for key,value in attrs:
            if key not in ('href','src'):
                continue
            url = urlsplit(value)
            if url.scheme:
                assert url.scheme == 'https' and url.hostname, value
            else:
                assert not url.netloc and (root/url.path).exists(), value

stories = sum((json.loads(Path('data',name+'.json').read_text()) for name in ['automatic','collection','origins']),[])
assert len(stories) >= 12
for story in stories:
    assert (root/(story['id']+'.html')).exists()
    assert story['role'] and story['body'] and story['source']
for path in root.glob('*.html'):
    html = path.read_text()
    assert 'data-edition="'+(root/'version.txt').read_text()+'"' in html
    Audit().feed(html)
assert ElementTree.parse(root/'feed.xml').findall('.//item')
print('Internal links, edition, story pages and RSS validated')

# An X post can supply a source or a full report, never a parallel timeline.
signals = json.loads(Path('data/signals.json').read_text())
index = json.loads((root/'search.json').read_text())
journal = (root/'index.html').read_text()
archive = (root/'archive.html').read_text()
assert not (root/'signals.html').exists()
assert all('signals.html' not in path.read_text() for path in root.glob('*.html'))
for record in signals:
    if 'story' in record:
        continue
    assert record['source']=='X' and record['status']=='Author report'
    assert record['body'] and record['role'] and record['related']
    assert urlsplit(record['url']).hostname in ('x.com','twitter.com')
    assert record['id']+'.html' in journal
    stories.append(record)
assert len(index)==len(stories)
assert {s['id'] for s in stories}=={s['id'] for s in index}
for item in index:
    assert (root/item['art']).is_file()
    assert item['id']+'.html' in archive
print('Unified archive, source labels, artwork and search index validated')


class Exhibits(HTMLParser):
    def __init__(self):
        super().__init__()
        self.reading = False
        self.payload = ''
    def handle_starttag(self,tag,attrs):
        if tag == 'script' and dict(attrs).get('id')=='exhibits':
            self.reading = True
    def handle_data(self,value):
        if self.reading:
            self.payload += value
    def handle_endtag(self,tag):
        if tag == 'script':
            self.reading = False

atlas = Exhibits()
atlas.feed((root/'atlas.html').read_text())
records = json.loads(atlas.payload)
assert len(records)==len(stories)
assert {s['id'] for s in records} == {s['id'] for s in stories}
assert [s['date'] for s in records] == sorted(s['date'] for s in stories)
for story in stories:
    assert 'atlas.html#'+story['id'] in (root/(story['id']+'.html')).read_text()
print('Atlas matches all story IDs, dates and deep links')
