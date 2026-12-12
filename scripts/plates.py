"""Produce a repeatable geometric plate for each incoming discovery."""
from hashlib import sha256
from random import Random

# The initial collection uses hand-composed renders. New research gets a
# permanent composition even if the chronology of its field changes.
ART = {
    'dwarf-planet':'dwarf-planet', 'whale-birth':5, 'hubble-oddities':3,
    'buried-scroll':2, 'hidden-quakes':5, 'nazca':6, 'eight-planets':7,
    'elephant-names':2, 'dark-fleets':3, 'robot-lab':1, 'faster-sort':6,
    'science-2026-12-quantum-chemistry-informed-ai-bioorthogonal-cycloadditions':0,
    'science-2026-12-specdeck-agents-nmr-taxane-c7-hydroxylation':2,
    'science-2026-12-rfdpoly-de-novo-rna-nucleoprotein-design':1,
    'science-2026-11-generative-discovery-of-chemical-reaction-networks':4,
    'science-2026-11-agentic-ai-fault-tolerant-quantum-circuits':7,
    'proof-wang-yang-fuss-narayana':8, 'proof-gyarfas-planar-degree-repetition':9,
    'proof-fiscus-grid-game':10, 'proof-erdos-general-position-pinned-distances':11,
    'proof-alexandersson-transportation':12,
}

def illustration(story, out):
    key = story['id']
    if key in ('vedamore','hypercube'):
        return f'art/{key}.svg'
    if key in ART:
        return f'art/{ART[key]}.webp'
    if key == 'two-numbers':
        return 'art/discriminants.svg'
    seed = sha256(key.encode()).hexdigest()
    filename = 'art/'+seed[:20]+'.svg'
    if (out/filename).exists():
        return filename
    rnd = Random(seed)
    paper,ink = ('#ebeae7','#141414') if rnd.randrange(2) else ('#101010','#f7f7f4')
    count,step,radius = rnd.randrange(65,112),rnd.uniform(.65,2.6),rnd.randrange(215,370)
    drift, height = rnd.randrange(0,132),rnd.randrange(58,198)
    shapes=[]
    for i in range(count):
        proportion = i/count
        shapes.append(f'<ellipse transform="rotate({i*step:.2f})" cx="{drift}" cy="0" rx="{radius+proportion*50:.2f}" ry="{height*(1.45-proportion):.2f}"/>')
    (out/filename).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 720"><rect width="1200" height="720" fill="{paper}"/><g transform="translate(600 360) rotate({rnd.randrange(180)})" fill="none" stroke="{ink}" stroke-width="1.65">{"".join(shapes)}</g></svg>')
    return filename
