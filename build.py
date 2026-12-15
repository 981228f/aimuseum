"""Render a portable edition. The deployed site never executes source-supplied markup."""
from pathlib import Path
from datetime import date
from html import escape as e
from urllib.parse import urlparse
import json, re, shutil, os
from scripts.plates import illustration
from scripts.atlas import stage


out = Path('dist')
out.mkdir(exist_ok=True)
# Discard stale *generated* pages on local rebuilds, including the retired feed.
for old in out.glob('*.html'):
    if 'data-edition=' in old.read_text():
        old.unlink()
shutil.copytree('public',out,dirs_exist_ok=True)
def load(name):
    return json.loads(Path(f'data/{name}.json').read_text())
origins = load("origins")
curated, auto, signals = map(load,['collection','automatic','signals'])
# Plain-language display titles for launch papers. Keep the source text intact in data/.
headlines = {
    'post-2127502796509651115':'Eight smaller copies can cover any convex solid',
    'science-2026-12-quantum-chemistry-informed-ai-bioorthogonal-cycloadditions':'A million reactions screened for a new way to tag living cells',
    'science-2026-12-specdeck-agents-nmr-taxane-c7-hydroxylation':'A second look at old spectra revises a molecule’s structure',
    'science-2026-12-rfdpoly-de-novo-rna-nucleoprotein-design':'New RNA shapes designed by AI take form in the lab',
}
edits = load("edits")
for record in auto + [item for item in signals if 'id' in item]:
    if edit := edits.get(record["id"]):
        record.update({key: edit[key] for key in ("title", "summary", "body")})
        record["related"].extend(edit.get("extra", []))
    if record['id'] in headlines:
        record['title'] = headlines[record['id']]
    if record['source']=='AI Science Tracker':
        paragraphs = record['body']
        # The catalogue often repeats the final caveat in its separate limitations field.
        if len(paragraphs)>1 and re.search(r' (The abstract does not report|The work is a preprint|The work is a pre-print)',paragraphs[0]):
            paragraphs[0] = re.split(r' (?:The abstract does not report|The work is a preprint|The work is a pre-print)',paragraphs[0])[0]
# A source may support an existing story or supply a new one. No parallel feed.
reports = [item for item in signals if 'id' in item]
stories = sorted(curated+auto+reports+origins,key=lambda a:(a['date'], a['source']=='OpenAI Mathematics'),reverse=True)
lookup = {s['id']:s for s in stories}
for item in signals:
    if 'story' not in item:
        continue
    record = lookup.get(item['story'])
    if record is None:
        continue
    links = record.setdefault('related',[])
    if item['url'] not in {record['url'], *(a['url'] for a in links)}:
        links.append(dict(label=item['label'],url=item['url']))
ids = [a['id'] for a in stories]
assert len(set(ids)) == len(ids) and all(re.fullmatch('[a-z0-9-]+',i) for i in ids)
site = os.getenv('SITE_URL','https://981228f.github.io/aimuseum/').rstrip('/')+'/'
def safe(url):
    assert urlparse(url).scheme=='https' and urlparse(url).hostname
    return e(url)
def stamp(s):
    return date.fromisoformat(s['date']).strftime('%b %-d, %Y')
def art(s):
    return illustration(s, out)
def icon(name):
    d={
        'orbit':'M19 12a7 7 0 1 1-14 0 7 7 0 0 1 14 0M5 11C-3 19 2 23 14 15S24 3 16 7',
        'play':'M6 3l14 9L6 21Z','pause':'M8 5v14M16 5v14',
        'download':'M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5','minus':'M5 12h14','plus':'M5 12h14M12 5v14',
        'shuffle':'M3 6h3c5 0 7 12 12 12h3m-3-3 3 3-3 3M3 18h3q2 0 4-3M14 9q2-3 4-3h3m-3-3 3 3-3 3',
        'drag':'M4 10a9 5 0 1 1 1 5M4 6v4h4M12 11v2',
        'theme':'M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0M12 3a9 9 0 0 0 0 18Z','search':'M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0M15 15l6 6','save':'M6 4q0-1 1-1h10q1 0 1 1v17l-6-4-6 4Z','next':'M3 12h18m-7-7 7 7-7 7','prev':'M21 12H3m7-7-7 7 7 7','external':'M5 19 19 5M6 5h13v13','list':'M3 5h18M3 12h18M3 19h18','grid':'M3 3h7v7H3ZM14 3h7v7h-7ZM3 14h7v7H3ZM14 14h7v7h-7Z','down':'M5 9l7 7 7-7','close':'M5 5l14 14M5 19 19 5','share':'M8 12H6a4 4 0 0 0 0 8h5a4 4 0 0 0 4-4M16 12h2a4 4 0 0 0 0-8h-5a4 4 0 0 0-4 4M8 12h8'}[name]
    return f'<svg class="ic {name}" aria-hidden="true" viewBox="0 0 24 24"><path d="{d}"/></svg>'
def save(s):
    return f'<button class="savebtn" data-save="{s["id"]}" aria-label="Save discovery" title="Save discovery">{icon("save")}</button>'
def storylink(s):
    return s['id']+'.html'
brand='<a class="brand" href="./"><img src="mark.svg" alt="">AImuseum</a>'
def page(name,title,body,description='A journal of scientific discoveries made with AI.',image='art/dwarf-planet.webp'):
    nav=''.join(f'<a href="{url}" class="{"active" if name==key else ""}">{text}</a>' for key,url,text in [('index','./','Journal'),('atlas','atlas.html','Atlas'),('archive','archive.html','Archive'),('about','about.html','About')])
    file=name+'.html'
    resources = '<link rel="stylesheet" href="atlas.css"><script defer src="sculpture.js"></script><script defer src="atlas.js"></script>' if name in ('index','atlas') else ''
    (out/file).write_text(f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)} · AImuseum</title><meta name="description" content="{e(description)}"><meta property="og:title" content="{e(title)}"><meta property="og:image" content="{site}{image}"><link rel="canonical" href="{site}{'' if name=='index' else file}">
<script>try{{if(localStorage.appearance==='dark')document.documentElement.dataset.theme='dark'}}catch{{}}</script><link rel="icon" href="mark.svg"><link rel="alternate" type="application/rss+xml" href="feed.xml"><link rel="preload" href="serif.woff2" as="font" type="font/woff2" crossorigin><link rel="stylesheet" href="style.css"><link rel="stylesheet" href="motion.css"><script defer src="app.js"></script><script defer src="motion.js"></script>{resources}</head>
<body class="page-{name}" data-edition="{os.getenv('EDITION','local')}"><header>{brand}<nav>{nav}</nav><div class="tools"><a aria-label="Search discoveries" title="Search discoveries" id="find" href="archive.html?search">{icon('search')}</a><a aria-label="Saved discoveries" title="Saved discoveries" href="archive.html?saved">{icon('save')}</a><button id="appearance" aria-label="Dark mode" title="Toggle appearance">{icon('theme')}</button></div></header>
<dialog id="finder" aria-label="Search discoveries"><form method="dialog">{icon('search')}<input id="keyword" type="search" placeholder="Search discoveries" aria-label="Search discoveries" autocomplete="off" autofocus><button type="submit" aria-label="Close search">{icon('close')}</button></form><div id="matches"></div></dialog>
<main>{body}</main><footer>{brand}<a href="about.html">Methodology</a><a href="feed.xml">RSS</a><a href="https://github.com/981228f/aimuseum">GitHub ↗</a></footer><div id="toast" role="status"></div></body></html>''')
hero=stage(stories,icon,art)
page('atlas','Discovery Atlas',stage(stories,icon,art,True),
     "Explore a timeline of AI discoveries through interactive sound and sculpture.")
def terms(s):
    return ' '.join(s[key] for key in ('id','title','category','author','summary','source','role','date')) + ' ' + ' '.join(a['label'] for a in s.get('related',[])) + ' ' + ' '.join(s['body'])

def cards(entries,archive=False):
    opts=''.join(f'<option>{e(c)}</option>' for c in sorted({s['category'] for s in entries}))
    search='<div class="query">'+icon('search')+'<input type="search" placeholder="Search titles, researchers, fields…" aria-label="Search archive"></div>' if archive else ''
    label='Archive' if archive else 'Latest discoveries'
    result=f'''<section id="collection"><div class="bar"><h2>{label}</h2><div class="views"><label><select aria-label="Filter by field" id="field"><option value="">All fields</option>{opts}</select>{icon('down')}</label>
    <button aria-label="Grid view" aria-pressed="true" id="grid">{icon('grid')}</button><button id="list" aria-pressed="false" aria-label="List view">{icon('list')}</button></div></div>{search}<div class="cards">'''
    for s in entries:
        tag = '<small class="report">Reported</small>' if s['status']=='Author report' else ''
        term=e(terms(s))
        result+=f'''<article data-id="{s['id']}" data-field="{e(s['category'])}" data-search="{term}">
        <a href="{storylink(s)}"><img loading="lazy" alt="" src="{art(s)}"><div><div class="meta">{e(s['category'])} <span>·</span> {stamp(s)} {tag}</div><h3>{e(s['title'])}</h3></div></a>{save(s)}</article>'''
    return result+'''</div><p id="empty" hidden>No discoveries match this search.</p><button id="more">Show more</button></section>'''
page('index','Journal',hero+cards(stories))
page('archive','Archive',cards(stories,True))
for j,s in enumerate(stories):
    related=''.join(f'<a href="{safe(a["url"])}">{e(a["label"])} ↗</a>' for a in s.get('links',s.get('related',[])))
    text=''.join(f'<p>{e(p)}</p>' for p in s['body'])
    if s['id']=='two-numbers':
        text += '<div class="equation">−11062769241414341239970603495681493737981374532130995<br>−11061733404916469626152098526056073213151599377977031</div>'
    cap='Artist’s impression using NASA lunar terrain. The candidate has not been imaged in this detail.' if s['id']=='dwarf-planet' else 'Editorial illustration · AImuseum'
    other=stories[(j+1)%len(stories)]
    evidence = 'Original post' if 'x.com/' in s['url'] else 'Original evidence'
    source='Adapted from <a href="https://aisciencetracker.org/">AI Science Tracker</a> · <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>' if s['source']=='AI Science Tracker' else e(s['source'])
    page(s['id'],s['title'],f'''<div class="story"><div class="reading-progress"></div><div class="meta">{e(s["category"])} · {stamp(s)} · {e(s['status'])}</div><h1>{e(s["title"])}</h1>
    <div class="by"><span>{e(s['author'])}</span><a class="story-atlas" href="atlas.html#{s['id']}" aria-label="Explore this in Atlas">{icon("orbit")}<b>Atlas</b></a>{save(s)}<button id="share" aria-label="Copy link">{icon("share")}</button></div>
    <figure><img src="{art(s)}" alt=""><figcaption>{cap}</figcaption></figure>
    <div class="prose">{text}<h2>What AI did</h2><p>{e(s["role"])}</p><div class="sources">{source}<a href="{safe(s['url'])}">{evidence} ↗</a>{related}</div>
    <a class="following" href="{storylink(other)}"><small>Read next →</small>{e(other["title"])}</a></div></div>''',s['summary'],art(s))
page('about','About','''<div class="sub"><h1>About AImuseum</h1><div class="prose"><p>What did we learn today with the help of AI? AImuseum collects discoveries with a traceable source and an identifiable contribution from a machine.</p>
<h2>How we select work</h2><p>The founding collection pairs research stories with original evidence. The journal checks OpenAI’s mathematics manuscripts, Solved Conjectures and AI Science Tracker. Checks are scheduled twice an hour and can be delayed. The cover leads with the newest source date.</p>
<p>“Author report” identifies a claim by its source. “Preprint” indicates work awaiting peer review. “Formal proof” reflects checks reported by the authors. Published evidence alone does not establish independent replication. We do not rerun the experiments.</p>
<p>We look for posts that describe a concrete result and identify how AI contributed. A related post joins an existing story as a source. New reports carry a status label so you can distinguish the authors’ claims from independent findings.</p>
<h2>Discovery Atlas</h2><p>The <a href="atlas.html">Atlas</a> arranges each story by its source date. Each sculpture is an artistic interpretation. Drag to turn it, use the timeline to change exhibits and switch on sound to hear the collection.</p><h2>Credits</h2><p>The dwarf planet article features an illustration rendered with the <a href="https://svs.gsfc.nasa.gov/4720/">NASA Scientific Visualization Studio CGI Moon Kit</a>. Other graphics are abstract illustrations. Selected records adapted from <a href="https://aisciencetracker.org/">AI Science Tracker</a> under <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>.</p><p><a href="https://github.com/981228f/aimuseum/blob/main/SOURCES.md">Source policy ↗</a> · <a href="https://github.com/981228f/aimuseum/issues">Suggest a correction ↗</a></p></div></div>''')
feed=''.join(f'<item><title>{e(s["title"])}</title><link>{site}{storylink(s)}</link><guid>{site}{storylink(s)}</guid><description>{e(s["summary"])}</description></item>' for s in stories[:50])
(out/'feed.xml').write_text(f'<rss version="2.0"><channel><title>AImuseum</title><link>{site}</link><description>AI-assisted discoveries</description>{feed}</channel></rss>')
(out/'version.txt').write_text(os.getenv('EDITION','local'))
index = [{key:s[key] for key in ('id','title','category')} | {'art':art(s),'terms':terms(s)} for s in stories]
(out/'search.json').write_text(json.dumps(index,ensure_ascii=False))
print(len(stories),'discoveries including',len(reports),'reports sourced through X')
