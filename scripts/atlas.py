"""Shared journal cover and full-collection instrument."""
import json
from datetime import date
from html import escape as esc

FEATURES = {
    'openai-math-385': ('The $1 million Beal conjecture',
                        'OpenAI reports a proof of a puzzle about whole numbers. The key is a prime that three numbers must share.'),
    'openai-math-384': ('A line through infinity',
                        'OpenAI proposes a proof of the Riemann hypothesis, a prediction about the hidden structure of the primes.'),
    'proof-feray-nonpower-words': ('Cycles in a shuffle',
                                   'A result about random permutations predicts how long their cycles grow when two shuffles follow a fixed pattern.'),
    'dwarf-planet': ('A hidden world beyond Neptune',
                     'A PhD student used Claude to find a dwarf planet candidate hiding in years of public telescope data.'),
    'hypercube': ('A cube hiding in a network',
                  'How many links can go missing before a network loses its hidden cube? Cinna Davis and her AI agents propose an answer.'),
    'vedamore': ('A compass points to a lost ship',
                 'A century-old compass reading and an AI reconstruction of magnetic north point to an unnamed wreck off Ireland.'),
    'two-numbers': ('Two numbers that broke a conjecture',
                    'Cinna Davis and GPT Astra found a counterexample to a prediction about the roots of two polynomials.'),
    'hubble-oddities': ('What Hubble overlooked',
                       'An AI search through Hubble’s archives brought hundreds of unusual objects back into view.'),
}

def stage(stories, icon, art, full=False):
    # Keep the two freshest reports visible alongside a mix of disciplines.
    selection = list(stories[:2])
    for item in stories[2:]:
        if item['category'] not in {s['category'] for s in selection}:
            selection.append(item)
    selection = sorted(stories,key=lambda s:s['date']) if full else (selection + [s for s in stories if s not in selection])[:5]
    records = []
    for item in selection:
        row = {key:item[key] for key in ('id','title','category','date','summary','status')}
        row['art'] = art(item)
        if row['id'] in FEATURES:
            row['title'],row['summary'] = FEATURES[row['id']]
        records.append(row)
    payload = json.dumps(records, ensure_ascii=False).replace('<',r'\u003c')
    first = stories[0]['id']
    default_index = next(i for i, row in enumerate(records) if row['id']==first)
    lead = records[default_index]
    title,summary = lead['title'],lead['summary']
    stamp = date.fromisoformat(lead['date']).strftime('%b %-d, %Y')
    cover_link = f'<a class="atlas-go" href="atlas.html#{first}">{icon("orbit")} Enter Atlas</a>'
    timeline = f'''<section class="chronology" aria-label="Discovery timeline">
     <div class="track-label"><button id="tour" title="Play a guided tour">{icon("play")} <span>Play tour</span></button>
     <output id="year"></output><button id="random" title="Jump to a random discovery">{icon("shuffle")} Surprise me</button></div>
     <div class="ruler"><div class="lines" aria-hidden="true"></div><input type="range" min="0" max="{len(records)-1}" aria-label="Travel through discoveries by date" step="1" id="time"></div>
     <div class="years"><span>{records[0]['date'][:4]}</span><span>{len(records)} discoveries</span><span>{records[-1]['date'][:4]}</span></div>
    </section>'''
    return f'''<section class="exhibit {'whole' if full else 'cover'}" aria-label="{'Discovery Atlas' if full else 'Featured discoveries'}">
    <script type="application/json" id="exhibits" data-lead="{first}">{payload}</script>
    <div class="stage">
      <div class="sky"><canvas id="sky" aria-hidden="true"></canvas></div>
      <div class="model">
        <canvas id="sculpture" aria-label="Interactive artistic interpretation. Drag to rotate. Use the plus and minus keys to zoom." tabindex="0"></canvas>
        <div class="gesture">{icon('drag')} <span>Drag to rotate</span></div>
      </div>
      <div class="story-panel">
        <div class="facts" aria-live="polite" aria-atomic="true">
          <div class="eyebrow"><span class="star" aria-hidden="true">✳</span> <span id="discipline">{esc(lead["category"])}</span><span>·</span><time id="when" datetime="{lead["date"]}">{stamp}</time></div>
          <h1><a id="heading" href="{first}.html">{esc(title)}</a></h1><p id="dek">{esc(summary)}</p>
        </div>
        <div class="enter"><a class="read" href="{first}.html">Read discovery {icon("next")}</a>
        {f'<button id="print" title="Download a poster of this view" aria-label="Download poster">{icon("download")}</button><button id="share" title="Copy link to this sculpture" aria-label="Copy link to this sculpture">{icon("share")}</button>' if full else cover_link}</div>
      </div>
      <div class="instruments">
        <button id="sound" aria-label="Sound" aria-pressed="false" title="Turn sound on"><i></i><i></i><i></i><i></i><i></i></button>
        <button id="still" aria-label="Pause motion" title="Pause motion">{icon("pause")}</button>
        {f'<button id="zoomout" aria-label="Zoom out">{icon("minus")}</button><button id="zoomin" aria-label="Zoom in">{icon("plus")}</button>' if full else ''}
      </div>
      <div class="controls"><span id="count">{default_index+1:02}</span><span class="outof">/ &nbsp;{len(records):02}</span>
      <button id="prev" aria-label="Previous discovery">{icon('prev')}</button><button id="next" aria-label="Next discovery">{icon('next')}</button></div>
    </div>
    {timeline if full else ''}
    </section>'''
