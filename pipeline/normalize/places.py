"""Choose the place of an edition from every record that names one.

:func:`country.resolve_country` reads one location text. An edition has
several records, and the first one with a location is not always right:

* An official page can read a line next to the title that is not a place,
  such as a chair's name and country ("Shivakumara Palaiahnakote, UK" on the
  ICDAR 2027 site), while three listings say "Kuala Lumpur, Malaysia".
* A record's country field can be the series' usual country, not this
  edition's ("Kanazawa, Japan" with the country "Vietnam" for KSE 2026), so the
  text and the field name two countries.
* A listing gives a placeholder ("TBD", "to be updated", "N/A") or repeats
  the start of the title in its location field.
* A venue names a hotel, campus or university with the city inside it
  ("Mercure Amsterdam City Hotel", "Université Paris-Saclay").

Rules, in order:

1. Each record gives one reading: its location text, read without its country
   field when the text names a country itself, and with it otherwise.
   Placeholders and echoes of the title are no location.
2. A reading the city table cannot settle is helped by the location's own
   parts: a first-level region of only one candidate ("Salvador, Bahia"), the
   first part when the parts are cities of different countries ("Lucca,
   Tuscany", where Tuscany is also a district of Calgary), a country or a city
   inside a longer part (a hotel or campus name), and last the homepage's
   country domain when the location names a place no city table knows
   ("Hradec nad Moravicí" on a ``.cz`` site). Domains often used for their
   look (``.io``, ``.ai``, ``.co`` ...) never count.
3. The first resolved reading in record order stands when every part of it
   is a place of its country (a city, state, region or the country), as the
   first location always did. Otherwise the resolved readings vote for their
   country, one vote per source; a reading with a part that is no place
   ("Shivakumara Palaiahnakote, UK") counts half. The country with most votes
   wins, a tie goes to the record shown first (official sources first, see
   :func:`dedupe.display_order`).
4. A reading left ambiguous takes the one candidate that a resolved reading
   names.
5. After every edition has its parent (a workshop's main event), a workshop
   left ambiguous takes its parent's country when it is a candidate, and a
   workshop with no location in any record takes its parent's place: a
   co-located workshop meets where its main event meets.

An edition with no location in any record is not a review item: nobody can
look up a place its sources do not give. The normalizer counts such editions
and the next fetch fills them once a source names the place.
"""

import re

from . import country as country_mod
from .text import fold

# Location texts that only say the place is not known yet.
PLACEHOLDER_RE = re.compile(
    r"^(?:to be (?:announced|determined|confirmed|updated|decided|defined)|tb[adc]|n/?a|none|unknown|"
    r"coming soon|distributed|various|multiple (?:locations|venues|sites)|location tb[adc]|venue tb[adc]|-+|\?+)$")
# Country-code domains that sites pick for their look, not their country.
VANITY_TLDS = {"IO", "AI", "CO", "ME", "TV", "CC", "LY", "FM", "GG", "WS", "TO", "SH", "AC", "IM", "AM", "NU",
               "LA", "VC", "AG", "SO", "TK", "ML", "GA", "CF", "GQ", "BZ", "ST", "PW", "CX", "CD", "GL", "MS"}
# Words of a venue or campus name that are never the city inside it.
VENUE_WORDS = {
    "university", "universite", "universita", "universitat", "universidad", "universidade", "college",
    "institute", "institut", "school", "faculty", "campus", "building", "batiment", "hall", "centre", "center",
    "conference", "convention", "congress", "hotel", "resort", "palace", "park", "plaza", "tower", "venue",
    "online", "virtual", "hybrid", "city", "state", "national", "international", "the", "and", "of", "de", "du",
    "des", "la", "le", "les", "del", "di", "der", "und", "et", "magazine", "journal", "telecom", "royal",
    "grand", "new", "north", "south", "east", "west", "central", "street", "road", "avenue",
}
WORD_RE = re.compile(r"[^\W\d_][\w'’.]*", re.UNICODE)

# US state and Canadian province names, which say the country inside a venue name.
STATE_NAMES = {name: "US" for name in set(country_mod.US_STATES.values()) - country_mod.AMBIGUOUS_STATE_NAMES}
STATE_NAMES.update({name: "CA" for name in country_mod.CA_PROVINCES.values()})

# Weight of a resolved reading whose parts name no known city of its country.
WEAK_VOTE = 0.5


def is_placeholder(text):
    """Whether a location text only says the place is not known yet.

    Parameters
    ----------
    text
        Location text or ``None``.

    Returns
    -------
    ``True`` for empty text and for ``TBD``, ``To be updated``, ``N/A`` and
    the like.
    """
    folded = fold(text or "").strip(" .:;,()[]")
    return not folded or PLACEHOLDER_RE.match(folded) is not None


def is_title_echo(location, candidate):
    """Whether a location field only repeats the start of the event's title.

    WikiCFP keeps a cut copy of the title in some location fields ("The 28th
    International Symposium on Stab").

    Parameters
    ----------
    location
        Location text.
    candidate
        The record it came from.

    Returns
    -------
    ``True`` when the text, without its last (possibly cut) word, has at
    least three words and appears in the record's name or title.
    """
    words = fold(location).split()
    if len(words) < 4:
        return False
    head = " ".join(words[:-1])
    raw = candidate.get("raw") or {}
    titles = [fold(str(text)) for text in (candidate.get("name"), raw.get("title"), raw.get("name")) if text]
    # WikiCFP titles read "SSS 2026 : The 28th ...": the name starts after the colon.
    titles += [title.split(" : ", 1)[1] for title in titles if " : " in title]
    return any(title.startswith(head) for title in titles)


def _parts(location, names):
    """Place parts of a location, without online words or placeholders."""
    return [part for part in country_mod.split_location(location or "", names)
            if len(part) > 1 and not is_placeholder(part) and not country_mod.online_part(part)]


def _ngrams(part):
    """Word runs of a part, longest first, as ``(text, single_word)``."""
    words = WORD_RE.findall(country_mod.clean_text(part))
    out = []
    for size in (4, 3, 2, 1):
        for start in range(len(words) - size + 1):
            run = words[start:start + size]
            if size == 1:
                word = run[0].strip(".'’")
                if len(word) < 4 or not word[:1].isupper() or fold(word) in VENUE_WORDS:
                    continue
                out.append((word, True))
            else:
                if fold(run[0]) in VENUE_WORDS or fold(run[-1]) in VENUE_WORDS:
                    continue
                out.append((" ".join(run), False))
    return out


def city_codes(name, cities):
    """Countries a city name can mean: one when the table or the list settles it.

    Parameters
    ----------
    name
        City name.
    cities
        :class:`country.CityTable`.

    Returns
    -------
    A set of alpha-2 codes: the one well-known country, or every country the
    table has a city of that name in.
    """
    known = cities.well_known_country(name)
    if known:
        return {known}
    return set(cities.countries(name))


def known_city_of(location, code, cities, names):
    """The first part of a location (or a name inside it) that is a city of ``code``.

    Parameters
    ----------
    location
        Location text.
    code
        Alpha-2 code.
    cities
        :class:`country.CityTable`.
    names
        Folded country names.

    Returns
    -------
    The city as written, or ``None``.
    """
    if code in country_mod.CITY_STATES and fold(country_mod.CITY_STATES[code]) in fold(location or ""):
        return country_mod.CITY_STATES[code]
    for position, part in enumerate(_parts(location, names)):
        if position and country_mod.is_region_of(part, code) or fold(part) in names:
            # "Albany, New York": the state after the city is not the city.
            continue
        if cities.is_city_of(part, code):
            return part
        for text, _single in _ngrams(part):
            if cities.is_city_of(text, code):
                return text
    return None


def is_strong(location, code, cities, names):
    """Whether every place part of a location fits its resolved country.

    A part fits when it is the country, a city, state or region of it, a
    short code, or holds a city of it ("Mercure Amsterdam City Hotel"). A
    part that is none of these, such as a person's name, makes the reading
    weak: "Shivakumara Palaiahnakote, UK".

    Parameters
    ----------
    location
        Location text.
    code
        Resolved alpha-2 code.
    cities
        :class:`country.CityTable`.
    names
        Folded country names.

    Returns
    -------
    ``True`` when no part is left unexplained.
    """
    if not location:
        return False
    for part in _parts(location, names):
        key = fold(country_mod.SAR_SUFFIX.sub("", part))
        if key in names or (len(part) <= 3 and part.isupper()) or re.fullmatch(r"[\d\s-]+", part):
            continue
        if cities.is_city_of(part, code) or country_mod.is_region_of(part, code):
            continue
        if code == "US" and key in country_mod.US_STATES.values() or code == "CA" and key in country_mod.CA_PROVINCES.values():
            continue
        if code in country_mod.CITY_STATES and fold(country_mod.CITY_STATES[code]) in key:
            continue
        if any(cities.is_city_of(text, code) or key.endswith(fold(text)) and fold(text) in names
               for text, _single in _ngrams(part)):
            continue
        return False
    return True


def _resolved(code, method, city):
    return {"value": code, "status": "resolved", "method": method, "city": city, "reason": None,
            "candidates": [], "corrected_city": None}


def settle(result, location, homepage, cities, country_index):
    """Settle a reading that the city table left ambiguous or unknown.

    Parameters
    ----------
    result
        Output of :func:`country.resolve_country` for ``location``.
    location
        Location text.
    homepage
        Homepage URL.
    cities
        :class:`country.CityTable`.
    country_index
        Output of :func:`country.build_country_index`.

    Returns
    -------
    The result, resolved when one of the rules of step 2 decides it, else
    unchanged.
    """
    if result["status"] == "resolved" or not location:
        return result
    names, _alpha3 = country_index
    parts = _parts(location, names)
    if result["status"] == "ambiguous":
        candidates = set(result["candidates"])
        top = country_mod.subdivision_index()[1]
        regions = set()
        for part in parts:
            regions |= top.get(fold(part), set()) & candidates
        if len(regions) == 1:
            code = next(iter(regions))
            return _resolved(code, "city+region", result["city"])
        if parts and result["method"] != "text_country":
            first = city_codes(parts[0], cities) & candidates
            if len(first) == 1:
                return _resolved(next(iter(first)), "first_city", parts[0])
        return result
    # Unknown: a country or a city named inside a longer part.
    named = set()
    found = []
    for part in parts:
        for text, _single in _ngrams(part):
            key = fold(text)
            if key in names:
                named.add(names[key])
            elif key in STATE_NAMES:
                # "Arizona State University": a US state or Canadian province.
                named.add(STATE_NAMES[key])
            else:
                codes = city_codes(text, cities)
                if codes:
                    found.append((text, codes))
    if len(named) == 1:
        code = next(iter(named))
        city = next((text for text, codes in found if codes == {code}), None)
        return _resolved(code, "name_in_venue", city or country_mod.CITY_STATES.get(code))
    if not named:
        unique = {next(iter(codes)) for _text, codes in found if len(codes) == 1}
        if len(unique) == 1:
            code = next(iter(unique))
            city = next(text for text, codes in found if codes == {code})
            return _resolved(code, "city_in_venue", city)
        tld = country_mod.tld_country(homepage)
        if tld and tld not in VANITY_TLDS and not found and parts:
            return _resolved(tld, "tld+place", parts[0])
    return result


def reading(candidate, homepage, cities, country_index, resolve=None):
    """The place one record gives, settled as far as its own text allows.

    Parameters
    ----------
    candidate
        One record of the edition.
    homepage
        The edition's homepage.
    cities
        :class:`country.CityTable`.
    country_index
        Output of :func:`country.build_country_index`.
    resolve
        Function used in place of :func:`country.resolve_country` (tests).

    Returns
    -------
    ``None`` when the record names no place, else a dict with ``location``,
    ``result`` and ``strong`` (a part names a known city of the country).
    """
    resolve = resolve or country_mod.resolve_country
    location = candidate.get("location")
    hint = candidate.get("country_hint")
    if is_placeholder(location) or is_title_echo(location, candidate):
        location = None
    if is_placeholder(hint):
        hint = None
    if not location and not hint:
        return None
    result = None
    if location:
        result = resolve(location, homepage, cities, country_index, None)
        # The country written in the text wins over the record's country
        # field, which can be the series' usual country.
        if not (result["status"] == "resolved" and result["method"] == "text_country") and hint:
            result = resolve(location, homepage, cities, country_index, hint)
    else:
        result = resolve(None, homepage, cities, country_index, hint)
    result = settle(result, location, homepage, cities, country_index)
    strong = False
    if result["status"] == "resolved":
        names = country_index[0]
        if result["value"] == "ONLINE":
            strong = True
        else:
            strong = is_strong(location, result["value"], cities, names)
            known = known_city_of(location, result["value"], cities, names)
            if known and not (result["city"] and cities.is_city_of(result["city"], result["value"])):
                result = dict(result, city=known)
    return {"location": location or hint, "result": result, "strong": strong, "source": candidate.get("source"),
            "ref": candidate.get("ref")}


def choose(ordered, homepage, cities, country_index, resolve=None):
    """Country, city and location text of an edition from all its records.

    Parameters
    ----------
    ordered
        Records of the edition, best first (:func:`dedupe.display_order`).
    homepage
        The edition's homepage.
    cities
        :class:`country.CityTable`.
    country_index
        Output of :func:`country.build_country_index`.
    resolve
        Function used in place of :func:`country.resolve_country` (tests).

    Returns
    -------
    The result dict of :func:`country.resolve_country` (``value``,
    ``status``, ``method``, ``city``, ``reason``, ``candidates``,
    ``corrected_city``) plus ``location``, the text it was read from (``None``
    when no record names a place).
    """
    readings = [item for item in (reading(candidate, homepage, cities, country_index, resolve)
                                  for candidate in ordered) if item]
    if not readings:
        return {"value": None, "status": "unknown", "method": "empty", "city": None,
                "reason": "no location given", "candidates": [], "corrected_city": None, "location": None}
    resolved = [item for item in readings if item["result"]["status"] == "resolved"]
    if resolved and resolved[0]["strong"]:
        # The best record names a real place: it stands, as before.
        chosen = resolved[0]
        if not chosen["result"]["city"]:
            # "Austria" alone: an ambiguous "Vienna" of another record gives the city.
            code = chosen["result"]["value"]
            for item in readings:
                if item["result"]["status"] == "ambiguous" and code in item["result"]["candidates"]:
                    return dict(_resolved(code, "other_sources", item["result"]["city"]), location=item["location"])
        method = chosen["result"]["method"]
        if chosen is not readings[0]:
            method = f"{method}+sources"
        return dict(chosen["result"], method=method, location=chosen["location"])
    if resolved:
        votes = {}
        first_seen = {}
        counted = set()
        for index, item in enumerate(resolved):
            code = item["result"]["value"]
            first_seen.setdefault(code, index)
            key = (code, item["source"])
            weight = 1.0 if item["strong"] else WEAK_VOTE
            if key in counted:
                continue
            counted.add(key)
            votes[code] = votes.get(code, 0) + weight
        best = max(votes, key=lambda code: (votes[code], -first_seen[code]))
        if best == resolved[0]["result"]["value"]:
            # The votes agree with the best record: its text stays.
            return dict(resolved[0]["result"], location=resolved[0]["location"])
        # A weak winner yields to an ambiguous reading's city when the
        # winner is one of its candidates: "Oxford" with another record's "UK".
        chosen = next((item for item in resolved if item["result"]["value"] == best and item["strong"]), None)
        if chosen is None:
            for item in readings:
                result = item["result"]
                if result["status"] == "ambiguous" and best in result["candidates"]:
                    out = _resolved(best, "other_sources", result["city"])
                    return dict(out, location=item["location"])
            chosen = next(item for item in resolved if item["result"]["value"] == best)
        method = chosen["result"]["method"]
        if len(votes) > 1 or any(item["result"]["status"] == "ambiguous" for item in readings):
            method = f"{method}+sources"
        return dict(chosen["result"], method=method, location=chosen["location"])
    ambiguous = [item for item in readings if item["result"]["status"] == "ambiguous"]
    if ambiguous:
        shared = set.intersection(*[set(item["result"]["candidates"]) for item in ambiguous])
        if len(shared) == 1:
            item = ambiguous[0]
            return dict(_resolved(next(iter(shared)), "other_sources", item["result"]["city"]),
                        location=item["location"])
        item = ambiguous[0]
        return dict(item["result"], location=item["location"])
    item = readings[0]
    return dict(item["result"], location=item["location"])


def inherit_from_parent(editions):
    """Give workshops their main event's place where their own records cannot.

    Parameters
    ----------
    editions
        Edition dicts being built, with ``id``, ``parent_id``, ``kind``,
        ``country``, ``city``, ``location``, ``country_candidates``,
        ``country_reason`` and ``fix``. Changed in place.

    Returns
    -------
    The ids of the editions that changed.
    """
    by_id = {edition["id"]: edition for edition in editions}
    changed = []
    for edition in editions:
        country = edition.get("country") or {}
        parent = by_id.get(edition.get("parent_id"))
        if (country.get("status") == "resolved" or "country" in (edition.get("fix") or {}) or parent is None
                or (parent.get("country") or {}).get("status") != "resolved"):
            continue
        code = parent["country"]["value"]
        if country.get("status") == "ambiguous" and code in (edition.get("country_candidates") or []):
            city = edition.get("city") if parent.get("city") is None or fold(edition.get("city") or "") in fold(
                edition.get("location") or "") else parent["city"]
            edition["country"] = {"value": code, "status": "resolved", "method": "parent"}
            edition["city"] = city
        elif not edition.get("location") and (edition.get("kind") or {}).get("value") == "workshop":
            edition["country"] = {"value": code, "status": "resolved", "method": "parent"}
            edition["city"] = parent.get("city")
            edition["location"] = parent.get("location")
        else:
            continue
        edition["country_reason"] = None
        edition["country_candidates"] = []
        changed.append(edition["id"])
    return changed
