"""Run every normalization step and write the public JSON files."""

import json
import re
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path

import yaml

from . import country as country_mod
from . import venues as venues_mod
from . import dedupe, event_dates, history, order as order_mod, overrides as overrides_mod, ranking, review
from . import date_noise
from . import places as places_mod
from . import series_state, settle, stamps
from .dates import to_utc
from pipeline.adapters import openreview as openreview_adapter
from .extract import extract
from .flags import compute_flags, edition_base_year, is_placeholder
from .text import fold, host_of, normalize_acronym, site_of
from .topics import Taxonomy, assign_topics, ranking_codes
from .tracks import TrackRules, fold_abstract_tracks, headline_track, natural_key, track_key  # noqa: F401

SCHEMA_VERSION = 1
RAW_SCHEMA = "cfp.raw/1"

PUBLISHER_RULES = (
    ("IEEE", r"\bieee\b"), ("ACM", r"\bacm\b"), ("Springer", r"\bspringer\b|\blncs\b"),
    ("IFIP", r"\bifip\b"), ("USENIX", r"\busenix\b"), ("Elsevier", r"\belsevier\b"),
    ("AAAI", r"\baaai\b"), ("SIAM", r"\bsiam\b"), ("IET", r"\biet\b"), ("SPIE", r"\bspie\b"),
    ("Optica", r"\boptica\b|\bosa\b"), ("IAPR", r"\biapr\b"), ("ISCA", r"\bisca\b"), ("EAI", r"\beai\b"),
    ("IOS Press", r"\bios press\b"), ("MDPI", r"\bmdpi\b"), ("SciTePress", r"\bscitepress\b|\binstic[c]?\b"),
)
PARENT_RE = re.compile(
    r"(?:co-?located with|in conjunction with|held with|affiliated with|satellite (?:event|workshop) of)\s+(?:the\s+)?"
    r"(?:ieee\s+|acm\s+)?(?P<acr>[A-Z][A-Za-z0-9&+-]{1,20})(?:\s*['’]?(?P<year>(?:19|20)?\d\d))?",
    re.I,
)
SIG_RE = re.compile(r"\bSIG[A-Z]{2,}\b")
DISPLAY_YEAR_RE = re.compile(r"[\s'’_-]*(?:(?:19|20)\d\d|['’]\d\d)\s*$")
SOURCE_REF_FIELDS = ("acronym", "year", "name", "location", "homepage", "start", "end")


def load_yaml(path, default):
    """Read a YAML file, returning a default when it is missing.

    Parameters
    ----------
    path
        File path.
    default
        Value returned for a missing or empty file.

    Returns
    -------
    The parsed content.
    """
    path = Path(path)
    if not path.exists():
        return default
    return yaml.safe_load(path.read_text(encoding="utf-8")) or default


def load_raw(folder):
    """Read every raw record from ``data/raw/<source>/<date>.jsonl``.

    The ``rankings`` folder and files outside the ``<source>/<date>.jsonl``
    pattern are skipped.

    Parameters
    ----------
    folder
        Path to ``data/raw``.

    Returns
    -------
    A tuple ``(records, problems)``. ``problems`` lists lines that are not
    valid JSON, so they are reported instead of silently dropped.
    """
    records = []
    problems = []
    for path in sorted(Path(folder).glob("*/*.jsonl")):
        if path.parent.name == "rankings":
            continue
        with open(path, encoding="utf-8") as handle:
            for number, line in enumerate(handle, start=1):
                if not line.strip():
                    continue
                try:
                    record = json.loads(line)
                except ValueError as error:
                    problems.append(f"{path}:{number}: {error}")
                    continue
                record.setdefault("source", path.parent.name)
                if not record.get("fetched_at"):
                    record["fetched_at"] = path.stem[:10] + "T00:00:00Z"
                records.append(record)
    return records, problems


def pick(cluster, field):
    """First non-empty value of a field, best record first.

    Records with the edition's own acronym come first, then a record of the
    event before one of its tracks, then official sources, then a record
    marked as a conference, then the most recent snapshot (see
    :func:`dedupe.display_order`).

    Parameters
    ----------
    cluster
        Candidate records of one edition.
    field
        Field name.

    Returns
    -------
    The value or ``None``.
    """
    ordered = dedupe.display_order(cluster)
    for candidate in ordered:
        value = candidate.get(field)
        if value not in (None, "", []):
            return value
    return None


def pick_homepage(cluster):
    """Best homepage of an edition, avoiding submission-system pages.

    Parameters
    ----------
    cluster
        Candidate records.

    Returns
    -------
    A URL or ``None``.
    """
    ordered = dedupe.display_order(cluster)
    for candidate in ordered:
        if candidate.get("homepage") and site_of(candidate["homepage"]):
            return candidate["homepage"]
    return pick(cluster, "homepage")


def resolve_publisher(cluster, name, override):
    """Publisher of an edition.

    Parameters
    ----------
    cluster
        Candidate records.
    name
        Full name.
    override
        Reviewer value or ``None``.

    Returns
    -------
    A ``{value, status, method}`` dict.
    """
    if override:
        return {"value": override, "status": "resolved", "method": "override"}
    raw_value = pick(cluster, "publisher_raw")
    text = fold(" ".join(str(part) for part in (raw_value, name, pick(cluster, "acronym")) if part))
    sig = SIG_RE.search(" ".join(str(part) for part in (raw_value, name, pick(cluster, "acronym")) if part))
    # Every publisher named, in the order named: "IEEE/ACM ..." is
    # published by both, so it is "IEEE/ACM" and no one has to choose.
    found = settle.publisher_labels(text, PUBLISHER_RULES, [("ACM", sig.start())] if sig else ())
    if raw_value and found:
        return {"value": found[0], "status": "resolved", "method": "source"}
    if raw_value:
        return {"value": str(raw_value).strip(), "status": "resolved", "method": "source"}
    if found:
        return {"value": "/".join(found), "status": "resolved", "method": "keyword_rule"}
    return {"value": None, "status": "unknown", "method": "none"}


def resolve_kind(cluster, name, override):
    """Conference or workshop.

    Parameters
    ----------
    cluster
        Candidate records.
    name
        Full name.
    override
        Reviewer value or ``None``.

    Returns
    -------
    A ``{value, status, method}`` dict. An event with no sign of being a
    workshop is a conference, recorded with method ``default``.
    """
    if override in ("conference", "workshop"):
        return {"value": override, "status": "resolved", "method": "override"}
    raw_value = fold(str(pick(cluster, "kind_raw") or ""))
    if raw_value in ("workshop", "conference"):
        return {"value": raw_value, "status": "resolved", "method": "source"}
    if raw_value in ("symposium", "congress", "summit", "forum"):
        return {"value": "conference", "status": "resolved", "method": "source"}
    if re.search(r"\bworkshops?\b", fold(name)):
        return {"value": "workshop", "status": "resolved", "method": "keyword_rule"}
    return {"value": "conference", "status": "resolved", "method": "default"}


def display_acronym(acronym):
    """Acronym as shown on the site, without the year the source appended.

    Parameters
    ----------
    acronym
        Acronym from the source, such as ``SPCOM 2027`` or ``IWSC'27``.

    Returns
    -------
    The acronym without a trailing year, or the input when nothing is left.
    """
    if not acronym:
        return acronym
    stripped = DISPLAY_YEAR_RE.sub("", str(acronym)).strip()
    return stripped or str(acronym).strip()


def utc_now():
    """Current time as an ISO string in UTC with a ``Z`` suffix.

    Returns
    -------
    The time string, truncated to seconds.
    """
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")



def set_topics(edition, result, codes):
    """Store a topic result of :func:`topics.assign_topics` on an edition."""
    edition["topics"] = {"value": result["value"], "status": result["status"], "method": result["method"]}
    edition["topics_reason"] = result["reason"]
    edition["topics_unmapped"] = result["unmapped"]
    edition["topics_for"] = codes


def merge_track_spellings(grouped):
    """Merge milestone observations of tracks whose names differ only in spelling.

    Sources name the same track differently (ai-deadlines ``industry``,
    OpenReview ``Industry Track``). Each set of names with one
    :func:`track_key` becomes one track, named by the spelling that equals
    the key, else the one with most observations, else the shortest.

    Parameters
    ----------
    grouped
        Dict from ``(track, type)`` to observations, from
        :func:`history.observations`.

    Returns
    -------
    The same mapping with merged tracks, observations in time order.
    """
    counts = {}
    for (track, _), items in grouped.items():
        counts[track] = counts.get(track, 0) + len(items)
    by_key = {}
    for track in counts:
        by_key.setdefault(track_key(track), []).append(track)
    name = {}
    for key, tracks in by_key.items():
        chosen = min(tracks, key=lambda track: (track != key, -counts[track], len(track), track))
        for track in tracks:
            name[track] = chosen
    merged = {}
    for (track, milestone_type), items in grouped.items():
        merged.setdefault((name[track], milestone_type), []).extend(items)
    for items in merged.values():
        items.sort(key=lambda item: (item["observed_at"], not item["official"], item["ref"]))
    return merged


COMMITMENT_MATCH = timedelta(days=1)


def retype_commitments(grouped, cluster):
    """Move submission dates that are an edition's commitment deadline to ``other``.

    A conference that takes papers reviewed in ACL Rolling Review (EMNLP,
    NAACL, ACL, EACL) opens its own OpenReview submission form only for the
    commitment of reviewed papers, so OpenReview gives the commitment
    deadline as the venue's submission deadline, weeks after the ARR paper
    deadline that the aggregators give. Being official, it would replace
    their date. A submission date of any source is read as the commitment
    deadline when it lies within ``COMMITMENT_MATCH`` of a date that a
    source of the same edition labels as a commitment deadline
    (``commitment_dates`` of the candidates, see
    :func:`~pipeline.normalize.extract.is_commitment`) and some source gives
    an earlier submission date for the edition, so that the edition keeps a
    paper deadline. The date is not dropped: it stays a milestone of type
    ``other`` and the move is recorded.

    Parameters
    ----------
    grouped
        Dict from ``(track, type)`` to observations, from
        :func:`merge_track_spellings`.
    cluster
        Candidate records of the edition.

    Returns
    -------
    ``(grouped, retyped)``. ``grouped`` is a new mapping with the moved
    observations under ``(track, "other")``. ``retyped`` lists each moved
    date once per track with ``track``, ``type`` (``submission``),
    ``new_type`` (``other``), ``at``, ``reason`` (``commitment_deadline``),
    ``refs``, ``sources`` and ``matched`` (the refs whose label names the
    commitment deadline).
    """
    commitments = [(to_utc(at), candidate["ref"]) for candidate in cluster
                   for at in candidate.get("commitment_dates") or []]
    commitments = [(moment, ref) for moment, ref in commitments if moment]
    if not commitments:
        return grouped, []

    def matching(moment):
        return sorted({ref for other, ref in commitments if moment and abs(other - moment) <= COMMITMENT_MATCH})

    papers = [to_utc(item["at"]) for (_, milestone_type), items in grouped.items() if milestone_type == "submission"
              for item in items if item["at"]]
    papers = [moment for moment in papers if moment and not matching(moment)]
    result = {key: list(items) for key, items in grouped.items()}
    retyped = {}
    for (track, milestone_type), items in grouped.items():
        if milestone_type != "submission":
            continue
        for item in items:
            moment = to_utc(item["at"]) if item["at"] else None
            refs = matching(moment)
            if not refs or not any(paper < moment - COMMITMENT_MATCH for paper in papers):
                continue
            result[(track, milestone_type)].remove(item)
            result.setdefault((track, "other"), []).append(dict(item, raw_type="Commitment deadline"))
            entry = retyped.setdefault((track, item["at"]), {
                "track": track, "type": "submission", "new_type": "other", "at": item["at"],
                "reason": "commitment_deadline", "refs": [], "sources": [], "matched": refs})
            if item["ref"] not in entry["refs"]:
                entry["refs"].append(item["ref"])
            if item["source"] not in entry["sources"]:
                entry["sources"].append(item["source"])
    result = {key: items for key, items in result.items() if items}
    for items in result.values():
        items.sort(key=lambda item: (item["observed_at"], not item["official"], item["ref"]))
    entries = sorted(retyped.values(), key=lambda entry: (entry["track"], entry["at"]))
    for entry in entries:
        entry["refs"].sort()
        entry["sources"].sort()
    return result, entries


def tracks_of(cluster):
    """Provenance of the track records joined to an edition.

    Parameters
    ----------
    cluster
        Candidate records of the edition.

    Returns
    -------
    One ``track_attach`` dict (see :func:`dedupe.attach_tracks`) per source
    ref with ``track_of``, sorted by ref: the parent venue it names, its
    track names, how the parent was found (``none`` when the edition is the
    track record's own) and the refs of the parent's records.
    """
    entries = {}
    for candidate in sorted(cluster, key=lambda item: item["fetched_at"]):
        if candidate.get("track_attach"):
            entries[candidate["ref"]] = candidate["track_attach"]
    return [entries[ref] for ref in sorted(entries)]


def drop_placeholders(items, base_year):
    """Split milestone observations into real dates and placeholders.

    Parameters
    ----------
    items
        Observations of one milestone from :func:`history.observations`.
    base_year
        Year the edition's milestones are judged against.

    Returns
    -------
    ``(kept, dropped)``. ``kept`` are the observations whose date is not a
    placeholder (see :func:`flags.is_placeholder`), with placeholder dates
    also taken out of their ``previous`` lists so they never show in the
    history. ``dropped`` lists each placeholder date once with ``at``,
    ``reason`` (``placeholder``), ``refs`` and ``sources``.
    """
    kept = []
    dropped = {}
    for item in items:
        previous = [old for old in item["previous"] if not is_placeholder(old, base_year, item["observed_at"])]
        if is_placeholder(item["at"], base_year, item["observed_at"]):
            entry = dropped.setdefault(item["at"], {"at": item["at"], "reason": "placeholder", "refs": [], "sources": []})
            if item["ref"] not in entry["refs"]:
                entry["refs"].append(item["ref"])
            if item["source"] not in entry["sources"]:
                entry["sources"].append(item["source"])
            continue
        kept.append(dict(item, previous=previous))
    entries = sorted(dropped.values(), key=lambda entry: entry["at"])
    for entry in entries:
        entry["refs"].sort()
        entry["sources"].sort()
    return kept, entries


def run(root, generated_at=None, geonames=None, write=True):
    """Normalize all raw data under ``root`` and write the outputs.

    Parameters
    ----------
    root
        Repository root.
    generated_at
        ISO time to write into outputs, defaults to now. Tests pass a fixed
        value so outputs are reproducible.
    geonames
        Path to the GeoNames ``cities15000`` file. When missing, the seed city
        table in ``data/taxonomy`` is used and the report says so.
    write
        Write files when true. Tests can read the returned dict instead.

    The index carries ``data_updated_at``, the time the published content
    last changed (see :mod:`.stamps`), beside the run's ``generated_at``.

    Returns
    -------
    A dict with ``index``, ``editions`` (id to detail), ``rankings``,
    ``topics``, ``queue``, ``quality`` (markdown), ``metrics``,
    ``coverage`` and ``issue`` (markdown).
    """
    root = Path(root)
    data = root / "data"
    taxonomy_dir = data / "taxonomy"
    generated_at = generated_at or utc_now()
    sources_info = load_yaml(taxonomy_dir / "sources.yaml", {})
    topic_list = load_yaml(taxonomy_dir / "topics.yaml", [])
    taxonomy = Taxonomy(topic_list, load_yaml(taxonomy_dir / "source_topic_map.yaml", {}),
                        load_yaml(taxonomy_dir / "for_topic_map.yaml", {}),
                        load_yaml(taxonomy_dir / "topic_fallback.yaml", {}),
                        load_yaml(taxonomy_dir / "source_label_rules.yaml", {}))
    aliases = load_yaml(taxonomy_dir / "country_aliases.yaml", {})
    blocked = load_yaml(taxonomy_dir / "blocked_domains.yaml", []) or []
    flag_rules = load_yaml(taxonomy_dir / "flag_rules.yaml", {})
    ranking_sources = load_yaml(taxonomy_dir / "ranking_sources.yaml", [])
    track_rules = TrackRules(load_yaml(taxonomy_dir / "tracks.yaml", {}))
    now = to_utc(generated_at)
    cities = country_mod.load_city_table(geonames, taxonomy_dir / "cities_seed.tsv",
                                         load_yaml(taxonomy_dir / "well_known_cities.yaml", {}))
    country_index = country_mod.build_country_index(aliases)
    overrides = overrides_mod.load_overrides(data / "overrides")
    state = history.load_state(data / "state" / "history.json")

    raw_records, raw_problems = load_raw(data / "raw")
    candidates = []
    for raw in raw_records:
        info = sources_info.get(str(raw.get("source")), {})
        candidate = extract(raw, info)
        if candidate["other_year_page"]:
            # Read from the site of another edition: none of it is this one's.
            continue
        if candidate["source"] == "openreview" and openreview_adapter.is_course(candidate["venue_id"] or ""):
            # Fetched before the adapter skipped courses: a class, not an event.
            continue
        ref_fix = overrides["editions"].get(candidate["ref"], {})
        for field in SOURCE_REF_FIELDS:
            if field in ref_fix:
                candidate[field] = ref_fix[field]
        if "acronym" in ref_fix:
            candidate["acronym_norm"] = normalize_acronym(ref_fix["acronym"])
        if "start" in ref_fix or "end" in ref_fix:
            candidate["start"] = candidate["start"] or candidate["end"]
            candidate["end"] = candidate["end"] or candidate["start"]
            if event_dates.check(candidate["start"], candidate["end"], None)[0] is None:
                candidate["end"] = candidate["start"]
            candidate["date_options"] = [{"start": candidate["start"], "end": candidate["end"], "origin": "override"}]
        if "homepage" in ref_fix:
            candidate["host"] = host_of(ref_fix["homepage"])
            candidate["site"] = site_of(ref_fix["homepage"])
        candidates.append(candidate)

    queue = []
    parsed = [candidate for candidate in candidates if candidate["acronym_norm"] and candidate["year"]]
    unparsed_refs = {}
    for candidate in candidates:
        if candidate["acronym_norm"] and candidate["year"]:
            continue
        unparsed_refs.setdefault(candidate["ref"], candidate)
    for ref, candidate in sorted(unparsed_refs.items()):
        missing = [field for field in ("acronym", "year") if not (candidate["acronym_norm"] if field == "acronym" else candidate["year"])]
        queue.append(review.item(
            "unparsed_record", ref,
            f"{ref}: no {' or '.join(missing)} in the record ({candidate['name'] or candidate['raw'].get('title') or 'no title'})",
            f"- edition: {ref}\n  acronym: \n  year: ",
            refs=[ref], raw={key: candidate["raw"].get(key) for key in ("title", "name", "acronym", "year", "location", "when")},
            reason="the record has no " + " or ".join(missing)))

    tables = ranking.load_tables(data / "raw" / "rankings", ranking_sources)
    groups = dedupe.merge_within_source(parsed)
    clusters, possible = dedupe.merge_across_sources(groups, overrides["same"], overrides["different"],
                                                     dedupe.ranking_titles(tables))
    clusters = dedupe.attach_tracks(clusters, overrides["different"])
    series_ids = dedupe.assign_series(clusters, tables, ranking_sources)
    edition_ids = dedupe.assign_edition_ids(series_ids, clusters)

    for entry in possible:
        left, right = entry["refs"][0][0], entry["refs"][1][0]
        queue.append(review.item(
            "possible_duplicate", "|".join(sorted((left, right))),
            f"{display_acronym(entry['acronyms'][0])} ({left}) and {display_acronym(entry['acronyms'][1])} ({right}) share only the {entry['signal']} signal",
            f"- same: [{left}, {right}]\n# or, when they are different events:\n- different: [{left}, {right}]",
            refs=[left, right], signal=entry["signal"], names=entry["names"]))

    editions = []
    for cluster, series_id, edition_id in zip(clusters, series_ids, edition_ids):
        head = dedupe.latest(cluster)
        refs = sorted({candidate["ref"] for candidate in cluster})
        fix = overrides_mod.edition_override(overrides, edition_id, refs)
        name = fix.get("name") or pick(cluster, "name")
        dates_choice = event_dates.choose(cluster, head["year"], fix)
        start, end = dates_choice["start"], dates_choice["end"]
        homepage = fix.get("homepage") or pick_homepage(cluster)
        editions.append({
            "id": edition_id, "series_id": fix.get("series_id") or series_id,
            "acronym": display_acronym(fix.get("acronym") or head["acronym"]), "acronym_norm": head["acronym_norm"], "year": head["year"],
            "name": name, "start": start, "end": end, "homepage": homepage,
            "location": pick(cluster, "location"), "country_hint": pick(cluster, "country_hint"),
            "cluster": cluster, "refs": refs, "fix": fix,
            "event_dates_dropped": dates_choice["dropped"], "dates_provenance": dates_choice["provenance"],
        })

    by_series = {}
    for edition in editions:
        by_series.setdefault(edition["series_id"], []).append(edition)
    for members in by_series.values():
        members.sort(key=lambda edition: edition["year"])

    edition_by_acr_year = {}
    for edition in editions:
        edition_by_acr_year.setdefault((edition["acronym_norm"], edition["year"]), []).append(edition["id"])

    for edition in editions:
        fix = edition["fix"]
        cluster = edition["cluster"]
        if "country" in fix:
            value = str(fix["country"]).upper() if fix["country"] else None
            edition["country"] = {"value": value, "status": "resolved" if value else "unknown", "method": "override"}
            edition["city"] = fix.get("city") or None
            edition["country_reason"] = None
            edition["country_candidates"] = []
        else:
            result = places_mod.choose(dedupe.display_order(cluster), edition["homepage"], cities, country_index)
            edition["location"] = result["location"]
            edition["country"] = {"value": result["value"], "status": result["status"], "method": result["method"]}
            edition["city"] = fix.get("city") or result["city"]
            edition["country_reason"] = result["reason"]
            edition["country_candidates"] = result["candidates"]
            edition["corrected_city"] = result["corrected_city"]
        edition["venues"] = venues_mod.resolve(cluster, edition["year"], edition["homepage"], cities, country_index)
        venues_mod.settle_place(edition, fix)
        edition["publisher"] = resolve_publisher(cluster, edition["name"], fix.get("publisher"))
        edition["kind"] = resolve_kind(cluster, edition["name"], fix.get("kind"))
        parent_id = fix.get("parent_id")
        if parent_id is None and edition["kind"]["value"] == "workshop":
            parent_text = pick(cluster, "parent_raw")
            match = PARENT_RE.search(str(parent_text or "")) or PARENT_RE.search(edition["name"] or "")
            acronym = None
            if parent_text and not match:
                acronym = str(parent_text)
            elif match:
                acronym = match.group("acr")
            if acronym:
                matches = edition_by_acr_year.get((normalize_acronym(acronym), edition["year"]), [])
                matches = [item for item in matches if item != edition["id"]]
                if len(matches) == 1:
                    parent_id = matches[0]
        edition["parent_id"] = parent_id
    places_mod.inherit_from_parent(editions)

    new_state = {}
    for edition in editions:
        grouped = merge_track_spellings(history.observations(edition["cluster"]))
        grouped, retyped = retype_commitments(grouped, edition["cluster"])
        grouped, folded = fold_abstract_tracks(grouped, track_rules)
        # A stored change to or from a date now read as the commitment
        # deadline was never a change of the paper deadline.
        retyped_at = {(entry["track"], to_utc(entry["at"])) for entry in retyped}
        stored = state.get(edition["id"], {})
        tracks = {}
        all_milestones = []
        edition_state = {}
        base_year = edition_base_year(edition)
        live = history.live_dates(edition["cluster"])
        dropped = []
        outranked = []
        picks = {}
        for (track, milestone_type), items in sorted(grouped.items()):
            key = f"{track}/{milestone_type}"
            items, placeholders = drop_placeholders(items, base_year)
            dropped += [dict(entry, track=track, type=milestone_type) for entry in placeholders]
            stored_changes = [change for change in stored.get(key) or []
                              if not any(is_placeholder(change.get(side), base_year, change.get("detected_at"))
                                         for side in ("old", "new"))
                              and not (milestone_type == "submission"
                                       and any((track, to_utc(change.get(side))) in retyped_at
                                               for side in ("old", "new")))
                              and not history.read_together(change, live, milestone_type)]
            if not items:
                if stored_changes:
                    edition_state[key] = stored_changes
                continue
            line = history.timeline(items, milestone_type)
            # A stored change to or from a listing date that now loses to a
            # fuller record never changed the published value.
            stored_changes = history.drop_outranked(stored_changes, [item["at"] for item in line["outranked"]])
            changes = history.merge_state(stored_changes, line["history"])
            if changes:
                edition_state[key] = changes
            current = line["current"]
            picks.setdefault(track, {})[milestone_type] = {
                "current": current, "items": items, "changes": changes, "outranked": line["outranked"],
                "extended": order_mod.is_extension(changes, current["at"])}
        start_day, end_day = order_mod.day_of(edition["start"]), order_mod.day_of(edition["end"])
        for track, track_picks in picks.items():
            settled = order_mod.settle(track_picks, start_day, end_day)
            for milestone_type, chosen in track_picks.items():
                current, changes, items = chosen["current"], chosen["changes"], chosen["items"]
                change = settled.get(milestone_type)
                if change:
                    dropped.append(order_mod.dropped_entry(track, milestone_type, change, items))
                    if change["new"] is None:
                        continue
                    # The left-out date was never the milestone's value
                    # under this rule, like an outranked listing date.
                    changes = history.drop_outranked(changes, [current["at"]])
                    current = change["new"]
                extended = sum(1 for entry in changes if entry["kind"] == "extended")
                seen_sources = {}
                for observation in items:
                    seen_sources[observation["source"]] = {"source": observation["source"], "url": observation["url"],
                                                           "fetched_at": observation["observed_at"]}
                milestone = {
                    "type": milestone_type, "track": track, "at": current["at"],
                    "status": current["status"] if current["at"] else "tbd",
                    "extended_count": extended, "time_assumed": current["time_assumed"],
                    "zone_assumed": current["zone_assumed"], "label": current.get("raw_type"),
                    "history": changes, "sources": sorted(seen_sources.values(), key=lambda entry: entry["source"]),
                }
                tracks.setdefault(track, []).append(milestone)
                all_milestones.append(milestone)
                for item in chosen["outranked"]:
                    outranked.append({"track": track, "type": milestone_type, "at": item["at"],
                                      "chosen": current["at"], "reason": "listing_only", "ref": item["ref"],
                                      "source": item["source"], "previous": list(item["previous"])})
        if edition_state:
            new_state[edition["id"]] = edition_state
        order = {name: index for index, name in enumerate(("abstract", "submission", "rebuttal", "notification",
                                                            "camera_ready", "registration", "other"))}
        for milestones in tracks.values():
            milestones.sort(key=lambda item: (item["at"] or "9999", order.get(item["type"], 99)))
        edition["tracks"] = tracks
        edition["milestones_dropped"] = dropped
        edition["milestones_retyped"] = retyped + folded
        edition["milestones_outranked"] = outranked
        edition["main_track"] = headline_track(tracks, track_rules, now)
        flags = compute_flags(edition, all_milestones, blocked, flag_rules.get("test_patterns", []))
        cleared = set(edition["fix"].get("clear_flags") or [])
        edition["flags"] = [flag for flag in flags if flag not in cleared]

    series_list = []
    for series_id, members in sorted(by_series.items()):
        newest = members[-1]
        series_list.append({"id": series_id, "acronym_norm": newest["acronym_norm"], "name": newest["name"],
                            "acronym": newest["acronym"],
                            "names": list(dict.fromkeys(member["name"] for member in reversed(members) if member["name"]))})
    ranks = ranking.rank_series(series_list, tables, ranking_sources, overrides["series"])
    latest_sources = [source for source in ranking_sources if source.get("latest")]
    newest_icore = next((source["id"] for source in latest_sources if source["id"] in tables), None)
    joined = eligible = 0
    for edition in editions:
        per_table = ranks.get(edition["series_id"], {})
        edition["rank_latest"] = ranking.latest_rank(per_table, ranking_sources)
        edition["ranks"] = per_table
        # Only series that ICORE lists count: a row with the acronym whose
        # title names another event (settle.listed_in) does not list it.
        if (newest_icore and ranking.in_table(edition["acronym_norm"], tables[newest_icore])
                and settle.listed_in(per_table.get(newest_icore, {}))):
            eligible += 1
            if per_table.get(newest_icore, {}).get("match") in ("exact_acronym", "fuzzy_title", "override"):
                joined += 1

    # Topics come after the ranking join: the Field of Research codes of the
    # matched ranking row are the first automatic signal (section 4.4).
    # Editions left without a topic from a strong signal are done again once
    # every edition has its strong topics, so that they can take the topics
    # of another edition of the series or of the conference they are held at.
    topic_inputs = {}
    strong_topics = {}
    for series_id, members in by_series.items():
        codes = ranking_codes(ranks.get(series_id, {}), tables, ranking_sources, members[-1]["acronym_norm"])
        previous_topics = None
        for edition in members:
            cluster = edition["cluster"]
            labels = sorted({label for candidate in cluster for label in candidate["topics_raw"]})
            listed = sorted({tag for candidate in cluster for tag in candidate.get("listed_raw") or []})
            about = " ; ".join(dict.fromkeys(candidate["about_raw"] for candidate in cluster
                                             if candidate.get("about_raw")))
            topic_inputs[edition["id"]] = (labels, about, listed, previous_topics, codes)
            result = assign_topics(edition["name"], labels, taxonomy, previous_topics, edition["fix"].get("topics"),
                                   codes["codes"] if codes else None, about, listed)
            set_topics(edition, result, codes)
            if result["value"] and not result["fallback"]:
                previous_topics = result["value"]
                strong_topics[edition["id"]] = result["value"]
    by_id = {edition["id"]: edition for edition in editions}
    weak = [edition for edition in editions if edition["id"] not in strong_topics]
    weak.sort(key=lambda edition: (edition["parent_id"] is not None, edition["id"]))
    for edition in weak:
        labels, about, listed, previous_topics, codes = topic_inputs[edition["id"]]
        others = [other for other in by_series[edition["series_id"]] if other["id"] in strong_topics]
        others.sort(key=lambda other: (abs((other["year"] or 0) - (edition["year"] or 0)), -(other["year"] or 0)))
        related = strong_topics[others[0]["id"]] if others else None
        parent = by_id.get(edition["parent_id"]) if edition["parent_id"] != edition["id"] else None
        parent_topics = parent["topics"]["value"] if parent else None
        result = assign_topics(edition["name"], labels, taxonomy, previous_topics, edition["fix"].get("topics"),
                               codes["codes"] if codes else None, about, listed, related, parent_topics)
        set_topics(edition, result, codes)

    for series in series_list:
        unsure = [(table_id, result) for table_id, result in ranks.get(series["id"], {}).items()
                  if result["match"] == "ambiguous"]
        if not unsure:
            continue
        lines = [f"- series: {series['id']}", "  ranking:"]
        suggestions = []
        for table_id, result in unsure:
            if result["candidates"]:
                best = result["candidates"][0]
                lines.append(f"    {table_id}: {{acronym: {json.dumps(best['acronym'])}, title: {json.dumps(best['title'])}}}")
                for other in result["candidates"][1:]:
                    lines.append(f"    # or {{acronym: {json.dumps(other['acronym'])}, title: {json.dumps(other['title'])}}}")
                lines.append("    # or: none")
            else:
                lines.append(f"    {table_id}: none")
            suggestions.append({"ranking_source": table_id, "candidates": result["candidates"]})
        tables_text = ", ".join(table_id for table_id, _ in unsure)
        reason = unsure[0][1].get("reason", "ambiguous")
        queue.append(review.item(
            "rank_ambiguous", series["id"],
            f"{series['acronym']} ({series['id']}) in {tables_text}: {reason}",
            "\n".join(lines), series_id=series["id"], ranking_sources=[table_id for table_id, _ in unsure],
            suggestions=suggestions))

    no_place = 0
    dates_noise = 0
    for edition in editions:
        if edition["country"]["status"] == "unknown" and not edition["location"]:
            # No record names a place: nothing for a person to look up.
            no_place += 1
        elif edition["country"]["status"] != "resolved":
            options = ", ".join(edition["country_candidates"]) or "?"
            queue.append(review.item(
                f"country_{edition['country']['status']}", edition["id"],
                f"{edition['id']}: country {edition['country']['status']} for \"{edition['location'] or ''}\" ({edition['country_reason']})",
                f"- edition: {edition['id']}\n  country:   # {options}\n  city: {edition['city'] or ''}",
                edition_id=edition["id"], refs=edition["refs"], location=edition["location"],
                suggestions=edition["country_candidates"]))
        if edition["topics"]["status"] != "resolved":
            queue.append(review.item(
                "topics_unknown", edition["id"],
                f"{edition['id']}: no topic for \"{edition['name'] or ''}\"",
                f"- edition: {edition['id']}\n  topics: []   # ids from data/taxonomy/topics.yaml",
                edition_id=edition["id"], refs=edition["refs"], name=edition["name"],
                unmapped=edition["topics_unmapped"]))
        if edition["event_dates_dropped"] and date_noise.only_noise(edition["dates_provenance"]["rejected"]):
            # Only a submission window or a placeholder date: no event date to look up.
            dates_noise += 1
        elif edition["event_dates_dropped"]:
            rejected = edition["dates_provenance"]["rejected"]
            readings = "; ".join(f"{entry['ref']} {entry['start']}..{entry['end']} ({entry['reason']})" for entry in rejected)
            queue.append(review.item(
                "event_dates_dropped", edition["id"],
                f"{edition['id']}: no plausible event dates for {edition['year']} ({readings})",
                f"- edition: {edition['id']}\n  start:   # YYYY-MM-DD\n  end: ",
                edition_id=edition["id"], refs=edition["refs"], rejected=rejected))
        placeholders = [entry for entry in edition["milestones_dropped"] if entry["reason"] == "placeholder"]
        if placeholders:
            readings = "; ".join(f"{entry['track']} {entry['type']} {entry['at']} ({', '.join(entry['refs'])})"
                                 for entry in placeholders)
            queue.append(review.item(
                "milestone_dropped", edition["id"],
                f"{edition['id']}: placeholder milestone dates dropped ({readings})",
                "# nothing to override: the source shows a far-future placeholder date;\n"
                "# the milestone comes back once the source gives a real date",
                edition_id=edition["id"], refs=edition["refs"], dropped=placeholders))
        if edition["publisher"]["status"] == "ambiguous":
            queue.append(review.item(
                "publisher_ambiguous", edition["id"],
                f"{edition['id']}: several publishers named in \"{edition['name'] or ''}\"",
                f"- edition: {edition['id']}\n  publisher: {edition['publisher']['value']}",
                edition_id=edition["id"], refs=edition["refs"]))

    unmapped_labels = {}
    for edition in editions:
        for label in edition["topics_unmapped"]:
            unmapped_labels.setdefault(label, []).append(edition["id"])
    for label, ids in sorted(unmapped_labels.items()):
        queue.append(review.item(
            "source_topic_unmapped", label,
            f"Source topic \"{label}\" has no mapping ({len(ids)} editions)",
            f"# data/taxonomy/source_topic_map.yaml\n{json.dumps(label)}: []",
            label=label, editions=ids[:20]))

    for message in overrides["errors"]:
        queue.append(review.item("override_error", message, f"Override not understood: {message}",
                                 "# fix the entry in data/overrides/", message=message))
    for message in raw_problems:
        queue.append(review.item("raw_line_error", message, f"Raw line not readable: {message}",
                                 "# fix the source adapter", message=message))

    queue.sort(key=lambda entry: (entry["kind"], entry["summary"]))
    review.mark_new(queue, data / "review" / "queue.json")

    topic_by_id = {topic["id"]: topic for topic in topic_list}
    index_entries = []
    details = {}
    proceedings_by_series = {}
    for edition in editions:
        url = pick(edition["cluster"], "proceedings")
        if isinstance(url, str) and url:
            proceedings_by_series.setdefault(edition["series_id"], []).append({"year": edition["year"], "url": url})
        elif isinstance(url, list):
            for entry in url:
                if isinstance(entry, dict) and entry.get("url"):
                    proceedings_by_series.setdefault(edition["series_id"], []).append(
                        {"year": entry.get("year") or edition["year"], "url": entry["url"]})
    for edition in sorted(editions, key=lambda item: item["id"]):
        main = edition["tracks"].get(edition["main_track"], []) if edition["main_track"] else []
        index_milestones = []
        for milestone in main:
            entry = {"type": milestone["type"], "track": milestone["track"], "at": milestone["at"],
                     "status": milestone["status"], "extended_count": milestone["extended_count"]}
            if milestone["time_assumed"]:
                entry["time_assumed"] = True
            index_milestones.append(entry)
        index_entry = {
            "id": edition["id"], "series_id": edition["series_id"], "acronym": edition["acronym"],
            "year": edition["year"], "name": edition["name"], "kind": edition["kind"]["value"],
            "parent_id": edition["parent_id"], "country": edition["country"], "city": edition["city"],
            "start": edition["start"], "end": edition["end"], "publisher": edition["publisher"]["value"],
            "topics": edition["topics"], "rank_latest": edition["rank_latest"],
            "milestones": index_milestones, "homepage": edition["homepage"], "flags": edition["flags"],
        }
        if edition["venues"]:
            index_entry["venues"] = edition["venues"]
        index_entries.append(index_entry)
        sources = {}
        for candidate in edition["cluster"]:
            current = sources.get(candidate["ref"])
            if current is None or candidate["fetched_at"] > current["fetched_at"]:
                sources[candidate["ref"]] = {"ref": candidate["ref"], "source": candidate["source"],
                                             "source_id": candidate["source_id"], "url": candidate["source_url"],
                                             "fetched_at": candidate["fetched_at"]}
        open_items = [entry["id"] for entry in queue if entry.get("edition_id") == edition["id"]
                      or entry.get("series_id") == edition["series_id"]
                      or set(entry.get("refs") or []) & set(edition["refs"])]
        detail = dict(index_entry)
        detail.update({
            "schema_version": SCHEMA_VERSION,
            "kind": edition["kind"],
            "publisher": edition["publisher"],
            "location_raw": edition["location"],
            "tracks": [{"id": track, "milestones": [
                {key: value for key, value in milestone.items() if key != "track"} for milestone in milestones]}
                for track, milestones in sorted(edition["tracks"].items(),
                                                key=lambda item: (item[0] != "main", natural_key(item[0])))],
            "rankings": {table: {"rank": result["rank"], "match": result["match"], "title": result["title"]}
                         for table, result in edition["ranks"].items()},
            "sources": sorted(sources.values(), key=lambda entry: entry["ref"]),
            "proceedings": sorted([entry for entry in proceedings_by_series.get(edition["series_id"], [])
                                   if entry["year"] < edition["year"]], key=lambda entry: -entry["year"]),
            "provenance": {
                "country": {"reason": edition.get("country_reason"), "candidates": edition.get("country_candidates"),
                            "corrected_city": edition.get("corrected_city")},
                "topics": {"reason": edition["topics_reason"], "unmapped_source_topics": edition["topics_unmapped"],
                           "field_of_research": edition["topics_for"]},
                "dates": edition["dates_provenance"],
                "milestones_dropped": edition["milestones_dropped"],
                "milestones_retyped": edition["milestones_retyped"],
                "milestones_outranked": edition["milestones_outranked"],
            },
            "review": open_items,
            "topic_labels": {topic: topic_by_id[topic]["en"] for topic in edition["topics"]["value"] if topic in topic_by_id},
        })
        # Raw acronym and name of each record that carried indexing tags
        # ("ICTC--SCI"), which the edition shows without them.
        tags_removed = {candidate["ref"]: {"ref": candidate["ref"], **candidate["index_tags_removed"]}
                        for candidate in edition["cluster"] if candidate.get("index_tags_removed")}
        if tags_removed:
            detail["provenance"]["index_tags_removed"] = [tags_removed[ref] for ref in sorted(tags_removed)]
        joined_tracks = tracks_of(edition["cluster"])
        if joined_tracks:
            detail["provenance"]["tracks_of"] = joined_tracks
        details[edition["id"]] = detail

    rankings_out = {
        "schema_version": SCHEMA_VERSION, "generated_at": generated_at,
        "sources": [{"id": source["id"], "family": source.get("family"), "year": source.get("year"),
                     "label": source.get("label", source["id"]), "latest": bool(source.get("latest")),
                     "loaded": source["id"] in tables} for source in ranking_sources],
        "series": {series["id"]: {"acronym": series["acronym"], "name": series["name"],
                                  "ranks": {table: {"rank": result["rank"], "match": result["match"]}
                                            for table, result in ranks.get(series["id"], {}).items()}}
                   for series in series_list},
    }
    topics_out = {"schema_version": SCHEMA_VERSION, "generated_at": generated_at,
                  "topics": [{"id": topic["id"], "en": topic["en"], "vi": topic.get("vi")} for topic in topic_list]}
    index_out = {"schema_version": SCHEMA_VERSION, "generated_at": generated_at, "demo": False,
                 "editions": index_entries}
    # The site's "Updated" date: the last run's when the published content is
    # the same as before, so a run with nothing new leaves the date alone.
    index_out["data_updated_at"] = stamps.data_updated_at(
        data / "public", stamps.published_hash(index_out, rankings_out, topics_out, details), generated_at)

    published_refs = {ref for edition in editions for ref in edition["refs"]}
    queued_refs = set(unparsed_refs)
    all_refs = {candidate["ref"] for candidate in candidates}
    flagged = sorted(edition["id"] for edition in editions if edition["flags"])
    coverage = {
        "generated_at": generated_at, "raw_records": len(raw_records), "raw_refs": len(all_refs),
        "published_refs": len(published_refs), "queued_refs": len(queued_refs), "flagged_editions": len(flagged),
        "missing": sorted(all_refs - published_refs - queued_refs),
    }
    new_duplicates = sum(1 for entry in queue if entry["kind"] == "possible_duplicate" and entry["new"])
    metrics = review.quality_metrics(index_entries, joined, eligible, new_duplicates)
    counts = {
        "Raw records read": len(raw_records), "Distinct source records": len(all_refs),
        "Editions published": len(index_entries), "Editions with flags": len(flagged),
        "Records not parsed (in queue)": len(queued_refs),
        "Editions with no place in any source (not queued)": no_place,
        "Editions whose sources give only a submission window or placeholder as event dates (not queued)": dates_noise,
        "Review queue entries": len(queue),
        "New review entries": sum(1 for entry in queue if entry["new"]),
        "City table": cities.source, "Ranking tables loaded": ", ".join(sorted(tables)) or "none",
    }
    quality_md = review.quality_markdown(metrics, counts, generated_at)
    queue_out = {"generated_at": generated_at, "items": queue}
    issue_md = review.issue_markdown(queue, metrics, generated_at)

    # Every series seen so far, this run's added to the last list, for the
    # next fetch of official pages to look for new editions from.
    known_series = series_state.update(series_state.load(data / "state" / "series.json"), details.values(),
                                       str(generated_at)[:10])

    if write:
        public = data / "public"
        editions_dir = public / "editions"
        if editions_dir.exists():
            shutil.rmtree(editions_dir)
        editions_dir.mkdir(parents=True)
        write_json(public / "index.json", index_out, compact=True)
        write_json(public / "rankings.json", rankings_out, compact=True)
        write_json(public / "topics.json", topics_out)
        for edition_id, detail in details.items():
            write_json(editions_dir / f"{edition_id}.json", detail, compact=True)
        review_dir = data / "review"
        review_dir.mkdir(parents=True, exist_ok=True)
        write_json(review_dir / "queue.json", queue_out)
        write_json(review_dir / "coverage.json", coverage)
        (review_dir / "quality.md").write_text(quality_md, encoding="utf-8")
        (review_dir / "issue.md").write_text(issue_md, encoding="utf-8")
        write_json(data / "state" / "history.json", new_state)
        series_state.write(data / "state" / "series.json", known_series)

    return {"index": index_out, "editions": details, "rankings": rankings_out, "topics": topics_out,
            "queue": queue_out, "quality": quality_md, "metrics": metrics, "coverage": coverage,
            "issue": issue_md, "state": new_state, "series": known_series}


def write_json(path, value, compact=False):
    """Write JSON with sorted keys so diffs stay small.

    Parameters
    ----------
    path
        Target path, parent folders are created.
    value
        JSON-serializable value.
    compact
        Write without spaces, for files the website downloads.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if compact:
        text = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    else:
        text = json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2)
    path.write_text(text + "\n", encoding="utf-8")

