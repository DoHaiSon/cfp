"""Find the website of upcoming editions that no source links.

EasyChair lists and some other sources give a name, a place and a deadline
but no website. This step asks the Exa search API (free plan: $10 of credit
each month, about 2,500 searches, no card) for "<acronym> <year> <name>" and
keeps the first result that names the edition and is not a submission system
or an aggregator. The address goes to ``data/raw/official/found_homepages.json``;
the official pages fetcher then reads it like any other homepage and keeps
what it finds only when the page names the edition.

Each edition is searched once. One with no match is searched again after
``RETRY_DAYS``. Without the ``EXA_API_KEY`` environment variable the step
does nothing.

Usage::

    python -m pipeline.adapters.homepage_search [--max-queries N]
"""

import argparse
import json
import os
import re
import sys
import urllib.request
from datetime import date, timedelta

from pipeline.adapters.http import USER_AGENT, write_atomic
from pipeline.adapters.official_pages import (EDITIONS_DIR, FOUND_FILE, core_acronym, is_submission_host,
                                             load_editions, load_json, page_of_other_year)
from pipeline.normalize.text import host_of

API_URL = "https://api.exa.ai/search"
RETRY_DAYS = 30
DEFAULT_MAX_QUERIES = 300
# Sites that list many conferences: never an edition's own website.
AGGREGATORS = (
    "clocate.com", "showsbee.com", "conferencealerts.com", "conferencealerts.co.in", "allconferencealert.com",
    "allconferencealert.net", "waset.org", "conferenceindex.org", "10times.com", "call4paper.com",
    "researchbib.com", "internationalconferencealerts.com", "ocean.event", "eventbrite.com", "meetup.com",
    "x.com", "twitter.com", "youtube.com", "wikipedia.org", "dblp.org", "ieeexplore.ieee.org",
    "dl.acm.org", "link.springer.com", "scholar.google.com", "sciencedirect.com", "papers.ssrn.com",
)


def has_website(edition):
    homepage = str(edition.get("homepage") or "")
    return homepage.startswith(("http://", "https://")) and not is_submission_host(homepage)


def targets(editions, found, today):
    """Editions to search, soonest first: upcoming, listed only by EasyChair, not searched lately."""
    chosen = []
    for edition in editions:
        if has_website(edition) or not edition.get("acronym") or not edition.get("year"):
            continue
        if {source.get("source") for source in edition.get("sources") or []} != {"easychair"}:
            continue
        if any("test" in str(flag) for flag in edition.get("flags") or []):
            continue
        start = edition.get("start")
        if (start and start < today.isoformat()) or int(edition["year"]) < today.year:
            continue
        entry = found.get(edition["id"]) or {}
        if entry.get("url"):
            continue
        checked = entry.get("checked")
        if checked and checked > (today - timedelta(days=RETRY_DAYS)).isoformat():
            continue
        chosen.append(edition)
    chosen.sort(key=lambda edition: (edition.get("start") or "9999", edition["id"]))
    return chosen


def query_of(edition):
    acronym = core_acronym(edition["acronym"])
    return " ".join(part for part in (acronym, str(edition["year"]), edition.get("name") or "") if part)


def _excluded(url):
    host = host_of(url) or ""
    return (is_submission_host(url) or url.lower().split("?")[0].endswith(".pdf")
            or any(host == site or host.endswith("." + site) for site in AGGREGATORS))


def pick(results, edition):
    """Address of the first result that is the edition's own site, or ``None``.

    A result counts when its title or address names the acronym, is not
    a submission system or an aggregator, and is not a page of another year.
    """
    acronym = core_acronym(edition["acronym"])
    pattern = re.compile(rf"(?<![a-z0-9]){re.escape(acronym)}(?![a-z])", re.I)
    for result in results:
        url = str(result.get("url") or "")
        title = str(result.get("title") or "")
        if not url.startswith(("http://", "https://")) or _excluded(url):
            continue
        if not (pattern.search(title) or pattern.search(url)):
            continue
        if page_of_other_year(url, title, int(edition["year"]), acronym):
            continue
        return url
    return None


def search(query, key, opener=urllib.request.urlopen):
    """Results of one Exa search, a list of ``{url, title}`` dicts."""
    body = json.dumps({"query": query, "type": "lite", "numResults": 8}).encode()
    request = urllib.request.Request(API_URL, data=body, method="POST", headers={
        "Content-Type": "application/json", "x-api-key": key, "User-Agent": USER_AGENT})
    with opener(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8")).get("results") or []


def run(editions, found, today, key, max_queries=DEFAULT_MAX_QUERIES, searcher=search, log=print):
    """Search up to ``max_queries`` editions and update ``found`` in place.

    Returns
    -------
    ``(searched, matched)`` counts.
    """
    searched = matched = 0
    for edition in targets(editions, found, today)[:max_queries]:
        query = query_of(edition)
        try:
            results = searcher(query, key)
        except Exception as error:  # noqa: BLE001 - a failed search is tried next run
            log(f"{edition['id']}: search failed ({type(error).__name__}), stopping")
            break
        searched += 1
        url = pick(results, edition)
        found[edition["id"]] = {"url": url, "checked": today.isoformat(), "query": query}
        if url:
            matched += 1
        log(f"{edition['id']}: {url or 'no match'}")
    return searched, matched


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--max-queries", type=int, default=DEFAULT_MAX_QUERIES)
    args = parser.parse_args(argv)
    key = os.environ.get("EXA_API_KEY")
    if not key:
        print("EXA_API_KEY is not set: no search")
        return 0
    found = load_json(FOUND_FILE)
    searched, matched = run(load_editions(EDITIONS_DIR), found, date.today(), key, args.max_queries)
    write_atomic(FOUND_FILE, json.dumps(found, indent=1, sort_keys=True, ensure_ascii=False) + "\n")
    print(f"searched {searched}, found {matched}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
