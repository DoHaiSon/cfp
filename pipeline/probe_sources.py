"""Check from GitHub Actions which sources answer, before relying on them.

Two checks, both through :class:`pipeline.adapters.http.PoliteClient` (honest
User-Agent, ``robots.txt`` respected, a pause between two requests to one
host), so they see exactly what the weekly fetchers would see:

``wikicfp``
    For each WikiCFP category name: whether ``cfp/allcat`` lists it, how many
    calls its RSS feed and first listing page hold, and how many of those are
    for this year or later. Use it before adding a category to
    ``pipeline/adapters/config/wikicfp.yaml``.

The series pages are checked with a dry run of the official pages fetcher
(``python -m pipeline.adapters.official_pages fetch --no-editions
--no-series --reference <file>``), which reads them the way the weekly run
does. ``.github/workflows/probe-sources.yml`` runs both and writes the
results to the job summary.
"""

import argparse
import re
import sys
import urllib.parse
from datetime import date, timedelta

from pipeline.adapters import wikicfp
from pipeline.adapters.http import PoliteClient

ALLCAT_URL = f"{wikicfp.BASE}allcat"


def listed_categories(page_html):
    """Category names linked from WikiCFP's ``allcat`` page, lowercased."""
    names = set()
    for href in re.findall(r'href="[^"]*call\?conference=([^"&]+)', page_html or "", re.I):
        names.add(urllib.parse.unquote_plus(href).strip().lower())
    return names


def call_year(title):
    """Year a WikiCFP title or name ends with (``ICERI 2027``), or ``None``."""
    found = re.findall(r"(?<!\d)(20\d\d)(?!\d)", title or "")
    return int(found[-1]) if found else None


def probe_wikicfp(client, categories, today=None):
    """One result row per category.

    Returns
    -------
    A list of dicts ``{category, listed, rss_status, rss_items, listing_status,
    listing_rows, current, sample}``. ``listed`` is ``None`` when ``allcat``
    did not answer. ``current`` counts calls of this year or later.
    """
    today = today or date.today()
    allcat = client.get(ALLCAT_URL, max_age=timedelta(hours=1))
    names = listed_categories(allcat.text) if allcat.status in (200, 304) else None
    rows = []
    for category in categories:
        rss = client.get(wikicfp.rss_url(category), max_age=timedelta(hours=1))
        items = []
        if rss.status in (200, 304) and rss.text:
            try:
                items = wikicfp.parse_rss(rss.text)
            except Exception:  # noqa: BLE001 - a broken feed is a probe result
                items = []
        listing = client.get(wikicfp.listing_url(category, 1), max_age=timedelta(hours=1))
        listing_rows = []
        if listing.status in (200, 304) and listing.text:
            try:
                listing_rows, _ = wikicfp.parse_listing(listing.text)
            except Exception:  # noqa: BLE001
                listing_rows = []
        titles = [item.get("title") or "" for item in items] + [str(row.get("short") or "") for row in listing_rows]
        current = sum(1 for title in titles if (call_year(title) or 0) >= today.year)
        rows.append({"category": category, "listed": None if names is None else category.lower() in names,
                     "rss_status": rss.status, "rss_items": len(items), "listing_status": listing.status,
                     "listing_rows": len(listing_rows), "current": current, "sample": titles[:3]})
    return rows


def markdown(rows):
    """Rows of :func:`probe_wikicfp` as a Markdown table."""
    lines = ["| category | on allcat | RSS | RSS items | listing | rows | this year or later | sample |",
             "|---|---|---|---|---|---|---|---|"]
    for row in rows:
        listed = "?" if row["listed"] is None else ("yes" if row["listed"] else "no")
        sample = "; ".join(row["sample"]).replace("|", "/")
        lines.append(f"| {row['category']} | {listed} | {row['rss_status']} | {row['rss_items']} | "
                     f"{row['listing_status']} | {row['listing_rows']} | {row['current']} | {sample} |")
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("wikicfp", help="check WikiCFP categories")
    check.add_argument("categories", nargs="+", help="category names, as on cfp/allcat")
    args = parser.parse_args(argv)
    # WikiCFP's robots.txt asks for 5 s between requests.
    client = PoliteClient(min_delay=5.0)
    rows = probe_wikicfp(client, args.categories)
    print(markdown(rows))
    return 0 if any(row["rss_status"] in (200, 304) for row in rows) else 1


if __name__ == "__main__":
    sys.exit(main())
