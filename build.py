"""Render a portable edition. The deployed site never executes source-supplied markup."""
from pathlib import Path
from datetime import date
from html import escape as e
from urllib.parse import urlparse
import json, re, shutil, os


out = Path('dist')
out.mkdir(exist_ok=True)
shutil.copytree('public',out,dirs_exist_ok=True)
def load(name):
    return json.loads(Path(f'data/{name}.json').read_text())
curated, auto, signals = map(load,['collection','automatic','signals'])
# Plain-language display titles for launch papers. Keep the source text intact in data/.
headlines = {
    'science-2026-12-quantum-chemistry-informed-ai-bioorthogonal-cycloadditions':'A million reactions screened for a new way to tag living cells',
    'science-2026-12-specdeck-agents-nmr-taxane-c7-hydroxylation':'A second look at old spectra revises a molecule’s structure',
    'science-2026-12-rfdpoly-de-novo-rna-nucleoprotein-design':'New RNA shapes designed by AI take form in the lab',
}
for record in auto:
    if record['id'] in headlines:
        record['title'] = headlines[record['id']]
    if record['source']=='AI Science Tracker':
        paragraphs = record['body']
        # The catalogue often repeats the final caveat in its separate limitations field.
        if len(paragraphs)>1 and re.search(r' (The abstract does not report|The work is a preprint|The work is a pre-print)',paragraphs[0]):
            paragraphs[0] = re.split(r' (?:The abstract does not report|The work is a preprint|The work is a pre-print)',paragraphs[0])[0]
stories = sorted(curated+auto,key=lambda a:a['date'],reverse=True)
ids = [a['id'] for a in stories]
assert len(set(ids)) == len(ids) and all(re.fullmatch('[a-z0-9-]+',i) for i in ids)
site = os.getenv('SITE_URL','https://981228f.github.io/aimuseum/').rstrip('/')+'/'
def safe(url):
    assert urlparse(url).scheme=='https' and urlparse(url).hostname
    return e(url)
def stamp(s):
    return date.fromisoformat(s['date']).strftime('%b %-d, %Y')
mathart = {row['id']:8+k%8 for k,row in enumerate(r for r in stories if r['category']=='Mathematics')}
def art(s):
    i=s['id']
    fixed={'dwarf-planet':i,'two-numbers':0,'whale-birth':5,'hubble-oddities':3,'buried-scroll':2,'hidden-quakes':5,'nazca':6,'eight-planets':7,'elephant-names':2,'dark-fleets':3,'robot-lab':1,'faster-sort':6}
    n=fixed.get(i,{'Mathematics':0,'Physics':7,'Astronomy':3,'Biology':4,'Chemistry':1}.get(s['category'],2))
    if 'specdeck' in i: n=2
    if 'quantum-chemistry' in i:n=0
    if 'rfdpoly' in i:n=1
    n=mathart.get(i,n)
    return f'art/{n}.webp'
def icon(name):
    d={'search':'M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0M15 15l6 6','save':'M6 4q0-1 1-1h10q1 0 1 1v17l-6-4-6 4Z','next':'M3 12h18m-7-7 7 7-7 7','prev':'M21 12H3m7-7-7 7 7 7','external':'M5 19 19 5M6 5h13v13','list':'M3 5h18M3 12h18M3 19h18','grid':'M3 3h7v7H3ZM14 3h7v7h-7ZM3 14h7v7H3ZM14 14h7v7h-7Z','down':'M5 9l7 7 7-7','close':'M5 5l14 14M5 19 19 5','share':'M8 12H6a4 4 0 0 0 0 8h5a4 4 0 0 0 4-4M16 12h2a4 4 0 0 0 0-8h-5a4 4 0 0 0-4 4M8 12h8'}[name]
    return f'<svg class="ic {name}" aria-hidden="true" viewBox="0 0 24 24"><path d="{d}"/></svg>'
def save(s):
    return f'<button class="savebtn" data-save="{s["id"]}" aria-label="Save discovery" title="Save discovery">{icon("save")}</button>'
def storylink(s):
    return s['id']+'.html'
brand='<a class="brand" href="./"><img src="mark.svg" alt="">AImuseum</a>'
def page(name,title,body,description='A journal of scientific discoveries made with AI.',image='art/dwarf-planet.webp'):
    nav=''.join(f'<a href="{url}" class="{"active" if name==key else ""}">{text}</a>' for key,url,text in [('index','./','Journal'),('archive','archive.html','Archive'),('signals','signals.html','From X'),('about','about.html','About')])
    file=name+'.html'
    (out/file).write_text(f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)} · AImuseum</title><meta name="description" content="{e(description)}"><meta property="og:title" content="{e(title)}"><meta property="og:image" content="{site}{image}"><link rel="canonical" href="{site}{'' if name=='index' else file}">
<link rel="icon" href="mark.svg"><link rel="alternate" type="application/rss+xml" href="feed.xml"><link rel="preload" href="serif.woff2" as="font" type="font/woff2" crossorigin><link rel="stylesheet" href="style.css"><script defer src="app.js"></script></head>
<body data-edition="{os.getenv('EDITION','local')}"><header>{brand}<nav>{nav}</nav><div class="tools"><a aria-label="Search discoveries" title="Search discoveries" href="archive.html?search">{icon('search')}</a><a aria-label="Saved discoveries" title="Saved discoveries" href="archive.html?saved">{icon('save')}</a></div></header>
<main>{body}</main><footer>{brand}<a href="about.html">Methodology</a><a href="feed.xml">RSS</a><a href="https://github.com/981228f/aimuseum">GitHub ↗</a></footer><div id="toast" role="status"></div></body></html>''')
def slide(s,title,dek,n):
    return f'''<div class="slide" {'hidden' if n else ''} style="--art:url({art(s)})">
    <div class="eyebrow"><span class="star">✳</span> Featured discovery <span class="dot">·</span> {stamp(s)}</div>
    <h1><a href="{storylink(s)}">{e(title)}</a></h1><p>{e(dek)}</p>
    <a class="read" href="{storylink(s)}">Read discovery {icon('next')}</a></div>'''
byid={s['id']:s for s in stories}
features=[('dwarf-planet','A hidden world beyond Neptune','A PhD student used Claude to find a dwarf planet candidate hiding in years of public telescope data.'),
 ('two-numbers','Two numbers that broke a conjecture','Cinna Davis and GPT Astra found a counterexample to a prediction about the roots of two polynomials.'),
 ('buried-scroll','Reading a scroll without opening it',byid['buried-scroll']['summary'])]
slides=''.join(slide(byid[i],t,d,n) for n,(i,t,d) in enumerate(features))
hero=f'''<section class="hero" aria-label="Featured discoveries" aria-live="polite">{slides}
<div class="controls"><span id="count">01</span><span class="outof">/ &nbsp;03</span><button aria-label="Previous discovery" id="prev">{icon('prev')}</button><button aria-label="Next discovery" id="next">{icon('next')}</button></div></section>'''
def cards(entries,archive=False):
    opts=''.join(f'<option>{e(c)}</option>' for c in sorted({s['category'] for s in entries}))
    search='<div class="query">'+icon('search')+'<input type="search" placeholder="Search titles, researchers, fields…" aria-label="Search archive"></div>' if archive else ''
    label='Archive' if archive else 'Latest discoveries'
    result=f'''<section id="collection"><div class="bar"><h2>{label}</h2><div class="views"><label><select aria-label="Filter by field" id="field"><option value="">All fields</option>{opts}</select>{icon('down')}</label>
    <button aria-label="Grid view" aria-pressed="true" id="grid">{icon('grid')}</button><button id="list" aria-pressed="false" aria-label="List view">{icon('list')}</button></div></div>{search}<div class="cards">'''
    for s in entries:
        term=e(' '.join(str(s[x]) for x in ('title','category','author','summary','source','role','date')))
        result+=f'''<article data-id="{s['id']}" data-field="{e(s['category'])}" data-search="{term}">
        <a href="{storylink(s)}"><img loading="lazy" alt="" src="{art(s)}"><div><div class="meta">{e(s['category'])} <span>·</span> {stamp(s)}</div><h3>{e(s['title'])}</h3></div></a>{save(s)}</article>'''
    return result+'''</div><p id="empty" hidden>No discoveries match this search.</p><button id="more">Show more</button></section>'''
page('index','Journal',hero+cards([a for a in stories if a!=curated[0]]))
page('archive','Archive',cards(stories,True))
for j,s in enumerate(stories):
    related=''.join(f'<a href="{safe(a["url"])}">{e(a["label"])} ↗</a>' for a in s.get('links',s.get('related',[])))
    text=''.join(f'<p>{e(p)}</p>' for p in s['body'])
    if s['id']=='two-numbers':
        text += '<div class="equation">−11062769241414341239970603495681493737981374532130995<br>−11061733404916469626152098526056073213151599377977031</div>'
    cap='Artist’s impression using NASA lunar terrain. The candidate has not been imaged in this detail.' if s['id']=='dwarf-planet' else 'Editorial illustration · AImuseum'
    other=stories[(j+1)%len(stories)]
    source='Adapted from <a href="https://aisciencetracker.org/">AI Science Tracker</a> · <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>' if s['source']=='AI Science Tracker' else e(s['source'])
    page(s['id'],s['title'],f'''<div class="story"><div class="meta">{e(s["category"])} · {stamp(s)} · {e(s['status'])}</div><h1>{e(s["title"])}</h1>
    <div class="by"><span>{e(s['author'])}</span>{save(s)}<button id="share" aria-label="Copy link">{icon("share")}</button></div>
    <figure><img src="{art(s)}" alt=""><figcaption>{cap}</figcaption></figure>
    <div class="prose">{text}<h2>What AI did</h2><p>{e(s["role"])}</p><div class="sources">{source}<a href="{safe(s['url'])}">Original evidence ↗</a>{related}</div>
    <a class="following" href="{storylink(other)}"><small>Read next →</small>{e(other["title"])}</a></div></div>''',s['summary'],art(s))
leads=''.join(f'''<a class="lead" href="{safe(a['url'])}"><time>{stamp(a)}</time><span>{e(a['title'])}</span>{icon('external')}</a>''' for a in signals)
page('signals','From X',f'''<div class="sub"><h1>From X</h1><p>Early reports from public posts indexed by Google News and Hacker News. These excerpts are unverified. Follow a link to see the original context on X.</p>{leads}</div>''')
page('about','About','''<div class="sub"><h1>About AImuseum</h1><div class="prose"><p>What did we learn today with the help of AI? AImuseum collects discoveries with a traceable source and an identifiable contribution from a machine.</p>
<h2>How we select work</h2><p>The founding collection pairs research stories with original evidence. Automated updates check Solved Conjectures and AI Science Tracker for new results twice an hour. The journal uses source dates. The cover is a rotating selection of features.</p>
<p>“Preprint” indicates work awaiting peer review. “Formal proof” reflects checks reported by the authors. Published evidence alone does not establish independent replication. We do not rerun the experiments.</p>
<h2>From X</h2><p>Separate searches look for discovery claims in indexed X posts, including work from <a href="https://x.com/1337isnot1337">Cinna Davis</a>. Indexes can lag or miss posts. A post alone never becomes a journal entry.</p>
<h2>Credits</h2><p>Cover illustration rendered with the <a href="https://svs.gsfc.nasa.gov/4720/">NASA Scientific Visualization Studio CGI Moon Kit</a>. Other graphics are abstract illustrations. Selected records adapted from <a href="https://aisciencetracker.org/">AI Science Tracker</a> under <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>.</p><p><a href="https://github.com/981228f/aimuseum/blob/main/SOURCES.md">Source policy ↗</a> · <a href="https://github.com/981228f/aimuseum/issues">Suggest a correction ↗</a></p></div></div>''')
feed=''.join(f'<item><title>{e(s["title"])}</title><link>{site}{storylink(s)}</link><guid>{site}{storylink(s)}</guid><description>{e(s["summary"])}</description></item>' for s in stories[:50])
(out/'feed.xml').write_text(f'<rss version="2.0"><channel><title>AImuseum</title><link>{site}</link><description>AI-assisted discoveries</description>{feed}</channel></rss>')
(out/'version.txt').write_text(os.getenv('EDITION','local'))
print(len(stories),'discoveries,',len(signals),'X leads')
