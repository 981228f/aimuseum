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

Enable GitHub Pages using GitHub Actions. Deploys are serialized, include a run-specific artifact and verify the live HTML against the committed edition. Failed validation prevents deployment. Check the Actions log for feed warnings. If GitHub pauses the schedule after 60 days of inactivity, re-enable the workflow from Actions.

For another static host set SITE_URL to its canonical root before building and serve dist/. The current edition has no payments or commercial transactions.

## Art

The cover is an imagined surface rendered from NASA Scientific Visualization Studio's [CGI Moon Kit](https://svs.gsfc.nasa.gov/4720/), using LRO LOLA elevation data. Other plates are original mathematical illustrations. Inter and Instrument Serif font licenses are included in public/.
