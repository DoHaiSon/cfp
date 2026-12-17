"""The list of every conference and workshop series ever seen.

``data/state/series.json`` keeps one entry per series (the ``series_id`` of
the normalizer, so the series are already deduplicated across sources). Each
normalization adds the series of the editions it publishes and keeps every
series it already listed, also when no source lists the series this week, so
a conference seen once in any source stays known in later years.

The weekly fetch of official pages (:mod:`pipeline.adapters.official_pages`)
reads this list to look for the next edition of every series that has none
in the data yet: from the edition address with the year in it
(``https://iccais.info/2026`` gives ``https://iccais.info/{year}``) or from a
homepage without a year, which shows the newest edition.

Entry fields:

``acronym``, ``name``, ``kind``
    Of the newest edition (``kind`` is ``conference`` or ``workshop``).
``topics``
    Topic codes of the newest edition.
``years``
    Every edition year seen, oldest first.
``latest_year``, ``latest_edition``
    Year and id of the newest edition seen.
``homepages``
    Edition year (as text) to its homepage, the newest few.
``url_template``
    Edition address with ``{year}`` (2027) or ``{yy}`` (27), when a homepage
    names its own year.
``stable_homepage``
    Newest homepage with no year in it, which a series keeps from one
    edition to the next.
``sources``
    Every source that listed one of its editions.
``first_seen``
    Day of the first normalization that published an edition of the series.

The file holds no run time, so it changes only when the series change and a
normalization with no new data commits nothing.
"""

import json
import re
from pathlib import Path

SCHEMA = "cfp.series/1"
KEEP_HOMEPAGES = 4
YEAR_IN_URL = re.compile(r"(?<!\d)(?:19|20)\d\d(?!\d)")


def load(path):
    """Series entries of ``series.json``, ``{}`` when the file is missing or broken."""
    path = Path(path)
    if not path.exists():
        return {}
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        return {}
    series = value.get("series") if isinstance(value, dict) else None
    return series if isinstance(series, dict) else {}


def url_template(homepage, year, acronym=""):
    """Edition address with the year as a placeholder, or ``None``.

    The four-digit year counts when it stands in the address once and no
    other year does (``iccais.info/2026``, ``conf.researchr.org/home/icse-2026``,
    ``www.ndss-symposium.org/ndss2026/``). A two-digit year counts only
    right after the acronym (``icnp26.cs.ucr.edu``, ``globecom-26``).

    Parameters
    ----------
    homepage
        Homepage of one edition.
    year
        The edition's year.
    acronym
        The series' acronym.
    """
    if not homepage or not year or not str(homepage).startswith(("http://", "https://")):
        return None
    text = str(homepage)
    years = YEAR_IN_URL.findall(text)
    if years:
        if years != [str(year)]:
            return None
        return YEAR_IN_URL.sub("{year}", text)
    letters = re.sub(r"[^a-z0-9]", "", str(acronym or "").lower())
    if len(letters) < 2:
        return None
    short = f"{int(year) % 100:02d}"
    pattern = re.compile(rf"(?<![a-z0-9])({re.escape(letters)}[-_]?){short}(?!\d)", re.I)
    found = pattern.findall(text)
    if len(found) != 1:
        return None
    return pattern.sub(lambda match: match.group(1) + "{yy}", text)


def stable_homepage(homepage):
    """The homepage when its address names no year, else ``None``."""
    if not homepage or not str(homepage).startswith(("http://", "https://")):
        return None
    if YEAR_IN_URL.search(str(homepage)):
        return None
    return str(homepage)


def _kind(edition):
    kind = edition.get("kind")
    if isinstance(kind, dict):
        kind = kind.get("value")
    return kind or "conference"


def _topics(edition):
    topics = edition.get("topics")
    if isinstance(topics, dict):
        topics = topics.get("value")
    return list(topics or [])


def update(previous, editions, day):
    """Series list after a normalization.

    Parameters
    ----------
    previous
        Entries of the last ``series.json`` (:func:`load`).
    editions
        Published edition dicts (index or detail form) with ``series_id``.
    day
        ISO day of this normalization, ``2026-12-17``.

    Returns
    -------
    A new dict of entries. Series of ``previous`` that no edition names
    this time are kept unchanged.
    """
    series = {key: dict(value) for key, value in (previous or {}).items() if isinstance(value, dict)}
    by_series = {}
    for edition in editions:
        if edition.get("series_id") and edition.get("year"):
            by_series.setdefault(edition["series_id"], []).append(edition)
    for series_id, members in by_series.items():
        members.sort(key=lambda edition: (edition["year"], edition.get("parent_id") is None, edition.get("id") or ""))
        newest = members[-1]
        entry = series.get(series_id, {})
        years = sorted({int(year) for year in entry.get("years") or []} | {int(item["year"]) for item in members})
        homepages = {str(key): value for key, value in (entry.get("homepages") or {}).items()}
        sources = set(entry.get("sources") or [])
        template = entry.get("url_template")
        stable = entry.get("stable_homepage")
        for item in members:
            homepage = item.get("homepage")
            if isinstance(homepage, str) and homepage.startswith(("http://", "https://")):
                homepages[str(item["year"])] = homepage
            for source in item.get("sources") or []:
                name = source.get("source") if isinstance(source, dict) else source
                if name:
                    sources.add(str(name))
        for year in sorted(homepages, key=int):
            found = url_template(homepages[year], int(year), newest.get("acronym"))
            if found:
                template = found
            found = stable_homepage(homepages[year])
            if found:
                stable = found
        kept = sorted(homepages, key=int)[-KEEP_HOMEPAGES:]
        latest_year = max(years)
        latest = entry.get("latest_edition") if latest_year > newest["year"] else newest.get("id")
        series[series_id] = {
            "acronym": newest.get("acronym") or entry.get("acronym"),
            "name": newest.get("name") or entry.get("name"),
            "kind": _kind(newest),
            "topics": _topics(newest) or list(entry.get("topics") or []),
            "years": years,
            "latest_year": latest_year,
            "latest_edition": latest,
            "homepages": {year: homepages[year] for year in kept},
            "url_template": template,
            "stable_homepage": stable,
            "sources": sorted(sources),
            "first_seen": entry.get("first_seen") or day,
        }
    return series


def write(path, series):
    """Write ``series.json`` with sorted keys, so a weekly diff stays small."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    value = {"schema": SCHEMA, "count": len(series),
             "series": {key: series[key] for key in sorted(series)}}
    path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=1) + "\n", encoding="utf-8")
