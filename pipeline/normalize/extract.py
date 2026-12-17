"""Turn raw source records into candidate records with common field names.

Each source writes its own field names (section 4.1). This module reads the
usual names for every field, so a new source works as long as it uses one of
them, and only needs code here when its records are unusual.
"""

import re

from . import dates
from .text import find_year, host_of, is_news_line, names_other_year, normalize_acronym, site_of, strip_index_tags

MILESTONE_TYPES = (
    "abstract", "submission", "notification", "rebuttal", "camera_ready",
    "registration", "conference", "other",
)

# Field names that carry a single deadline, mapped to a milestone type.
DEADLINE_KEYS = {
    "abstract_deadline": "abstract", "abstract": "abstract",
    "abstract_registration": "abstract", "submission_deadline": "submission",
    "paper_deadline": "submission", "deadline": "submission", "submission": "submission",
    "notification": "notification", "notification_date": "notification",
    "notification_due": "notification", "acceptance_notification": "notification",
    "rebuttal": "rebuttal", "rebuttal_period": "rebuttal",
    "camera_ready": "camera_ready", "camera_ready_deadline": "camera_ready",
    "final_version": "camera_ready", "final_version_due": "camera_ready",
    "registration_deadline": "registration", "author_registration": "registration",
}

# Words in a milestone label that tell its type.
TYPE_WORDS = (
    # Supplementary material and withdrawal deadlines are not the paper's.
    ("other", ("supplement", "withdraw")),
    ("camera_ready", ("camera", "final version", "final paper", "final manuscript")),
    ("notification", ("notification", "acceptance", "decision")),
    ("rebuttal", ("rebuttal", "author response")),
    ("abstract", ("abstract",)),
    ("registration", ("registration deadline", "author registration", "early registration", "registration")),
    ("submission", ("submission", "paper due", "full paper", "deadline", "paper")),
)

# Words in a source's own label that mark a date as a side item when the
# same record gives another date of the same type and track: proposals for
# tutorials and workshops, supplementary material, or the start of a period
# whose end is the deadline.
SIDE_LABEL_RE = re.compile(
    r"\b(supplement\w*|withdraw\w*|proposals?|tutorials?|workshops?|start|starts|begin|begins|opens?)\b", re.I)
EXTENDED_LABEL_RE = re.compile(r"\b(extended|postponed|new deadline)\b", re.I)

# A commitment deadline (the date by which authors of a paper reviewed in ACL
# Rolling Review commit it to a conference) is not the paper deadline, though
# aggregators list it as a deadline beside, or in place of, the ARR
# submission date. Dates whose label names one are typed ``other``.
COMMITMENT_RE = re.compile(r"\bcommitment\b", re.I)
COMMITMENT_TYPES = ("abstract", "submission", "other")

TITLE_ACRONYM_RE = re.compile(
    r"^\s*(?P<acr>[A-Za-z][A-Za-z0-9&+\-*/@.]{1,24}(?:[\s-]?(?:19|20)\d\d|['’]\d\d)?)\s*[:\-–]\s*(?P<name>.+)$"
)
PAREN_ACRONYM_RE = re.compile(r"\((?P<acr>[A-Za-z][A-Za-z0-9&+\-*/@. ]{1,24}?)(?:\s*['’]?\d{2,4})?\)\s*$")


def first(raw, *keys):
    """First non-empty value among several keys of a dict.

    Parameters
    ----------
    raw
        Raw record.
    *keys
        Keys to try in order.

    Returns
    -------
    The value, or ``None`` when every key is missing or empty.
    """
    for key in keys:
        value = raw.get(key)
        if value not in (None, "", [], {}):
            return value
    return None


def about_text(raw):
    """Free text a record gives about the event besides its name.

    The fields differ by source: a ``description`` field or one kept in the
    source's original record (EDAS writes one sentence), or the ``subtitle``
    of an OpenReview venue group. Web addresses are dropped, so that a word
    in a link is not read as a topic.

    Parameters
    ----------
    raw
        Raw record.

    Returns
    -------
    The text, or ``None``.
    """
    original = raw.get("original") if isinstance(raw.get("original"), dict) else {}
    group = original.get("group") if isinstance(original.get("group"), dict) else {}
    content = group.get("content") if isinstance(group.get("content"), dict) else {}
    parts = []
    for value in (first(raw, "description", "abstract", "cfp_text"), original.get("description"),
                  content.get("subtitle")):
        if isinstance(value, dict):
            value = value.get("value")
        if isinstance(value, str) and value.strip() and value not in parts:
            parts.append(value)
    text = re.sub(r"\S*(?:https?://|www\.)\S*", " ", " ".join(parts))
    text = re.sub(r"\s+", " ", text).strip()
    return text or None


def listing_tags(raw):
    """Category tags of the source listings a record was found in.

    WikiCFP keeps them as ``extra.listed_in`` (``category:security``,
    ``rss:5g``) when only the listing row was read, so the record has no
    topics of its own.

    Parameters
    ----------
    raw
        Raw record.

    Returns
    -------
    Tag names without the listing prefix, in order and without repeats.
    """
    extra = raw.get("extra") if isinstance(raw.get("extra"), dict) else {}
    tags = []
    for item in extra.get("listed_in") or []:
        tag = str(item).split(":", 1)[-1].strip()
        if tag and tag.lower() != "all" and tag not in tags:
            tags.append(tag)
    return tags


def classify_milestone(label):
    """Milestone type for a free-text label such as ``Paper submission``.

    Parameters
    ----------
    label
        Label written by the source.

    Returns
    -------
    One of :data:`MILESTONE_TYPES`. Unknown labels give ``other``.
    """
    text = (label or "").strip().lower().replace("-", " ").replace("_", " ")
    if text in MILESTONE_TYPES:
        return text
    if text.replace(" ", "_") in MILESTONE_TYPES:
        return text.replace(" ", "_")
    for milestone_type, words in TYPE_WORDS:
        if any(word in text for word in words):
            return milestone_type
    return "other"


def split_title(title):
    """Split a listing title into acronym and full name.

    Parameters
    ----------
    title
        Title such as ``ICASSP 2027: IEEE International Conference on ...`` or
        ``International Conference on ... (ICCA 2026)``.

    Returns
    -------
    A tuple ``(acronym, name)``. Either part can be ``None``.
    """
    if not title:
        return None, None
    # "... (ICTC 2027)--SCI": the indexing tag hides the acronym in brackets.
    title = strip_index_tags(re.sub(r"\s+", " ", str(title)).strip(), "name")
    match = TITLE_ACRONYM_RE.match(title)
    if match:
        acronym = match.group("acr").strip()
        if len(acronym.split()) <= 2 and not acronym.lower().startswith(("the ", "call ")):
            return acronym, match.group("name").strip()
    match = PAREN_ACRONYM_RE.search(title)
    if match:
        acronym = match.group("acr").strip()
        name = title[: match.start()].strip(" -:")
        return acronym, name
    return None, title


def record_track(raw, source, source_id):
    """Track of a larger event that a record describes, or ``"main"``.

    A record may give it in a ``track`` field. OpenReview records name it in
    their venue id: ``AIRES/2027/Poster_Track``,
    ``aclweb.org/ACL/2027/SRW_Direct_Submission`` and
    ``MICCAI.org/2026/Challenge/SynthOCT`` are tracks of AIRES, ACL and MICCAI
    listed under the host's acronym, while ``ICLR.cc/2027/Conference`` and
    ``AAAI.org/2027/Workshop/SAFE`` are events of their own.

    Parameters
    ----------
    raw
        Raw record.
    source
        Source name.
    source_id
        Record id inside the source.

    Returns
    -------
    The track name, ``"main"`` for the event itself.
    """
    track = first(raw, "track")
    if track:
        return str(track).strip() or "main"
    if source == "openreview":
        from pipeline.adapters.openreview import parse_venue_id

        venue_id = (raw.get("extra") or {}).get("venue_id") or source_id
        return parse_venue_id(venue_id)["track"] or "main"
    return "main"


def track_of(raw):
    """Parent event and track name of a record that is a track of another venue.

    The OpenReview adapter writes ``extra.track_of``, the venue id of the
    event (``thecvf.com/WACV/2027/Workshop/CVPath-Vision4Neuro``), on the
    record of a venue named after it with a suffix
    (``.../CVPath-Vision4Neuro-Short-Papers-And-Abstracts``) when the event's
    own record was not read in the same run. The track name is the suffix in
    lower-case words, as the adapter names it.

    Parameters
    ----------
    raw
        Raw record.

    Returns
    -------
    A tuple ``(parent, track)``: the parent's venue id, or ``None`` when the
    record is not a track of another venue, and the track name, or ``None``
    when the record's own venue id does not extend the parent's.
    """
    extra = raw.get("extra") if isinstance(raw.get("extra"), dict) else {}
    parent = extra.get("track_of")
    if not isinstance(parent, str) or not parent.strip():
        return None, None
    parent = parent.strip()
    venue_id = str(extra.get("venue_id") or raw.get("source_id") or "")
    track = None
    if venue_id.startswith(parent) and len(venue_id) > len(parent):
        track = re.sub(r"[\s_-]+", " ", venue_id[len(parent):]).strip().lower() or None
    return parent, track


def read_milestones(raw, official):
    """Collect deadlines from a raw record, one per track and type.

    Parameters
    ----------
    raw
        Raw record, as for :func:`read_all_milestones`.
    official
        Whether the source is official.

    Returns
    -------
    The output of :func:`read_all_milestones` passed through
    :func:`one_per_type`.
    """
    return one_per_type(read_all_milestones(raw, official))


def is_commitment(wording, milestone_type):
    """Whether a source's label names a commitment deadline.

    Parameters
    ----------
    wording
        The source's own label.
    milestone_type
        Type read from the source.

    Returns
    -------
    ``True`` for a deadline-like type (:data:`COMMITMENT_TYPES`) whose label
    names a commitment. A notification for committed papers stays a
    notification.
    """
    return milestone_type in COMMITMENT_TYPES and bool(COMMITMENT_RE.search(str(wording or "")))


def read_all_milestones(raw, official):
    """Collect every deadline of a raw record.

    Parameters
    ----------
    raw
        Raw record. Deadlines can be a ``milestones`` or ``deadlines`` list of
        dicts, a dict from label to date, or separate fields such as
        ``submission_deadline``.
    official
        Whether the source is the event's own page or submission system, which
        makes its dates ``confirmed``. Otherwise they are ``tentative``.

    Returns
    -------
    A list of milestone dicts with ``type``, ``raw_type``, ``track``, ``at``,
    ``time_assumed``, ``zone_assumed``, ``status``, ``previous``,
    ``wording`` (the source's own label) and ``commitment``. A date whose
    label names a commitment deadline (:func:`is_commitment`) is typed
    ``other`` with that label as its ``raw_type``, whatever type the source
    gave it, and has ``commitment`` set.
    """
    default_status = "confirmed" if official else "tentative"
    zone = first(raw, "timezone", "time_zone", "tz")
    items = []
    listed = first(raw, "milestones", "deadlines", "important_dates", "dates")
    if isinstance(listed, dict):
        listed = [{"label": key, "date": value} for key, value in listed.items()]
    if isinstance(listed, list):
        for entry in listed:
            if not isinstance(entry, dict):
                continue
            label = first(entry, "type", "label", "name", "what") or ""
            if is_news_line(first(entry, "label", "name", "what")):
                # "Call for Papers has been updated": when a page changed.
                continue
            items.append({
                "label": label,
                "wording": first(entry, "label", "name", "what") or label,
                "value": first(entry, "at", "date", "deadline", "when", "value"),
                "track": first(entry, "track") or "main",
                "status": entry.get("status"),
                "zone": first(entry, "timezone", "tz") or zone,
                "previous": entry.get("previous") or entry.get("extended_from"),
            })
    for key, milestone_type in DEADLINE_KEYS.items():
        if key in raw and raw[key] not in (None, "") and not isinstance(raw[key], (list, dict)):
            items.append({"label": milestone_type, "wording": key, "value": raw[key], "track": "main",
                          "status": None, "zone": zone, "previous": raw.get(key + "_previous")})
    milestones = []
    seen = set()
    for item in items:
        raw_type = str(item["label"])
        milestone_type = classify_milestone(raw_type)
        if milestone_type == "conference":
            continue
        commitment = is_commitment(item["wording"], milestone_type) or is_commitment(raw_type, milestone_type)
        if commitment:
            milestone_type = "other"
            raw_type = str(item["wording"]) if COMMITMENT_RE.search(str(item["wording"])) else raw_type
        status = item["status"] if item["status"] in ("confirmed", "tentative", "predicted", "tbd") else default_status
        parsed = dates.parse_deadline(item["value"], item["zone"]) if item["value"] else None
        if parsed is None:
            if str(item["value"] or "").strip().lower() in ("tbd", "tba", ""):
                status = "tbd"
            else:
                continue
        previous = item["previous"]
        if previous and not isinstance(previous, list):
            previous = [previous]
        previous_parsed = []
        for old in previous or []:
            old_parsed = dates.parse_deadline(old, item["zone"])
            if old_parsed:
                previous_parsed.append(old_parsed["at"])
        track = str(item["track"]).strip().lower() or "main"
        key = (track, milestone_type, parsed["at"] if parsed else None)
        if key in seen:
            continue
        seen.add(key)
        milestones.append({
            "type": milestone_type,
            "raw_type": raw_type,
            "track": track,
            "at": parsed["at"] if parsed else None,
            "time_assumed": bool(parsed and parsed["time_assumed"]),
            "zone_assumed": bool(parsed and parsed["zone_assumed"]),
            "status": status,
            "previous": previous_parsed,
            "wording": str(item["wording"]),
            "commitment": commitment,
        })
    return milestones


def one_per_type(milestones):
    """Keep one date per track and type of a single record.

    A record can list several dates of one type for one track: a paper
    deadline beside a supplementary-material, withdrawal or workshop-proposal
    deadline, the start and end of a rebuttal period, or the rounds of a
    venue that the source did not split into tracks. They are alternatives
    read at the same time, not changes, so passing them all on would make
    the history read them as extensions and keep whichever came last. The
    date kept is, in order of preference: one whose label says it was
    extended, one whose label does not mark a side item
    (:data:`SIDE_LABEL_RE`), one whose label itself reads as that type
    (Eurographics' "Camera-ready version due" over a "Revised version
    deadline" the source also typed as camera-ready), then the earliest.

    Parameters
    ----------
    milestones
        Milestone dicts of one record, in source order, with ``wording``
        (the source's own label).

    Returns
    -------
    The milestones in source order, one per ``(track, type)`` with a date,
    without ``wording`` and ``commitment``, each with ``alternatives``: the
    other dates the record gave for that track and type, so later steps know
    the record was not clear about it. Undated (``tbd``) entries are kept
    only when the record gives no date of that type.
    """
    best = {}
    for index, milestone in enumerate(milestones):
        key = (milestone["track"], milestone["type"])
        wording = milestone["wording"]
        moment = dates.to_utc(milestone["at"])
        rank = (milestone["at"] is None, not EXTENDED_LABEL_RE.search(wording), bool(SIDE_LABEL_RE.search(wording)),
                classify_milestone(wording) != milestone["type"],
                moment.isoformat() if moment else str(milestone["at"] or ""), index)
        if key not in best or rank < best[key][0]:
            best[key] = (rank, index)
    others = {}
    for milestone in milestones:
        if milestone["at"]:
            others.setdefault((milestone["track"], milestone["type"]), []).append(milestone["at"])
    kept = []
    for index, milestone in enumerate(milestones):
        if index not in {index for _, index in best.values()}:
            continue
        entry = {name: value for name, value in milestone.items() if name not in ("wording", "commitment")}
        key = (milestone["track"], milestone["type"])
        entry["alternatives"] = sorted({at for at in others.get(key, []) if at != milestone["at"]})
        kept.append(entry)
    return kept


def extract(raw, source_info):
    """Build a candidate record from one raw record.

    Parameters
    ----------
    raw
        Raw record with ``source``, ``source_id``, ``fetched_at`` and the
        source's own fields.
    source_info
        Entry for this source from ``data/taxonomy/sources.yaml``.

    Returns
    -------
    A candidate dict. ``acronym`` or ``year`` is ``None`` when the record does
    not say, and the record then goes to the review queue as unparsed.
    ``commitment_dates`` lists every date the record labels as a commitment
    deadline, also those that :func:`one_per_type` keeps only as
    alternatives. ``listing_only`` is true when the adapter built the
    record from a listing row alone (``extra.partial``, as WikiCFP and
    EasyChair do for an event page they did not read), whose dates are the
    least sure reading (see :func:`pipeline.normalize.history.confidence`).
    ``acronym`` and ``name`` are read without the indexing tags of
    :func:`~pipeline.normalize.text.strip_index_tags`; ``index_tags_removed``
    holds the raw value of each field that had some.

    A homepage whose address names another year (``pimrc2026.ieee-pimrc.org``
    for PIMRC 2027) is the site of another edition and is left out.
    ``other_year_page`` is true for a record of the official pages adapter
    read from such a page: nothing in it belongs to this edition, and the
    build leaves it out. Other sources keep their record, as their dates do
    not come from that page.
    """
    source = str(raw.get("source") or "unknown")
    source_id = str(raw.get("source_id") or "")
    title = first(raw, "title", "event_title", "summary")
    acronym = first(raw, "acronym", "short_name", "abbreviation", "abbr")
    name = first(raw, "name", "full_name", "long_name", "fullname")
    title_acronym, title_name = split_title(title)
    if not acronym:
        acronym = title_acronym
    if not name:
        name = title_name if title_acronym else (title_name or title)
    if name and acronym:
        name = re.sub(r"^\s*" + re.escape(str(acronym)) + r"\s*[:\-–]\s*", "", str(name)).strip()
    # Indexing tags some organisers append ("ICTC--SCI", "... (ICTC 2027)--SCI")
    # name no other event; the raw record keeps them, and so does
    # ``index_tags_removed`` for the edition's provenance.
    raw_acronym, raw_name = acronym, name
    acronym = strip_index_tags(acronym, "acronym")
    name = strip_index_tags(name, "name", keep=acronym if isinstance(acronym, str) else None)
    index_tags_removed = {field: value for field, value, cleaned in (("acronym", raw_acronym, acronym),
                                                                     ("name", raw_name, name))
                          if value != cleaned}
    start_raw = first(raw, "start", "start_date", "begin", "from")
    end_raw = first(raw, "end", "end_date", "to", "until")
    field_start = dates.parse_date(start_raw) if start_raw else None
    field_end = dates.parse_date(end_raw) if end_raw else None
    when = first(raw, "when", "event_dates", "conference_dates", "date_range")
    text_start, text_end = dates.parse_range(when) if when else (None, None)
    start = field_start or text_start
    end = field_end or text_end
    if start and end is None:
        end = start
    if end and start is None:
        start = end
    # Every reading of the event dates this record offers, best first: the
    # separate date fields, then the free-text range. The normalizer checks
    # each against the edition year and ranks the plausible ones
    # (event_dates.py), so a source whose fields carry a wrong year can
    # still be used through its text.
    date_options = []
    for origin, option_start, option_end in (("fields", field_start, field_end), ("text", text_start, text_end)):
        # A lone date (no end, or a text with one date) may be any day
        # around the event, such as the day a submission site opened.
        lone = option_start is None or option_end is None or (origin == "text" and option_start == option_end)
        option_start = option_start or option_end
        option_end = option_end or option_start
        if option_start is None:
            continue
        option = {"start": option_start.isoformat(), "end": option_end.isoformat(), "origin": origin, "lone": lone}
        same = [item for item in date_options if (item["start"], item["end"]) == (option["start"], option["end"])]
        if same:
            same[0]["lone"] = same[0]["lone"] and lone
        else:
            date_options.append(option)
    year = first(raw, "year")
    try:
        year = int(year) if year not in (None, "") else None
    except (TypeError, ValueError):
        year = None
    if year is None:
        year = find_year(acronym) or find_year(source_id if re.search(r"(19|20)\d\d", source_id) else None)
    if year is None and start:
        year = start.year
    if year is None:
        year = find_year(name)
    location = first(raw, "location", "where", "venue", "place")
    city = first(raw, "city")
    country = first(raw, "country", "country_code")
    if not location and (city or country):
        location = ", ".join(str(part) for part in (city, country) if part)
    homepage = first(raw, "homepage", "website", "web", "conference_url", "event_url")
    source_url = first(raw, "source_url", "link", "url", "cfp_url")
    # A listing page stands in for a missing homepage, except the pages of a
    # submission system or aggregator and a file in a deadline list's
    # repository on github.com: those name no event's site, and taken as one
    # they would give every edition of the list the same site.
    if not homepage and source_url and not host_of(source_url).endswith(
            ("edas.info", "easychair.org", "wikicfp.com", "openreview.net", "myhuiban.com", "github.com")):
        homepage = source_url
    official = bool(source_info.get("official", False))
    extra = raw.get("extra") if isinstance(raw.get("extra"), dict) else {}
    short = acronym or (re.sub(r"[-_ ]?(19|20)\d\d$", "", source_id) if source_id else None)
    other_year_page = source == "official" and any(names_other_year(str(url), year, short)
                                       for url in (source_url, homepage, extra.get("edition_site")) if url)
    if homepage and names_other_year(str(homepage), year, short):
        # The site of another edition, kept up or linked by a listing.
        homepage = None
    topics = first(raw, "topics", "categories", "tags", "keywords") or []
    if isinstance(topics, str):
        topics = [part.strip() for part in re.split(r"[;,|]", topics) if part.strip()]
    proceedings = first(raw, "proceedings", "proceedings_url")
    every_milestone = read_all_milestones(raw, official)
    parent_venue, own_track = track_of(raw)
    if parent_venue and own_track:
        # A date the record gives for its own call belongs to its track, never
        # to the main papers of the event it is a track of.
        for milestone in every_milestone:
            if milestone["track"] == "main":
                milestone["track"] = own_track
    return {
        "ref": f"{source}:{source_id}",
        "source": source,
        "source_id": source_id,
        "fetched_at": str(raw.get("fetched_at") or ""),
        "source_url": source_url,
        "acronym": str(acronym).strip() if acronym else None,
        "acronym_norm": normalize_acronym(acronym) if acronym else "",
        "year": year,
        "name": str(name).strip() if name else None,
        "location": str(location).strip() if location else None,
        "city_hint": str(city).strip() if city else None,
        "country_hint": str(country).strip() if country else None,
        "start": start.isoformat() if start else None,
        "end": end.isoformat() if end else None,
        "date_options": date_options,
        "homepage": str(homepage).strip() if homepage else None,
        "host": host_of(homepage),
        "site": site_of(homepage),
        "milestones": one_per_type(every_milestone),
        "commitment_dates": sorted({item["at"] for item in every_milestone if item["commitment"] and item["at"]}),
        "topics_raw": [str(topic) for topic in topics],
        "listed_raw": listing_tags(raw),
        "about_raw": about_text(raw),
        "publisher_raw": first(raw, "publisher", "sponsor"),
        "kind_raw": first(raw, "kind", "event_type", "type"),
        "track_raw": record_track(raw, source, source_id),
        "parent_raw": first(raw, "parent", "colocated_with", "co_located_with", "in_conjunction_with"),
        "track_of": parent_venue,
        "venue_id": str(extra.get("venue_id") or source_id) if source == "openreview" else None,
        "proceedings": proceedings,
        "official": official,
        "other_year_page": other_year_page,
        "listing_only": extra.get("partial") is True,
        "index_tags_removed": index_tags_removed,
        "raw": raw,
    }
