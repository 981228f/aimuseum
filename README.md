# AImuseum

An independent journal of AI-assisted scientific discoveries, with original sources and a searchable archive.

## Run locally

Use Python 3.11+ from the repository root. The static build uses only the standard library.

```sh
python3 -m unittest discover -s tests
python3 build.py
python3 scripts/verify.py
python3 -m http.server 8038 --directory dist
```

## Editions

The journal serves static HTML, CSS, JavaScript and self-hosted fonts. It uses browser storage for saved articles. Source excerpts and abstracts are not original scientific verification.

A public GitHub Actions workflow checks sources at minutes 13 and 43 UTC. Queues can delay or drop scheduled runs. Run **Publish journal** manually to retry. Run `python3 scripts/collect.py` first, then `python3 scripts/signals.py` so posts can be matched to the latest research. See [source selection](SOURCES.md). No API keys or model credits required.

Enable GitHub Pages using GitHub Actions. Deploys are serialized, include a run-specific artifact and verify the live HTML against the committed edition. Failed validation prevents deployment. The source-health job fails if OpenAI Mathematics, Solved Conjectures or AI Science Tracker fails. Other sources can still publish. X link checks are best effort. If GitHub pauses the schedule after 60 days of inactivity, re-enable the workflow from Actions.

For another static host set SITE_URL to its canonical root before building and serve dist/. The current edition has no payments or commercial transactions.

## Art

The cover is an imagined surface rendered from NASA Scientific Visualization Studio's [CGI Moon Kit](https://svs.gsfc.nasa.gov/4720/), using LRO LOLA elevation data. Other plates are original mathematical illustrations. Inter and Instrument Serif font licenses are included in public/.

## Discovery Atlas

The journal cover starts with the two newest records, then favors different fields for the other three. OpenAI math releases lead same-day ties. Open Atlas to browse the entire collection in source-date order. Use the arrows or time slider to change exhibits, drag to rotate, pinch or press +/− to zoom, and use Play tour for a 10.5-second interval. Sound is opt-in. Each field maps to a synthesized chord. Copy a direct link with the chain icon or download a 1440 × 1800 PNG of your current view.

Each exhibit is an artistic interpretation. The sculptures use 108,000 particles and eight families of forms with variations seeded by article ID. They do not depict measured geometry, orbital data or images captured by researchers. WebGL falls back to Canvas 2D, motion pauses offscreen, and reduced motion is respected. All rendering and sound synthesis happen in the browser.

The static builder includes historical articles from `data/origins.json` alongside the founding collection and automated reports. The Atlas is rebuilt from the same records as the archive. Run `python3 scripts/verify.py` after building to check that the article IDs, deep links and chronology match.
