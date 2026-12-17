"""Check the database against a reference list of well-known series.

The check runs after every normalization and writes
``data/review/series_coverage.json`` and ``data/review/series_coverage.md``.

The reference holds the well-known and long-running conferences
   and workshops of each field: the hand-checked list
   ``pipeline/adapters/config/reference_series.yaml`` plus every A* and A
   conference of the newest CORE/ICORE table that ranks it. A series counts
   as covered when the database holds an edition that has not ended yet,
   as between editions when its last edition ended less than
   :data:`BETWEEN_DAYS` days ago (the next one is usually not announced yet),
   as stale when its last edition is older, and as missing when it holds
   none. Series that are not covered are read from their official page
   by ``pipeline/adapters/official_pages.py``.

A run fails (exit code 1) only when ``--min-share`` is given and the share
of covered series falls below it, so that a broken fetcher shows up in
Actions instead of a quietly shrinking database.

Usage::

    python -m pipeline.coverage [--root .] [--today 2026-12-15]
"""

import argparse
import csv
import difflib
import json
import re
import sys
from datetime import date
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
REFERENCE_FILE = ROOT / "pipeline" / "adapters" / "config" / "reference_series.yaml"
SOCIAL_FILE = ROOT / "pipeline" / "adapters" / "config" / "social_series.yaml"
REFERENCE_FILES = (REFERENCE_FILE, SOCIAL_FILE)
SOURCES_FILE = ROOT / "data" / "taxonomy" / "ranking_sources.yaml"
LETTERS = ("A*", "A")
LIST_LIMIT = 60
BETWEEN_DAYS = 330
STATUSES = ("covered", "between", "stale", "missing")

# Coverage fields, in report order, with their labels.
FIELDS = {
    "ai": "Artificial intelligence",
    "machine-learning": "Machine learning",
    "computer-vision": "Computer vision",
    "nlp-speech": "NLP and speech",
    "data": "Data, databases and IR",
    "multimedia": "Multimedia",
    "security": "Security, privacy and cryptography",
    "networking": "Networking",
    "communications": "Communications",
    "mobile": "Mobile and IoT",
    "signal-processing": "Signal processing",
    "information-theory": "Information theory",
    "fusion-tracking": "Information fusion and tracking",
    "control": "Control",
    "robotics": "Robotics",
    "theory": "Theory and algorithms",
    "programming-languages": "Programming languages",
    "software-engineering": "Software engineering",
    "architecture-eda": "Architecture and EDA",
    "systems": "Systems",
    "hci": "Human-computer interaction",
    "graphics": "Graphics and VR",
    "education": "Computing education",
    "applied-computing": "Applied computing",
    "information-systems": "Information systems",
    # Social sciences and humanities (social_series.yaml).
    "economics": "Economics",
    "finance": "Finance and accounting",
    "management": "Management and business",
    "marketing": "Marketing",
    "education-research": "Education research",
    "psychology": "Psychology and cognitive science",
    "sociology": "Sociology and anthropology",
    "linguistics": "Linguistics and language teaching",
    "humanities": "Humanities, history and geography",
    "law": "Law",
    "political-science": "Political science and public policy",
    "communication": "Communication and media",
    "information-science": "Information science",
}

# Field of research codes of the CORE tables.
FOR_FIELDS = {
    "4601": "applied-computing", "4602": "ai", "4603": "computer-vision", "4604": "security",
    "4605": "data", "4606": "systems", "4607": "graphics", "4608": "hci", "4609": "information-systems",
    "4611": "machine-learning", "4612": "software-engineering", "4613": "theory", "CSE": "architecture-eda",
}

STOP_WORDS = {"of", "on", "and", "the", "for", "in", "international", "conference", "symposium", "workshop",
              "ieee", "acm", "annual", "joint", "a", "an", "to", "with", "its"}


def norm(text):
    """Lowercase letters and digits of an acronym, ``USENIX-Security`` -> ``usenixsecurity``."""
    return re.sub(r"[^a-z0-9]", "", str(text or "").lower())


def words(text):
    """Significant words of a name."""
    return {word for word in re.findall(r"[a-z0-9]+", str(text or "").lower()) if word not in STOP_WORDS}


def similar(left, right):
    """Whether two names describe the same event, by shared words."""
    a, b = words(left), words(right)
    if not a or not b:
        return True
    shared = len(a & b) / min(len(a), len(b))
    return shared >= 0.5 or difflib.SequenceMatcher(None, " ".join(sorted(a)), " ".join(sorted(b))).ratio() >= 0.6


def load_hand_list(paths=REFERENCE_FILES):
    """Entries of ``reference_series.yaml`` and ``social_series.yaml``.

    ``paths`` is one file or several; a missing file gives no entries.
    """
    if isinstance(paths, (str, Path)):
        paths = [paths]
    entries = []
    for path in paths:
        path = Path(path)
        if path.exists():
            entries.extend(yaml.safe_load(path.read_text(encoding="utf-8")) or [])
    return entries


def load_ranked(folder, sources_file=SOURCES_FILE):
    """A* and A conferences of the current CORE/ICORE table.

    The CORE family tables marked ``latest`` in
    ``data/taxonomy/ranking_sources.yaml`` are read newest first, as
    ``pipeline.normalize.ranking.latest_rank`` reads them. The newest table
    present decides which series are in, and gives their field. A series that
    it lists without a verdict (Multiconference, TBR, Merged) takes the
    verdict of the newest older table that has one; a verdict such as
    National or Unranked counts and keeps the series out. Series dropped
    from the newest table are left out.

    Parameters
    ----------
    folder
        ``data/raw/rankings``.
    sources_file
        ``ranking_sources.yaml``.

    Returns
    -------
    A dict from normalized acronym to ``{acronym, name, rank, table, field}``.
    """
    from pipeline.normalize.ranking import is_verdict, normalize_rank

    sources = yaml.safe_load(Path(sources_file).read_text(encoding="utf-8")) or []
    tables = [Path(folder) / f"{source['id']}.csv" for source in sources
              if source.get("family") == "CORE" and source.get("latest")]
    tables = [table for table in tables if table.exists()]
    if not tables:
        return {}
    ranked, pending = {}, {}
    for position, table in enumerate(tables):
        with open(table, encoding="utf-8", newline="") as handle:
            for row in csv.reader(handle):
                if len(row) < 7:
                    continue
                key = norm(row[2])
                if not key or key in ranked:
                    continue
                if position > 0 and key not in pending:
                    continue
                rank = normalize_rank(row[4].strip())
                if position == 0:
                    field = FOR_FIELDS.get(row[6].strip()[:4]) or FOR_FIELDS.get(row[6].strip()) or "applied-computing"
                    if not is_verdict(rank):
                        pending[key] = field
                        continue
                elif not is_verdict(rank):
                    continue
                else:
                    field = pending.pop(key)
                ranked[key] = {"acronym": row[2].strip(), "name": row[1].strip(), "rank": rank,
                               "table": table.stem, "field": field}
    return {key: row for key, row in ranked.items() if row["rank"] in LETTERS}


def build_reference(hand_list, ranked):
    """One list of reference series, hand entries first.

    Returns
    -------
    A list of dicts ``{acronym, name, field, kind, keys, rank, address}``.
    """
    reference, used = [], set()
    for entry in hand_list:
        keys = {norm(entry["acronym"])} | {norm(alias) for alias in entry.get("aliases") or []}
        keys.discard("")
        rank = next((ranked[key] for key in keys if key in ranked), None)
        used |= keys
        if entry.get("ended"):
            # A series that stopped is left out, also when a ranking table
            # still lists it.
            continue
        reference.append({
            "acronym": entry["acronym"], "name": entry.get("name"), "field": entry.get("field"),
            "kind": entry.get("kind", "conference"), "keys": sorted(keys),
            "rank": rank["rank"] if rank else None, "source": "reference_series",
            "address": entry.get("homepage") or entry.get("url_template") or entry.get("edition_url"),
        })
    for key, row in sorted(ranked.items()):
        if key in used:
            continue
        reference.append({
            "acronym": row["acronym"], "name": row["name"], "field": row["field"], "kind": "conference",
            "keys": [key], "rank": row["rank"], "source": row["table"], "address": None,
        })
    return reference


def edition_index(editions):
    """Editions grouped by normalized acronym and by series id."""
    index = {}
    for edition in editions:
        for key in {norm(edition.get("acronym")), norm(edition.get("series_id"))}:
            if key:
                index.setdefault(key, []).append(edition)
    return index


def finished(edition, today):
    """Whether an edition ended before ``today``."""
    end = edition.get("end") or edition.get("start")
    if end:
        return end < today.isoformat()
    return (edition.get("year") or 0) < today.year


def series_status(series, index, today):
    """Coverage status of one reference series.

    Returns
    -------
    A dict ``{status, editions, upcoming, name_mismatch}``. ``status`` is
    ``covered``, ``between``, ``stale`` or ``missing``.
    """
    found = {}
    for key in series["keys"]:
        for edition in index.get(key, []):
            found[edition["id"]] = edition
    matching = [edition for edition in found.values() if similar(series["name"], edition.get("name"))]
    mismatch = bool(found) and not matching
    editions = matching or list(found.values())
    upcoming = sorted((edition for edition in editions if not finished(edition, today)), key=lambda item: item.get("year") or 0)
    if upcoming:
        status = "covered"
    elif editions:
        last = max((edition.get("end") or edition.get("start") or f"{edition.get('year') or 0}-12-31") for edition in editions)
        try:
            age = (today - date.fromisoformat(last[:10])).days
        except ValueError:
            age = BETWEEN_DAYS + 1
        status = "between" if age <= BETWEEN_DAYS else "stale"
    else:
        status = "missing"
    return {"status": status, "editions": sorted(found), "upcoming": [edition["id"] for edition in upcoming],
            "name_mismatch": mismatch}


def coverage(reference, editions, today):
    """Coverage of every reference series and per field.

    Returns
    -------
    A dict with ``fields`` (one entry per field, in :data:`FIELDS` order) and
    ``series`` (one entry per reference series).
    """
    index = edition_index(editions)
    rows = []
    for series in reference:
        result = series_status(series, index, today)
        rows.append({key: series[key] for key in ("acronym", "name", "field", "kind", "rank", "source", "address")} | result)
    fields = []
    for field in list(FIELDS) + sorted({row["field"] for row in rows} - set(FIELDS)):
        members = [row for row in rows if row["field"] == field]
        if not members:
            continue
        counts = {status: sum(1 for row in members if row["status"] == status) for status in STATUSES}
        fields.append({"field": field, "label": FIELDS.get(field, field), "total": len(members), **counts,
                       "share": round((counts["covered"] + counts["between"]) / len(members), 3)})
    return {"fields": fields, "series": rows}


def markdown(result, today):
    """The report as markdown."""
    lines = [f"# Series coverage ({today.isoformat()})", "",
             "Covered: the database holds an edition that has not ended yet. Between editions: the last "
             f"edition ended less than {BETWEEN_DAYS} days ago. Stale: the last edition is older. "
             "Share counts covered and between editions.", "",
             "| Field | Series | Covered | Between editions | Stale | Missing | Share |",
             "|---|---|---|---|---|---|---|"]
    totals = {"total": 0, **{status: 0 for status in STATUSES}}
    for field in result["fields"]:
        lines.append(f"| {field['label']} | {field['total']} | {field['covered']} | {field['between']} | {field['stale']} | "
                     f"{field['missing']} | {field['share'] * 100:.0f}% |")
        for key in totals:
            totals[key] += field[key]
    share = (totals["covered"] + totals["between"]) / totals["total"] * 100 if totals["total"] else 0
    lines.append(f"| **All** | {totals['total']} | {totals['covered']} | {totals['between']} | {totals['stale']} | "
                 f"{totals['missing']} | {share:.0f}% |")
    for status, title in (("missing", "Missing"), ("stale", "Last edition older than a year")):
        rows = [row for row in result["series"] if row["status"] == status]
        lines += ["", f"## {title} ({len(rows)})", ""]
        for row in sorted(rows, key=lambda item: (item["field"] or "", item["acronym"]))[:LIST_LIMIT * 3]:
            rank = f", {row['rank']}" if row["rank"] else ""
            address = "official page known" if row["address"] else "no official page in the list"
            lines.append(f"- {row['acronym']} ({FIELDS.get(row['field'], row['field'])}{rank}): {row['name']}; {address}")
    mismatched = [row for row in result["series"] if row["name_mismatch"]]
    if mismatched:
        lines += ["", f"## Acronym found but the name differs ({len(mismatched)})", ""]
        lines += [f"- {row['acronym']}: {row['name']}; editions {', '.join(row['editions'][:4])}" for row in mismatched[:LIST_LIMIT]]
    return "\n".join(lines).rstrip() + "\n"


def load_editions(folder):
    """Published editions from ``data/public/editions``."""
    editions = []
    for path in sorted(Path(folder).glob("*.json")):
        try:
            editions.append(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            continue
    return editions


def run(root=ROOT, today=None, reference_file=REFERENCE_FILES):
    """Compute the coverage and write the report files.

    Returns
    -------
    A dict ``{coverage, markdown, share}``.
    """
    root = Path(root)
    today = today or date.today()
    reference = build_reference(load_hand_list(reference_file), load_ranked(root / "data" / "raw" / "rankings"))
    editions = load_editions(root / "data" / "public" / "editions")
    result = coverage(reference, editions, today)
    text = markdown(result, today)
    total = sum(field["total"] for field in result["fields"])
    share = sum(field["covered"] + field["between"] for field in result["fields"]) / total if total else 0.0
    out = root / "data" / "review"
    out.mkdir(parents=True, exist_ok=True)
    payload = {"generated_on": today.isoformat(), "share": round(share, 3), "fields": result["fields"],
               "series": result["series"]}
    (out / "series_coverage.json").write_text(json.dumps(payload, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    (out / "series_coverage.md").write_text(text, encoding="utf-8")
    return {"coverage": result, "markdown": text, "share": share}


def main(argv=None):
    """Command line entry point."""
    parser = argparse.ArgumentParser(description="Check series coverage")
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--today", default=None, help="date of the check, YYYY-MM-DD")
    parser.add_argument("--reference", default=None, help="reference list, defaults to the one under --root")
    parser.add_argument("--min-share", type=float, default=None, help="fail below this share of covered series")
    args = parser.parse_args(argv)
    today = date.fromisoformat(args.today) if args.today else None
    result = run(args.root, today, reference_file=Path(args.reference) if args.reference else
                 Path(args.root) / "pipeline" / "adapters" / "config" / "reference_series.yaml")
    for field in result["coverage"]["fields"]:
        print(f"{field['label']}: {field['covered']}/{field['total']} covered, {field['between']} between editions, "
              f"{field['stale']} stale, {field['missing']} missing")
    print(f"all fields: {result['share'] * 100:.0f}% covered")
    if args.min_share is not None and result["share"] < args.min_share:
        print(f"::error::series coverage {result['share'] * 100:.0f}% is below {args.min_share * 100:.0f}%")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
