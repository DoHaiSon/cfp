"""Check from GitHub Actions which sources answer, before relying on them.

Two checks, both through :class:`pipeline.adapters.http.PoliteClient` (honest
User-Agent, ``robots.txt`` respected, a pause between two requests to one
host), so they see exactly what the weekly fetchers would see:

``pages``
    For series of a reference file whose page gave no dates: the lines of
    the page that name the year and the links that look like edition or
    date pages, to see where a series keeps its dates.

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

import yaml

from pipeline.adapters import official_pages, wikicfp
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


LINK_HINT = re.compile(r"dates?|deadline|call|submi|program|annual|meeting|convention|congress|conference|register",
                       re.I)


DATED = ("important_dates", "labelled_dates", "when_labelled")


def undated_slugs(log_text):
    """Slugs of series whose page answered in a dry run log but gave no dates."""
    slugs = set()
    for line in log_text.splitlines():
        found = re.match(r"^(?P<id>[a-z0-9]+?)(?:-(?P<year>\d{4}))?: \S+ -> HTTP 200(?P<rest>.*)$", line.strip())
        if found and not any(word in found.group("rest") for word in DATED):
            slugs.add(found.group("id"))
    return slugs


def explain_page(client, entry, year, lines=12, links=15):
    """Text lines naming ``year`` and promising links of one series page."""
    address = entry.get("homepage") or official_pages.fill_year(entry.get("url_template") or "", year)
    response = client.get(address)
    out = [f"### {entry['acronym']}: {address} -> HTTP {response.status}"]
    if not response.ok:
        return out
    page = official_pages.extract_page(response.text, entry["acronym"], year, entry.get("name"))
    named = [line.strip() for line in page["text"].splitlines() if str(year) in line and line.strip()]
    out += [f"  text: {line[:170]}" for line in named[:lines]]
    kept = 0
    for href, text in page["links"]:
        target = urllib.parse.urljoin(address, href or "")
        if not target.startswith("http") or not (str(year) in f"{href} {text}" or LINK_HINT.search(f"{href} {text}")):
            continue
        out.append(f"  link: {' '.join(str(text or '').split())[:60]} -> {target[:150]}")
        kept += 1
        if kept >= links:
            break
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("wikicfp", help="check WikiCFP categories")
    check.add_argument("categories", nargs="+", help="category names, as on cfp/allcat")
    pages = sub.add_parser("pages", help="show where series pages keep their dates")
    pages.add_argument("reference", help="series file")
    pages.add_argument("acronyms", nargs="*", help="acronyms to look at")
    pages.add_argument("--from-log", help="log of an official pages dry run: look at every series of the file "
                                          "whose page answered but gave no dates")
    pages.add_argument("--year", type=int, default=date.today().year + 1)
    args = parser.parse_args(argv)
    if args.command == "pages":
        wanted = {official_pages.coverage_key(acronym) for acronym in args.acronyms}
        if args.from_log:
            wanted |= undated_slugs(open(args.from_log, encoding="utf-8").read())
        entries = [entry for entry in yaml.safe_load(open(args.reference, encoding="utf-8")) or []
                   if official_pages.coverage_key(entry["acronym"]) in wanted]
        client = PoliteClient(min_delay=3.0)
        for entry in entries:
            print("\n".join(explain_page(client, entry, args.year)))
        return 0
    # WikiCFP's robots.txt asks for 5 s between requests.
    client = PoliteClient(min_delay=5.0)
    rows = probe_wikicfp(client, args.categories)
    print(markdown(rows))
    return 0 if any(row["rss_status"] in (200, 304) for row in rows) else 1


if __name__ == "__main__":
    sys.exit(main())
