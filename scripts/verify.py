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

stories = sum((json.loads(Path('data',name+'.json').read_text()) for name in ['automatic','collection']),[])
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
