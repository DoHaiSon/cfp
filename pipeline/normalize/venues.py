"""Editions held in more than one place.

Some conferences meet in several cities at once. NeurIPS 2026 has its main
venue in Sydney and satellite sites in Atlanta and Paris. The sources say so
in three ways, and every one is read here:

- a list of places the adapter read as such (``venues`` in the raw record,
  written by the official pages adapter from the conference's own site),
  each ``{location, role, when}``;
- a location naming several places, as the curated lists write it
  (``Sydney, Australia; Atlanta, USA; Paris, France`` or
  ``Bogota, Colombia and Tianjin, China``);
- a venue sentence (``extra.venue``) such as ``International Convention
  Centre, Sydney, Australia (Main venue, Dec 6-12). Satellite events at
  Georgia World Congress Center, Atlanta, USA (Dec 9-13) and Paris, France
  (Dec 9-13).``

A part that only says the event is online or hybrid is not a venue. An edition
gets ``venues`` only when two or more different places are found; one place
stays in ``city`` and ``country`` as before.
"""

import re

from . import country as country_mod
from . import dates as date_parser
from .dedupe import display_order
from .text import fold

# Version of the official page rules whose site lists need no role
# (pipeline/adapters/official_pages.py, SITES_RULE).
SITES_RULE = 2
ROLE_WORDS = (
    ("main", re.compile(r"\b(?:main|primary|principal|central)\b", re.I)),
    ("satellite", re.compile(r"\b(?:satellite|hub|second(?:ary)?\s+(?:site|venue)|co-?host(?:ed)?\s+site)\b", re.I)),
)
MONTH = (r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?"
         r"|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.?")
WHEN_RE = re.compile(
    rf"(?:{MONTH}\s+\d{{1,2}}(?:\s*[-–—]\s*(?:{MONTH}\s+)?\d{{1,2}})?"
    rf"|\d{{1,2}}(?:\s*[-–—]\s*\d{{1,2}})?\s+{MONTH}(?:\s*[-–—]\s*\d{{1,2}}\s+{MONTH})?)"
    rf"(?:,?\s+(?:19|20)\d\d)?",
    re.I)
PAREN_RE = re.compile(r"\(([^()]*)\)")
# Words before a place that only introduce it: "Satellite events at ...",
# "held in ...", "and also in ...".
LEAD_RE = re.compile(
    r"^\s*(?:(?:and|&)\s+)?(?:also\s+)?(?:[a-z][a-z -]*?\b(?:events?|sites?|venues?|locations?|hubs?|held|hosted|"
    r"take\s+place|takes\s+place|meets?)\s+)?(?:at|in)\s+", re.I)
# Building words after a city name: "San Diego Convention Center".
BUILDING_RE = re.compile(
    r"\s+(?:international\s+)?(?:(?:convention|congress|exhibition|conference|expo)\s*(?:&|and)?\s*)+"
    r"(?:cent(?:er|re)|hall|complex)\b.*$", re.I)
# A sentence ends after a word of three letters or more, so "St. John's" and
# "Dr. Smith" stay whole.
SENTENCE_RE = re.compile(r"(?:(?<=[a-z]{3})|(?<=\)))\.\s+(?=[A-Z])")
# Words that show a part is a building, an address or a person, not a city.
NOT_CITY_RE = re.compile(
    r"\d|\b(?:univ|university|universit[éey]|college|institute|school|campus|hotel|resort|hall|hilton|marriott|hyatt|sheraton|westin|novotel|"
    r"intercontinental|radisson|sofitel|pullman|cent(?:er|re)|"
    r"building|room|street|st\.?$|road|rd|avenue|ave|blvd|jl|no|prof|dr|mr|ms|ieee|acm|conference|"
    r"symposium|workshop|venue|tba|tbd)\b", re.I)
LIST_SPLIT_RE = re.compile(r"\s*;\s*|\s+\|\s+")
JOIN_SPLIT_RE = re.compile(r"\s*(?:,\s*)?(?:\band\b|&)\s+|\s+/\s+", re.I)
# Per-venue dates written in the date text of a record:
# "December 8-10 (Sydney), December 9-11 (Atlanta and Paris), 2026".
WHEN_FOR_RE = re.compile(r"(?P<when>[^,()]+?)\s*\((?P<places>[^()]+)\)")


def _role(text):
    for role, pattern in ROLE_WORDS:
        if pattern.search(text or ""):
            return role
    return None


def _when(text):
    match = WHEN_RE.search(text or "")
    return match.group(0).strip(" ,") if match else None


def _country_part(parts, names):
    """Index of the last part that is a country name, or ``None``."""
    for index in range(len(parts) - 1, -1, -1):
        if fold(parts[index]) in names:
            return index
    return None


def _place_text(text, names):
    """Short place text ("Atlanta, GA, USA") from a venue address.

    The part right before the country, and a region part between them, are
    kept. A building name before the city is dropped.
    """
    parts = [part.strip(" .") for part in re.split(r",", text) if part.strip(" .")]
    if not parts:
        return ""
    index = _country_part(parts, names)
    if index is None:
        return ", ".join(parts[-2:]) if len(parts) > 2 else ", ".join(parts)
    parts = [BUILDING_RE.sub("", part).strip() or part for part in parts]
    keep = parts[max(0, index - 1):index + 1]
    before = parts[index - 1] if index >= 1 else ""
    # "Atlanta, GA, USA" or "Sydney, NSW, Australia": a short region code.
    if index >= 2 and (len(before) <= 3 and before.isupper()):
        keep = parts[index - 2:index + 1]
    return ", ".join(keep)


def read_piece(piece, sentence_role=None, names=None):
    """One place out of a piece of venue text.

    Parameters
    ----------
    piece
        Text such as ``Georgia World Congress Center, Atlanta, USA (Dec 9-13)``.
    sentence_role
        Role the surrounding sentence gives (``satellite`` for "Satellite
        events at ...").
    names
        Folded country names.

    Returns
    -------
    ``{location, role, when}`` or ``None`` when no place is left.
    """
    notes = " ".join(PAREN_RE.findall(piece))
    text = PAREN_RE.sub(" ", piece).strip()
    lead = LEAD_RE.match(text)
    role = _role(notes) or (_role(lead.group(0)) if lead else None) or sentence_role
    when = _when(notes)
    if lead:
        text = text[lead.end():]
    text = re.sub(r"^\s*(?:and|&)\s+", "", text).strip(" .,;&")
    if not text or country_mod.online_part(text):
        return None
    location = _place_text(text, names or {})
    if not location or country_mod.online_part(location):
        return None
    return {"location": location, "role": role, "when": when}


def _has_place(text, names):
    """Whether a piece ends with a country name after a place ("Paris, France")."""
    parts = [part.strip(" .") for part in PAREN_RE.sub(" ", text).split(",") if part.strip(" .")]
    return len(parts) >= 2 and fold(parts[-1]) in names


def split_text(text, names):
    """Places named in a location or venue text.

    Parameters
    ----------
    text
        Location or venue text.
    names
        Folded country names.

    Returns
    -------
    A list of ``{location, role, when}``, empty when the text names fewer
    than two places.
    """
    text = country_mod.clean_text(text or "").strip()
    if not text:
        return []
    pieces = []
    for sentence in SENTENCE_RE.split(text):
        lead = LEAD_RE.match(sentence)
        sentence_role = _role(lead.group(0)) if lead else None
        for part in LIST_SPLIT_RE.split(sentence):
            joined = [item for item in JOIN_SPLIT_RE.split(part) if item.strip(" .,&")]
            places = [item for item in joined if not country_mod.online_part(PAREN_RE.sub(" ", item).strip(" .,"))]
            # A join is split only when each side names its own country
            # ("Bogota, Colombia and Tianjin, China"), never in "Paris and
            # Lyon, France" or "Bosnia and Herzegovina".
            if len(places) > 1 and all(_has_place(item, names) for item in places):
                pieces.extend((item, sentence_role) for item in places)
            else:
                pieces.append((part, sentence_role))
    places = [read_piece(piece, role, names) for piece, role in pieces]
    places = [place for place in places if place]
    return places if len(places) > 1 else []


def is_city(city, code, explicit, cities, regional=False):
    """Whether a venue's city reads as a real city.

    A city the city table knows in that country always counts. Otherwise the
    place must name its country itself ("Yverdon-les-Bains, Switzerland")
    and the city must look like a name: no digits, one to four words, no
    word of a building, address or person, and not a state or region.

    Parameters
    ----------
    city
        City text.
    code
        Country code resolved for the place, or ``None``.
    explicit
        Whether the place text ends with a country name.
    regional
        Whether the place text gives a region after the city ("Fribourg,
        FR, Switzerland"), so a city named like its region still counts.
    cities
        A :class:`country.CityTable`.
    """
    if not city or not code or re.fullmatch(r"[A-Z]{2,3}", city):
        # A state or province code ("Denver, CO, USA") is not a city.
        return False
    if cities.is_city_of(city, code):
        return True
    words = city.split()
    return (explicit and 1 <= len(words) <= 4 and city[:1].isupper() and not NOT_CITY_RE.search(city)
            and not (country_mod.is_region_of(city, code) and not regional))


def share_country(places, names):
    """Give a trailing country to places written without one.

    ``Geneva, GE; Yverdon-les-Bains, VD; & Fribourg, FR, Switzerland`` names
    the country once at the end. Places with no full country name get it, and
    a short canton or state code before it is dropped.
    """
    last = places[-1]["location"].split(",")[-1].strip()
    if fold(last) not in names:
        return places
    shared = []
    for place in places:
        parts = [part.strip() for part in place["location"].split(",") if part.strip()]
        if any(fold(part) in names for part in parts):
            shared.append(place)
        elif len(parts) == 2 and parts[1].isupper() and len(parts[1]) <= 3:
            shared.append(dict(place, location=f"{parts[0]}, {last}"))
        else:
            shared.append(place)
    return shared


def when_by_place(text):
    """Dates per place from a date text such as ``December 8-10 (Sydney),
    December 9-11 (Atlanta and Paris), 2026``.

    Returns
    -------
    A dict from folded place name to date text, empty when the text gives no
    dates per place.
    """
    result = {}
    year = re.search(r"\b(?:19|20)\d\d\b", text or "")
    for match in WHEN_FOR_RE.finditer(text or ""):
        when = _when(match.group("when"))
        if not when:
            continue
        if year and not re.search(r"\b(?:19|20)\d\d\b", when):
            when = f"{when}, {year.group(0)}"
        for name in JOIN_SPLIT_RE.split(match.group("places")):
            name = name.strip(" .,")
            if name and not _role(name):
                result[fold(name)] = when
    return result


def record_venues(candidate, names):
    """Places one record names, in its own order.

    Parameters
    ----------
    candidate
        Candidate record from :func:`extract.extract`.
    names
        Folded country names.

    Returns
    -------
    A list of ``{location, role, when}``, empty when the record names fewer
    than two places.
    """
    raw = candidate.get("raw") or {}
    places = []
    listed = raw.get("venues")
    extra = raw.get("extra") if isinstance(raw.get("extra"), dict) else {}
    # The first rules that read sites from a page took the commas of one
    # address ("Seattle, Washington") for a list. A list from those pages
    # counts only when the page gave each site a role.
    if isinstance(listed, list) and not (extra.get("sites_rule") or 0) >= SITES_RULE and not any(
            isinstance(item, dict) and item.get("role") for item in listed):
        listed = None
    if isinstance(listed, list):
        for item in listed:
            if isinstance(item, dict) and item.get("location"):
                places.append({"location": str(item["location"]).strip(), "role": item.get("role"),
                               "when": item.get("when")})
            elif isinstance(item, str) and item.strip():
                places.append({"location": item.strip(), "role": None, "when": None})
    if len(places) < 2 and candidate.get("location"):
        places = split_text(candidate["location"], names)
    if len(places) < 2 and isinstance(extra.get("venue"), str):
        places = split_text(extra["venue"], names)
    if len(places) < 2:
        return []
    places = share_country(places, names)
    dated = when_by_place(raw.get("when") or "")
    if dated:
        for place in places:
            if not place.get("when"):
                city = fold(place["location"].split(",")[0])
                place["when"] = dated.get(city)
    return places


def _span(when, year):
    if not when:
        return None, None
    text = str(when)
    if year and not re.search(r"\b(?:19|20)\d\d\b", text):
        text = f"{text}, {year}"
    try:
        start, end = date_parser.parse_range(text)
    except Exception:  # noqa: BLE001 - a date text that can't be read is left out
        return None, None
    if start and end and end < start:
        return None, None
    if start and year and abs(start.year - year) > 1:
        return None, None
    return (start.isoformat() if start else None), (end.isoformat() if end else None)


def _checked(chosen, ref, homepage, cities, country_index):
    """Places of one record's list, or an empty list when one is not a city.

    An address split at its commas, a hotel name or a list of people is not
    a list of places, so the whole list is dropped and the next record's
    list is tried.
    """
    names = country_index[0]
    venues = []
    seen = set()
    for place in chosen:
        result = country_mod.resolve_country(place["location"], homepage, cities, country_index)
        city = result["city"] or place["location"].split(",")[0].strip()
        code = result["value"] if result["status"] == "resolved" else None
        if code == "ONLINE":
            continue
        parts = [part for part in place["location"].split(",") if part.strip()]
        if not is_city(city, code, _has_place(place["location"], names), cities, regional=len(parts) > 2):
            return []
        key = (fold(city), code)
        if key in seen:
            continue
        seen.add(key)
        venues.append({"city": city, "country": code, "role": place.get("role"), "when": place.get("when"),
                       "ref": ref})
    return venues if len(venues) >= 2 else []


def resolve(cluster, year, homepage, cities, country_index):
    """Venues of one edition.

    The record that comes first in display order (official first) and names
    two or more places, each of them a city, gives the list and its order. Other records fill in a
    role, dates or a country for the same city. The place marked as the main
    venue goes first.

    Parameters
    ----------
    cluster
        Candidate records of the edition.
    year
        Edition year, for date texts without one.
    homepage
        Edition homepage, passed on to the country resolver.
    cities
        A :class:`country.CityTable`.
    country_index
        Output of :func:`country.build_country_index`.

    Returns
    -------
    A list of ``{city, country, status, start, end, role, ref}``, empty when the
    edition has fewer than two places.
    """
    names = country_index[0]
    lists = []
    for candidate in display_order(cluster):
        places = record_venues(candidate, names)
        if places:
            lists.append((candidate["ref"], places))
    if not lists:
        return []
    venues = []
    for index, (ref, chosen) in enumerate(lists):
        venues = _checked(chosen, ref, homepage, cities, country_index)
        if venues:
            lists = lists[index:]
            break
    if not venues:
        return []
    for venue in venues:
        for _, others in lists[1:]:
            for other in others:
                if fold(other["location"].split(",")[0]) != fold(venue["city"]):
                    continue
                venue["role"] = venue["role"] or other.get("role")
                venue["when"] = venue["when"] or other.get("when")
                if not venue["country"]:
                    result = country_mod.resolve_country(other["location"], homepage, cities, country_index)
                    if result["status"] == "resolved" and result["value"] != "ONLINE":
                        venue["country"] = result["value"]
    if len(venues) < 2:
        return []
    venues.sort(key=lambda venue: venue["role"] != "main")
    out = []
    for venue in venues:
        start, end = _span(venue.pop("when"), year)
        item = {"city": venue["city"], "country": venue["country"]}
        if start:
            item["start"] = start
            item["end"] = end or start
        if venue["role"]:
            item["role"] = venue["role"]
        out.append(item)
    return out


def settle_place(edition, fix=None):
    """Make the edition's own place agree with its venues.

    The main venue (or, when no place is marked main, the first one) is the
    edition's ``city`` and ``country`` when the location alone left the
    country open ("Bogota, Colombia and Tianjin, China" names two) or names
    another venue than the main one. When no venue is marked main, the venue
    of the edition's own place goes first. A reviewer's override of the
    country is never changed.

    Parameters
    ----------
    edition
        Edition being built, with ``venues``, ``country`` and ``city``.
    fix
        Override entry of the edition.
    """
    venues = edition.get("venues") or []
    if not venues:
        return
    country = edition.get("country") or {}
    if "country" not in (fix or {}):
        main = venues[0]
        marked = main.get("role") == "main"
        if main.get("country") and (country.get("status") != "resolved" or (
                marked and (country.get("value") != main["country"]
                            or fold(edition.get("city") or "") != fold(main["city"])))):
            edition["country"] = {"value": main["country"], "status": "resolved", "method": "venues"}
            edition["city"] = main["city"]
            edition["country_reason"] = None
            edition["country_candidates"] = []
            return
    if venues[0].get("role") == "main":
        return
    city = fold(edition.get("city") or "")
    code = country.get("value")
    for index, venue in enumerate(venues):
        if (city and fold(venue["city"]) == city) or (not city and code and venue.get("country") == code):
            if index:
                venues.insert(0, venues.pop(index))
            break
