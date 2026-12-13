"""Find first-party reports on X. Store journal entries and links to existing entries."""
from datetime import date, datetime, timezone, timedelta
from html import unescape
from http.client import HTTPException
import json
import os
import re
import sys
import tempfile
import unicodedata
from urllib.parse import urlencode
from xml.etree import ElementTree

from collect import DATA, canonical, fetch, identities, read

PATH = DATA / "signals.json"
FEED = "https://www.latent.space/feed"
POST = re.compile(r"https://(?:www\.)?(?:x|twitter)\.com/(\w{1,15})/status/(\d{18,20})\b", re.ASCII)
PAPER = re.compile(r"https://arxiv\.org/(?:abs|pdf|html)/(\d{4}\.\d{4,5})(?:v\d+)?(?:\.pdf)?(?=$|[\s)#?,.])")
TOPICS = {
    "Mathematics": r"conjecture|theorem|erd[oő]s|counterexample|mathematical proof",
    "Astronomy": r"exoplanet|dwarf[ -]planet|galax(?:y|ies)|asteroid|supernova|black hole|pulsar",
    "Archaeology": r"archaeolog\w*|shipwreck|geoglyph|ancient inscription",
    "Biology": r"new species|new protein|novel enzyme|new genus",
    "Earth science": r"earthquakes?|seismic faults?|glaciers?",
    "Physics": r"superconduct\w*|quantum phase|particle physics",
}
TOPIC = re.compile(r"\b(?:" + "|".join(TOPICS.values()) + r")\b", re.I)
MODEL = r"(?:ChatGPT|GPT|Claude|Gemini|AlphaEvolve|AlphaFold|AlphaProof|neural network|machine learning)(?:[ -]?\d+(?:\.\d+)?)?"
ACTION = r"(?:discovered|identified|detected|located|found|proved|disproved|resolved|solved|revealed|uncovered|derived)"
FINDING = re.compile(r"\b" + ACTION + r"\b", re.I)
# Require the author to say what the model did. A model name in a paper's
# acknowledgments, or a reference to AI in a headline, is insufficient.
ROLE = re.compile(rf"\b({MODEL})\b(?:[- ](?:based|powered))?(?: (?:agents?|solvers?|models?))? (?:helped )?({ACTION})\b", re.I)
EXCLUDE = re.compile(r"\b(?:retracted|retraction|withdrawn|unconfirmed|debunked|disputed|hoax|rumou?r|allegedly|satire|hypothetically|"
                     r"incorrect|fake|mistake|not yet|remains open|no evidence|crypto|buy|sponsored|benchmark)\b", re.I)
INSTITUTES = {"googleresearch", "googledeepmind", "anthropicai", "openai", "nasa", "esa", "esahubble", "mit"}
ERRORS = (OSError, HTTPException, LookupError, ValueError, TypeError, AttributeError, ElementTree.ParseError)


def plain(text):
    return " ".join(unescape(re.sub(r"<[^>]*>", " ", text)).split())


def words(text):
    ascii_text = unicodedata.normalize("NFKD", text.casefold().replace("’", "'")).encode("ascii", "ignore").decode()
    return set(re.findall(r"[a-z0-9]{4,}", ascii_text)) - {
        "from", "using", "with", "that", "this", "have", "found", "study", "proof",
        "conjecture", "problem", "paper", "model", "research", "discovery", "discovered"}


def posts(html):
    for account, number in POST.findall(html):
        yield f"https://x.com/{account}/status/{number}"


def roundup():
    """Use the research roundup as a link index only. Never publish its prose."""
    items = ElementTree.fromstring(fetch(FEED)).findall("./channel/item")
    if not items:
        raise ValueError("empty roundup")
    for item in items:
        body = item.findtext("{http://purl.org/rss/1.0/modules/content/}encoded", "")
        for entry in re.findall(r"<li\b[^>]*>(.*?)</li>", body, re.S):
            if TOPIC.search(plain(entry)) or "1337isnot1337/status/" in entry:
                yield from posts(entry)


def hackernews(query):
    parameters = urlencode({"query": query, "tags": "story", "hitsPerPage": 100})
    for hit in json.loads(fetch("https://hn.algolia.com/api/v1/search_by_date?" + parameters))["hits"]:
        title = hit.get("title") or ""
        if not EXCLUDE.search(title) and (TOPIC.search(title) or FINDING.search(title) or query == "1337isnot1337"):
            yield from posts(hit.get("url") or "")


def submitted(url):
    number = int(POST.fullmatch(url)[2])
    return datetime.fromtimestamp(((number >> 22) + 1288834974657) / 1000, timezone.utc).date()


def report(url):
    """Confirm the post ID and byline with X before considering any mirror data."""
    account, number = POST.fullmatch(url).groups()
    embed = json.loads(fetch("https://publish.twitter.com/oembed?url=" + url))
    author = embed["author_name"]
    if (embed["url"].lower() != url.lower() or embed["author_url"].lower() != "https://x.com/" + account.lower()
            or not re.fullmatch(r"[\w .’'-]{2,55}", author)):
        return None
    text = plain(re.search(r"<p\b[^>]*>(.*?)</p>", embed["html"], re.S)[1])
    intro = re.split(r"…|https?://|pic\.twitter\.com/", text)[0].strip()
    if not TOPIC.search(intro) or EXCLUDE.search(intro):
        return None
    if "…" in text or "https://t.co/" in text:
        tweet = json.loads(fetch(f"https://api.fxtwitter.com/{account}/status/{number}"))["tweet"]
        text = " ".join(tweet["text"].split())
        if (tweet["id"] != number or tweet["author"]["screen_name"].lower() != account.lower()
                or len(intro) < 35 or not text.startswith(intro)):
            return None
    if not FINDING.search(text) or EXCLUDE.search(text):
        return None
    return author, text


def metadata(key):
    """Only request canonical arXiv pages, never follow URLs supplied in posts."""
    page = fetch("https://arxiv.org/abs/" + key)
    pairs = re.findall(r'<meta name="citation_(\w+)" content="([^"]+)"', page)
    values = {k: plain(v) for k, v in pairs}
    if values.get("arxiv_id") != key:
        raise ValueError("paper ID mismatch")
    authors = [plain(v) for k, v in pairs if k == "author"]
    return values["title"], values["abstract"], date.fromisoformat(values["date"].replace("/", "-")), authors


def article(url, author, text, key):
    """Match a concrete first-person finding to the linked author's recent preprint."""
    role = ROLE.search(text)
    if not role or not re.search(r"\b(?:we|our|I|my)\b", text, re.I) or EXCLUDE.search(text):
        return None
    if re.search(r"\b(?:never|didn't|not|if|maybe|might|could|imagine|failed|claims?)\b|\?", text[:role.start()].split(". ")[-1][-80:], re.I):
        return None
    account = POST.fullmatch(url)[1].lower()
    title, abstract, published, authors = metadata(key)
    when = submitted(url)
    if not authors or not timedelta(days=-2) <= when - published <= timedelta(days=60):
        return None
    if account not in INSTITUTES and not any(
            len(words(author)) >= 2 and words(author) == words(name) for name in authors):
        return None
    category = next((field for field, topic in TOPICS.items()
                     if re.search(rf"\b(?:{topic})\b", title + " " + abstract, re.I)
                     and re.search(rf"\b(?:{topic})\b", text, re.I)), None)
    if (not category or len(words(title) & words(text)) < 2 or EXCLUDE.search(title + " " + abstract)
            or not re.fullmatch(r"[\w ’'.,()–-]{12,110}", title) or len(title.split()) > 17):
        return None
    # Keep only complete, short findings. Never shorten a mathematical condition.
    # Normalize a quantified geometric statement followed by its equivalent formula.
    abstract = re.sub(
        r"Let \$([A-Z]) \\subset \\R\^3\$ be an arbitrary convex body\. We prove that \$\1\$ "
        r"can be covered by (\w+) smaller positive homothetic copies of itself: there exist ",
        r"We show that any three-dimensional convex body can be covered by \2 smaller copies of itself without rotating them. ", abstract)
    finding = re.search(r"\bWe (?:prove|show|demonstrate|report|find|identify|discover|detect|establish) "
                        r"[^.!?$:;<>\\]{20,145}\.(?= |$)", abstract)
    if not finding or len(finding[0].split()) > 23:
        return None
    result = finding[0].replace("We ", "The authors ", 1)
    model, action = role.groups()
    tail = re.sub(r"\ba simple, yet powerful, concept of ", "", text[role.end():])
    detail = re.match(r" ([^.!?;:\n]{5,85})[.:](?= |$)", tail)
    if not detail or not re.fullmatch(r"[\w ’'‘“”()-]+", detail[1]) or len(detail[1].split()) > 14:
        return None
    actor = f"solvers built on {model}" if "solvers on top of " in text[:role.start()].lower() else model
    role_text = f"According to {author}, {actor} {action} {detail[1]}."
    byline = authors[0].split(",")[0] + (" and colleagues describe" if len(authors) > 1 else " describes")
    return dict(id="post-" + POST.fullmatch(url)[2], title=title, summary=result, date=when.isoformat(),
                category=category, author=author, status="Author report", url=url, source="X", role=role_text,
                body=[result, f"{byline} the result in a preprint dated "
                      f"{published.strftime('%B %d, %Y')}. The post describes the AI contribution. "
                      "The preprint alone does not establish independent review."],
                related=[{"label": "Research preprint", "url": "https://arxiv.org/abs/" + key}])


def index(rows):
    lookup = {}
    for row in rows:
        for identity in identities(row) | {canonical(link["url"]) for link in row.get("related", [])}:
            lookup.setdefault(identity, row["id"])
    return lookup


def merge(existing, articles, candidates):
    """Promote a report's post to a citation if a paper or edited story supersedes it."""
    lookup = index(existing)
    rows, links = [], []
    for row in articles + candidates:
        if "story" in row:
            links.append(row)
            continue
        if canonical(row["url"]) in lookup:
            continue
        match = next((lookup[k] for k in sorted(index([row])) if k in lookup), None)
        if match:
            links.append(dict(story=match, label=row["author"] + " on X", url=row["url"]))
        else:
            rows.append(row)
            lookup.update(index([row]))
    for link in links:
        key = canonical(link["url"])
        if "id:" + link["story"] in lookup and key not in lookup:
            rows.append(link)
            lookup[key] = link["story"]
    return sorted(rows, key=lambda row: (row.get("date", ""), row["url"]), reverse=True)


def davis_result(url, text):
    """Match a numbered result from Davis to one specific catalogue proof."""
    if POST.fullmatch(url)[1].lower() != "1337isnot1337" or EXCLUDE.search(text):
        return None
    claim = re.search(
        r"\b(Astra|GPT(?:-\d+(?:\.\d+)?)?|Claude)(?: (?:agents?|swarm|team))? "
        r"(?:proved|solved|disproved) Erd[oő]s(?:’s)? (?:problems? )?#?(\d{1,5})\b", text, re.I)
    if not claim or re.search(r"\b(?:not|if|maybe|might|could|claims?|never)\b|\?",text,re.I):
        return None
    model, number = claim.groups()
    from collect import REPO, research_version
    sha = research_version()
    base = f"https://raw.githubusercontent.com/{REPO}/{sha}"
    catalogue = fetch(base+"/CONTENTS.md")
    found = []
    for line in catalogue.splitlines():
        row = re.match(rf"\| \[([^\]]+)\]\(results/(erdos-{number}-[a-z0-9-]+)/\) \| ([^|]+) \|", line)
        if not row or EXCLUDE.search(line) or re.search(r"partial|conditional|prior work|open question|withdraw|retract",line,re.I):
            continue
        title, slug, result = row.groups()
        if not re.search(r"\[(?:proof|written proof|self-audit|sources and self-audit)\]",line,re.I):
            continue
        # Keep the full mathematical conditions or withhold the post.
        if len(result)>340 or not result.endswith('.') or re.search(r"[$<>\\*\[\]`]",result+title):
            continue
        found.append((title,slug,result))
    if len(found)!=1:
        return None
    title,slug,result = found[0]
    return dict(id="post-"+POST.fullmatch(url)[2],title=title,summary=result,
                date=submitted(url).isoformat(),category="Mathematics",author="Cinna Davis",
                source="X",status="Author report",url=url,
                role=f"Davis credits {model} with solving Erdős problem {number}.",
                body=[result, f"Davis has published an argument for Erdős problem {number}. The linked catalogue records the author’s claim. Independent verification remains open."],
                related=[dict(label="Proposed proof",url=f"https://github.com/{REPO}/tree/{sha}/results/{slug}/"),
                         dict(label=f"Erdős problem {number}",url=f"https://www.erdosproblems.com/{number}")])


def discover(existing, previous, today):
    known = index(existing + [row for row in previous if "id" in row])
    seen = {canonical(row["url"]) for row in previous}
    targets = set()
    for name, batch in [("Latent Space", roundup()), *((q, hackernews(q)) for q in
                         ("conjecture", "Erdős", "discovered", "AI found", "1337isnot1337"))]:
        try:
            targets.update(url for url in batch if today - timedelta(days=45) <= submitted(url) <= today)
        except ERRORS as exc:
            print(f"::warning::X index {name} unavailable ({exc})", file=sys.stderr)
    targets = {u for u in targets if canonical(u) not in seen and canonical(u) not in known}
    print(f"Found {len(targets)} recent X links to check")
    for url in sorted(targets, key=lambda u: (u.lower().startswith("https://x.com/1337isnot1337/"), POST.fullmatch(u)[2]), reverse=True)[:20]:
        try:
            item = report(url)
            if not item:
                continue
            author, text = item
            # A first-party report may give a name and discovery instead of a DOI.
            if (url.lower().startswith("https://x.com/anthropicai/") and "id:dwarf-planet" in known
                    and all(term in text.lower() for term in ("koblischke", "dwarf planet", "claude"))):
                yield dict(story="dwarf-planet", label=author + " on X", url=url)
                continue
            if row := davis_result(url, text):
                yield row
                continue
            ids = set(PAPER.findall(text))
            if len(ids) == 1:
                if row := article(url, author, text, ids.pop()):
                    yield row
        except ERRORS as exc:
            print(f"::warning::Skipping X source {url} ({exc})", file=sys.stderr)


def main():
    existing = read(DATA / "collection.json") + read(DATA / "automatic.json") + read(DATA / "origins.json")
    previous = json.loads(PATH.read_text(encoding="utf-8")) if PATH.exists() else []
    candidates = list(discover(existing, previous, datetime.now(timezone.utc).date()))
    rows = merge(existing, previous, candidates)
    print(f"X — {sum('id' in r for r in rows)} reports, {sum('story' in r for r in rows)} extra links")
    if rows != previous:
        with tempfile.NamedTemporaryFile("w", dir=PATH.parent, delete=False, encoding="utf-8") as handle:
            handle.write(json.dumps(rows, ensure_ascii=False, indent=2) + "\n")
            os.fchmod(handle.fileno(), 0o644)
        os.replace(handle.name, PATH)


if __name__ == "__main__":
    main()
