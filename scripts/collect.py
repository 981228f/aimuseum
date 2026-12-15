#!/usr/bin/env python3
"""Collect recent AI-assisted discoveries using only public, read-only endpoints."""

import argparse
from html import unescape
from datetime import date, datetime, timezone
from http.client import HTTPException
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import subprocess
import time
import unicodedata
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

DATA = Path(__file__).resolve().parents[1] / "data"
REPO = "1337isnot1337/solved-conjectures"
TRACKER = "https://raw.githubusercontent.com/marcello-pichini/ai-science-tracker/main/data/discoveries.json"
MATH = "Solved Conjectures"
OPENAI = "OpenAI Mathematics"
SCIENCE = "AI Science Tracker"
FIELDS = {"biology": "Biology", "physics": "Physics", "astronomy": "Astronomy",
          "materials": "Materials", "chemistry": "Chemistry", "climate": "Earth science"}
STATUS = {"Preprint": "Preprint", "Peer-reviewed paper": "Peer reviewed"}
ARXIV = re.compile(r"https://arxiv\.org/(?:html|abs|pdf)/(\d{4}\.\d{4,5})(v\d+)?(?:\.pdf)?")
DOI = re.compile(r"https://doi\.org/(10\.\d{4,9}/[a-zA-Z0-9._()/+-]+)")
SLUG = r"[a-z0-9]+(?:-[a-z0-9]+)*"
CONTRIBUTION = re.compile(
    r"\b(?:predict|screen|classif|propos|discover|identif|detect|uncover|select|reveal|"
    r"deriv|calculat|design|revis|rank|generat|infer|guid|optimi[sz]|reconstruct)\w*", re.I)


def fetch(url):
    for attempt in range(3):
        try:
            with urlopen(Request(url, headers={"User-Agent": "AImuseum/1.0"}), timeout=15) as res:
                data = res.read(32_000_001)
            if len(data) > 32_000_000:
                raise ValueError("response exceeds 32 MB")
            return data.decode("utf-8")
        except (OSError, HTTPException) as exc:
            if attempt == 2 or (isinstance(exc, HTTPError) and exc.code < 500 and exc.code != 429):
                raise
            time.sleep(2 ** attempt)


def brief(text):
    if len(text) <= 190:
        return text
    end = text.rfind(". ", 0, 190)
    if end >= 90:
        return text[:end + 1]
    return text[:189].rsplit(" ", 1)[0].rstrip(",;:") + "…"


def dates(history):
    found = {}
    stamp = None
    for line in history.splitlines():
        if line.startswith("## "):
            match = re.match(r"## (\d{4}-\d{2}-\d{2}|\d{1,2} [A-Za-z]+ \d{4})\b", line)
            stamp = None
            if match:
                fmt = "%Y-%m-%d" if "-" in match[1] else "%d %B %Y"
                stamp = datetime.strptime(match[1], fmt).date().isoformat()
        if stamp:
            for slug in re.findall(rf"\(results/({SLUG})/", line):
                found[slug] = min(stamp, found.get(slug, stamp))
    return found


def research_version(repo=REPO):
    try:
        sha = json.loads(fetch(f"https://api.github.com/repos/{repo}/commits/main"))["sha"]
    except HTTPError as err:
        if err.code not in (403, 429):
            raise
        # Public Git transport still works when the anonymous REST allowance runs out.
        try:
            sha = subprocess.check_output(
                ["git", "ls-remote", f"https://github.com/{repo}.git", "refs/heads/main"],
                timeout=20, text=True, env={**os.environ, "GIT_TERMINAL_PROMPT": "0"}
            ).split()[0]
        except subprocess.SubprocessError as exc:
            raise ValueError("unable to resolve research repository version") from exc
    if not re.fullmatch("[a-f0-9]{40}", sha):
        raise ValueError("invalid commit")
    return sha


def maths():
    sha = research_version()
    base = f"https://raw.githubusercontent.com/{REPO}/{sha}"
    readme = fetch(f"{base}/README.md")
    contents = fetch(f"{base}/CONTENTS.md")
    published = dates(fetch(f"{base}/HISTORY.md"))
    if (re.search(r"curated by OpenAI Codex and \[?Cinna Davis\b", readme, re.I)
            and "### Contributor credits" in readme):
        author = "OpenAI Codex and Cinna Davis"
        role = "The collection credits OpenAI Codex and Cinna Davis as curators. It does not specify which proof steps came from Codex."
        credits = readme.split("### Contributor credits", 1)[1]
    elif "Cinna Davis and GPT-6.2 Astra" in readme.partition("## How to cite")[2]:
        author = "Cinna Davis and GPT-6.2 Astra"
        role = "The repository credits GPT-6.2 Astra as co-author. It does not assign individual proof steps to the model."
        credits = readme.split("## How to cite", 1)[1]
    else:
        raise ValueError("check attribution")
    ranked = readme.split("\n## Results\n")[1].split("\n## ")[0]
    accepted = set(re.findall(rf"\(results/({SLUG})/\) \| ✅", ranked))
    accepted.difference_update(re.findall(rf"\(results/({SLUG})/", credits))
    rows = []
    for line in contents.splitlines():
        match = re.match(rf"\| \[([^\]]+)\]\(results/({SLUG})/\) \| ([^|]+) \| (Complete[^|]*) \| ", line)
        if not match:
            continue
        title, slug, finding, scope = match.groups()
        if slug not in accepted or slug not in published:
            continue
        if re.search(r"contribut|credit|conditional|pending|withdraw|prior|remains open|refuted by", line, re.I):
            continue
        if re.search(r"[$`\\<>\[\]*]", title + finding + scope):
            continue
        rows.append(dict(
            id=f"proof-{slug}", title=title, summary=brief(finding), date=published[slug],
            category="Mathematics", author=author, role=role,
            status="Formal proof", source=MATH,
            url=f"https://github.com/{REPO}/tree/{sha}/results/{slug}/",
            body=[finding, f"Lean verification reported by the authors — {scope.rstrip('.')}. "
                  "The notes have not been peer reviewed. The date marks the first linked entry in the project history."],
            related=[{"label": "Collection credits", "url": "https://itsdavis.com/solved-conjectures/"},
                     {"label": "Result history", "url": f"https://github.com/{REPO}/blob/{sha}/HISTORY.md"},
                     {"label": "Original problems", "url": f"https://github.com/{REPO}/blob/{sha}/CONTENTS.md#primary-sources"}]))
    return rows


def openai_math():
    """One report per new research family, even for releases without a blog post."""
    sha = research_version("openai/math")
    base = f"https://raw.githubusercontent.com/openai/math/{sha}"
    history = fetch(base + "/history.md")
    contents = fetch(base + "/CONTENTS.md")
    root = f"https://github.com/openai/math/blob/{sha}"
    published = {}
    for heading, section in re.findall(r"^## ([^\n]+)\n(.*?)(?=^## |\Z)", history, re.M | re.S):
        stamp = datetime.strptime(heading.strip(), "%B %d, %Y").date()
        for key in re.findall(r"CONTENTS\.md#family-(\d+)\b", section):
            published[key] = min(stamp, published.get(key, stamp))

    rows = []
    # December 12 was the first release in the journal's coverage window.
    sections = re.split(r'<a name="family-(\d+)"></a>', contents)
    missing = {k for k in published if int(k) >= 382} - set(sections[1::2])
    if missing:
        raise ValueError("missing catalogue families: " + ", ".join(sorted(missing)))
    for key, section in zip(sections[1::2], sections[2::2]):
        if int(key) < 382:
            continue
        heading = section.splitlines()[0]
        match = re.match(rf"\*\*{key}\. (.+?)\.?\*\* (.+)", heading)
        if re.search(r"\b(withdrawn|retracted)\b", section, re.I):
            print(f"::warning::Withholding OpenAI family {key} after withdrawal")
            continue
        papers = re.findall(r"\]\((preprints/[A-Za-z0-9_-]+/paper\.pdf)\)", section)
        if not match or not papers or key not in published:
            raise ValueError(f"check OpenAI family {key} against history and manuscript map")
        title, detail = [unescape(re.sub(r"</?(?:i|b)>", "", part)) for part in match.groups()]
        if len(title) > 150 or re.search(r"[<>$`\\]", title):
            raise ValueError(f"unsupported title for OpenAI family {key}")
        first = re.split(r"(?<=\.) ", detail, maxsplit=1)[0]
        if not re.fullmatch(r"[^<>$`\\\[\]]{12,210}\.", first):
            first = f"The release includes {len(papers)} {'manuscript' if len(papers) == 1 else 'manuscripts'} on {title}."
        elif first.startswith("Proves "):
            first = "The model proposes a proof of " + first[7:]
        related = [dict(label="Research family", url=f"{root}/CONTENTS.md#family-{key}"),
                   dict(label="Release history", url=f"{root}/history.md#{published[key].strftime('%B-%-d-%Y').lower()}")]
        if f"(lean/docs/{key}.md)" in section:
            related.append(dict(label="What Lean checks", url=f"{root}/lean/docs/{key}.md"))
        rows.append(dict(id=f"openai-math-{key}", date=published[key].isoformat(),
                         title=title, summary=first,
                         category="Mathematics", author="OpenAI", source=OPENAI,
                         role="OpenAI attributes these manuscripts to an internal model working on open mathematical problems.",
                         status="Author report", url=f"{root}/{papers[0]}", related=related,
                         body=[f"From OpenAI’s mathematical catalogue — {first}",
                               "The linked manuscript is part of OpenAI’s public research collection. Formal checks can cover a narrower claim than the paper. AImuseum has not independently verified the argument."]))
    return rows


def papers():
    rows = []
    for item in json.loads(fetch(TRACKER)):
        evidence = item.get("evidence", {})
        rank = item.get("relevance", {})
        status = STATUS.get(evidence.get("publication_status"))
        field = FIELDS.get(item["field"])
        if not field or not status or item["source_type"] != "paper" or item["verification_status"] != "verified":
            continue
        if rank.get("novelty", 0) < 4 or rank.get("validation", 0) < 3:
            continue
        if evidence.get("test_type") not in {"direct test", "prospective or independent check", "replication or operational use"}:
            continue
        if not all(evidence.get(k) for k in ("ai_role", "tested", "unknown", "evidence_urls")):
            continue
        if not CONTRIBUTION.search(evidence["ai_role"]) or not item.get("source_review", {}).get("date"):
            continue
        title = item["title"]
        if not re.fullmatch(SLUG, item["id"]) or re.search(r"\b(launch\w*|release[sd]?|benchmark\w*|withdrawn|retracted|introducing)\b", title, re.I):
            continue
        link = next((u for u in (item["source_url"], item.get("paper_url", ""))
                     if ARXIV.fullmatch(u or "") or DOI.fullmatch(u or "")), None)
        if not link or ".." in link:
            continue
        rows.append(dict(
            id="science-" + item["id"], title=title, summary=brief(item["summary"]),
            date=item["publication_date"], category=field, source=SCIENCE, url=link,
            role=evidence["ai_role"], status=status, body=[item["summary"], evidence["unknown"]],
            related=[{"label": "AI Science Tracker evidence", "url":
                      f"https://aisciencetracker.org/share/{item['id']}.html"}]))
    return rows


def confirm(row):
    """Match the indexed work, publication type and date to a DOI registration."""
    arxiv = ARXIV.fullmatch(row["url"])
    if arxiv:
        key, version = arxiv.groups()
        record = json.loads(fetch(f"https://api.datacite.org/dois/10.48550/arXiv.{key}"))["data"]["attributes"]
        if record["doi"].lower() != f"10.48550/arxiv.{key}" or record["state"] != "findable" or row["status"] != "Preprint":
            return False
        stamp = next((d for d in record["dates"] if d["dateType"] == "Submitted"
                      and d["date"][:10] == row["date"] and (not version or d["dateInformation"] == version)), None)
        if not stamp or not re.fullmatch("v[0-9]+", stamp["dateInformation"]):
            return False
        row["url"] = f"https://arxiv.org/abs/{key}{stamp['dateInformation']}"
        authors = record["creators"]
        name = authors[0]["familyName"]
        title = record["titles"][0]["title"]
    else:
        key = DOI.fullmatch(row["url"])[1]
        record = json.loads(fetch("https://api.crossref.org/works/" + key))["message"]
        kind = "journal-article" if row["status"] == "Peer reviewed" else "posted-content"
        if record["DOI"].lower() != key.lower() or record["type"] != kind or record.get("update-to"):
            return False
        if not any(record.get(k, {}).get("date-parts", [[]])[0] == list(map(int, row["date"].split("-")))
                   for k in ("published", "published-online", "posted")):
            return False
        authors = record["author"]
        name = authors[0]["family"]
        title = record["title"][0]
    if re.search(r"withdrawn|retract(ed|ion)|correction:", title, re.I):
        return False
    row["author"] = name + (" et al." if len(authors) > 1 else "")
    return True


def canonical(url):
    if match := ARXIV.fullmatch(url.split("?")[0].split("#")[0]):
        return "arxiv:" + match[1]
    parts = urlsplit(url)
    path = parts.path.rstrip("/").lower()
    if parts.hostname == "github.com" and path.startswith("/openai/math/"):
        if match := re.search(r"/preprints/([^/]+)/paper\.pdf$", path):
            return "openai-paper:" + match[1]
        return "openai:" + path.split("/", 5)[-1] + "#" + parts.fragment
    if parts.hostname == "github.com" and path.startswith("/" + REPO + "/"):
        match = re.search(r"/results/([^/]+)", path)
        if match:
            return "proof:" + match[1]
    if parts.hostname == "www.nature.com" and path.startswith("/articles/"):
        return "doi.org/10.1038/" + path.split("/")[-1]
    if match := re.search(r"/doi/(?:abs/|full/|pdf/)?(10\.\d{4,9}/.+)", path):
        return "doi.org/" + match[1]
    if parts.hostname == "doi.org" and path.startswith("/10.48550/arxiv."):
        return "arxiv:" + path.split("arxiv.")[1]
    return (parts.hostname or "") + path


def identities(row):
    plain = unicodedata.normalize("NFKD", row["title"].casefold())
    return {"id:" + row["id"], "title:" + re.sub(r"[^a-z0-9]", "", plain), canonical(row["url"])}


def sync(source, candidates, previous, seen, today):
    if not candidates:
        raise ValueError("source empty or unrecognized schema")
    active = {item["id"] for item in candidates}
    missing = previous.keys() - active
    if len(missing) > max(1, len(previous) // 4):
        raise ValueError("too many records disappeared at once")
    for key in sorted(missing):
        print(f"::warning::Removing no-longer-eligible record {key}")
    result = []
    added = attempts = 0
    floor = min((x["date"] for x in previous.values()), default="")
    for row in sorted(candidates, key=lambda x: x["date"], reverse=True):
        if date.fromisoformat(row["date"]) > today:
            continue
        old = previous.get(row["id"])
        if not old and source != OPENAI and (row["date"] <= floor or added >= (3 if previous else 5)):
            continue
        keys = identities(row)
        if keys & seen:
            continue
        if source == SCIENCE:
            if old and (old["date"], old["status"], canonical(old["url"])) == (
                    row["date"], row["status"], canonical(row["url"])):
                row.update(author=old["author"], url=old["url"])
            else:
                if attempts >= 12:
                    continue
                attempts += 1
                try:
                    if not confirm(row):
                        continue
                except (OSError, HTTPException, LookupError, ValueError, TypeError) as error:
                    print(f"::warning::Metadata unavailable for {row['id']} ({error})", file=sys.stderr)
                    if not old:
                        continue
                    row = old
        elif old and all(old.get(k) == row.get(k) for k in ("title", "date", "body", "author", "role")) and (
                canonical(row["url"]) == canonical(old["url"]) and
                [link["label"] for link in row["related"]] == [link["label"] for link in old["related"]]):
            # Keep the exact cited commit across unrelated upstream changes.
            row.update(url=old["url"], related=old["related"])
        seen.update(keys)
        added += not old
        result.append(row)
    if attempts and not added and not result:
        raise ValueError("could not corroborate any paper")
    print(f"{source} — {added} added, {len(result)} total")
    return result


def read(path):
    entries = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    if not isinstance(entries, list) or len(entries) != len({x["id"] for x in entries}):
        raise ValueError(f"expected an array with unique IDs in {path}")
    return entries


def collect(output, collection=DATA / "collection.json"):
    if output.resolve() == collection.resolve():
        raise ValueError("output would overwrite the curated collection")
    seen = set()
    for row in read(collection) + read(collection.with_name("origins.json")):
        seen.update(identities(row))
        seen.update(canonical(link["url"]) for link in (row.get("related") or []))
    current = read(output)
    sources = {OPENAI: openai_math, MATH: maths, SCIENCE: papers}
    if any(item["source"] not in sources for item in current):
        raise ValueError("unrecognized automatic records")
    today = datetime.now(timezone.utc).date()
    merged = []
    failures = []
    for source, load in sources.items():
        previous = {x["id"]: x for x in current if x["source"] == source}
        try:
            rows = sync(source, load(), previous, seen.copy(), today)
        except (OSError, HTTPException, LookupError, ValueError, TypeError, AttributeError) as error:
            print(f"::warning::{source} unavailable ({error}). Keeping prior records.", file=sys.stderr)
            failures.append(source)
            rows = previous.values()
        for row in rows:
            keys = identities(row)
            if not keys & seen:
                seen.update(keys)
                merged.append(row)
    if len(failures) == len(sources):
        raise RuntimeError("all discovery sources failed, archive unchanged")
    merged.sort(key=lambda x: (x["date"], x["id"]), reverse=True)
    if merged == current and output.exists():
        return failures
    if not merged and current:
        raise RuntimeError("refusing to empty the archive")
    output.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(merged, ensure_ascii=False, indent=2) + "\n"
    with tempfile.NamedTemporaryFile("w", dir=output.parent, encoding="utf-8", delete=False) as handle:
        handle.write(payload)
        os.fchmod(handle.fileno(), 0o644)
    os.replace(handle.name, output)
    return failures


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DATA / "automatic.json")
    parser.add_argument("--health", type=Path, help="Write failed source names for the workflow")
    args = parser.parse_args()
    failed = collect(args.output)
    if args.health:
        args.health.write_text(", ".join(failed))
