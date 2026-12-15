"""Resolve the country of an event from its location text (section 4.3).

The order is: reviewer override, a country name or code in the text (a US
state or Canadian province code when no country is named), a city that exists
in exactly one country, the homepage's country domain as a tie-breaker, then
the well-known city list (``data/taxonomy/well_known_cities.yaml``), and last
a first-level region that only one country has. A city found in several
countries stays ``ambiguous`` unless the domain or the list settles it.

Separators are unified first (full-width and ideographic commas, ``D.C.``),
online and hybrid words are dropped from the parts, a country also named as a
region of another named country is that region (``Atlanta, Georgia, USA``),
and Hong Kong, Macau and Taiwan keep their own codes when followed by
``China``.
"""

import csv
import re
import unicodedata
import zipfile
from pathlib import Path

import pycountry
from rapidfuzz.distance import JaroWinkler

from .text import fold, host_of

ONLINE_WORDS = ("online", "virtual", "virtually", "remote", "web conference", "webinar", "cyberspace")
UNKNOWN_WORDS = {"", "unknown", "tbd", "tba", "n/a", "na", "none", "to be announced", "to be determined", "-"}

US_STATES = {
    "AL": "alabama", "AK": "alaska", "AZ": "arizona", "AR": "arkansas", "CA": "california",
    "CO": "colorado", "CT": "connecticut", "DE": "delaware", "FL": "florida", "GA": "georgia",
    "HI": "hawaii", "ID": "idaho", "IL": "illinois", "IN": "indiana", "IA": "iowa", "KS": "kansas",
    "KY": "kentucky", "LA": "louisiana", "ME": "maine", "MD": "maryland", "MA": "massachusetts",
    "MI": "michigan", "MN": "minnesota", "MS": "mississippi", "MO": "missouri", "MT": "montana",
    "NE": "nebraska", "NV": "nevada", "NH": "new hampshire", "NJ": "new jersey", "NM": "new mexico",
    "NY": "new york", "NC": "north carolina", "ND": "north dakota", "OH": "ohio", "OK": "oklahoma",
    "OR": "oregon", "PA": "pennsylvania", "RI": "rhode island", "SC": "south carolina",
    "SD": "south dakota", "TN": "tennessee", "TX": "texas", "UT": "utah", "VT": "vermont",
    "VA": "virginia", "WA": "washington", "WV": "west virginia", "WI": "wisconsin", "WY": "wyoming",
    "DC": "district of columbia",
}
# State names that are also countries, so they say nothing alone.
AMBIGUOUS_STATE_NAMES = {"georgia"}
CA_PROVINCES = {
    "ON": "ontario", "QC": "quebec", "BC": "british columbia", "AB": "alberta", "MB": "manitoba",
    "NS": "nova scotia", "NB": "new brunswick", "SK": "saskatchewan", "NL": "newfoundland and labrador",
    "PE": "prince edward island",
}

FUZZY_CITY_MATCH = 0.90
FUZZY_MARGIN = 0.02
MIN_FUZZY_LENGTH = 5


class CityTable:
    """Index of city names to the countries that have a city of that name."""

    def __init__(self, rows=(), well_known=None):
        """Build the index.

        Parameters
        ----------
        rows
            Iterable of ``(names, country_code, population)`` where ``names``
            is a list of spellings for the same city.
        well_known
            Dict from country code to city names that mean that country's city
            when given alone, read from ``data/taxonomy/well_known_cities.yaml``.
        """
        self.well_known = {}
        for code, city_names in (well_known or {}).items():
            for name in city_names or ():
                self.well_known[fold(str(name))] = str(code).upper()
        self.by_name = {}
        self.names = []
        for names, country, population in rows:
            for name in names:
                key = fold(name)
                if len(key) < 3:
                    continue
                entry = self.by_name.setdefault(key, {})
                entry[country] = max(entry.get(country, 0), population)
        self.names = sorted(set(self.by_name) | set(self.well_known))
        self.source = "seed"

    def countries(self, name):
        """Countries that have a city with this exact name.

        Parameters
        ----------
        name
            City name in any case or accents.

        Returns
        -------
        A dict from country code to the largest population with that name.
        """
        return dict(self.by_name.get(fold(name), {}))

    def well_known_country(self, name):
        """Country of a well-known city that this name alone means.

        Parameters
        ----------
        name
            City name in any case or accents.

        Returns
        -------
        The alpha-2 code, or ``None`` when the name is not on the list.
        """
        return self.well_known.get(fold(name))

    def is_city_of(self, name, code):
        """Whether ``code`` has a city of this name, in the table or the list.

        Parameters
        ----------
        name
            City name.
        code
            Alpha-2 country code.

        Returns
        -------
        ``True`` when the city table or the well-known list has it.
        """
        return code in self.by_name.get(fold(name), {}) or self.well_known_country(name) == code

    def fuzzy(self, name):
        """Closest city name when it is close enough and clearly the best.

        Parameters
        ----------
        name
            Misspelled city name, for example ``Istambul``.

        Returns
        -------
        The matched name, or ``None`` when no single name reaches the 0.90
        Jaro-Winkler similarity or the runner-up is within 0.02.
        """
        key = fold(name)
        if len(key) < MIN_FUZZY_LENGTH:
            return None
        scored = []
        for candidate in self.names:
            if abs(len(candidate) - len(key)) > 2 or candidate[0] != key[0]:
                continue
            score = JaroWinkler.normalized_similarity(key, candidate)
            if score >= FUZZY_CITY_MATCH:
                scored.append((score, candidate))
        if not scored:
            return None
        scored.sort(reverse=True)
        if len(scored) > 1 and scored[0][0] - scored[1][0] < FUZZY_MARGIN:
            return None
        return scored[0][1]


def load_city_table(geonames_path=None, seed_path=None, well_known=None):
    """Load GeoNames ``cities15000`` when present, else the small seed table.

    Parameters
    ----------
    geonames_path
        Path to ``cities15000.txt`` or ``cities15000.zip`` (tab-separated
        GeoNames dump). The workflow downloads it, it is not kept in git.
    seed_path
        Path to ``data/taxonomy/cities_seed.tsv`` with columns ``name``,
        ``country``, ``population`` and ``alternate_names`` separated by
        ``|``.
    well_known
        Dict from country code to well-known city names, see
        :class:`CityTable`.

    Returns
    -------
    A :class:`CityTable` whose ``source`` is ``geonames`` or ``seed``.
    """
    rows = []
    if geonames_path and Path(geonames_path).exists():
        path = Path(geonames_path)
        if path.suffix == ".zip":
            with zipfile.ZipFile(path) as archive:
                text = archive.read("cities15000.txt").decode("utf-8")
        else:
            text = path.read_text(encoding="utf-8")
        for line in text.splitlines():
            parts = line.split("\t")
            if len(parts) < 15:
                continue
            names = [parts[1], parts[2]]
            names += [alt for alt in parts[3].split(",") if len(alt) >= 4 and re.fullmatch(r"[A-Za-zÀ-ÿĀ-žƠ-ưẠ-ỹ' .-]+", alt)]
            try:
                population = int(parts[14] or 0)
            except ValueError:
                population = 0
            rows.append((names, parts[8], population))
        table = CityTable(rows, well_known)
        table.source = "geonames"
        return table
    if seed_path and Path(seed_path).exists():
        with open(seed_path, encoding="utf-8") as handle:
            for row in csv.DictReader(handle, delimiter="\t"):
                names = [row["name"]] + [alt for alt in (row.get("alternate_names") or "").split("|") if alt]
                rows.append((names, row["country"], int(row.get("population") or 0)))
    return CityTable(rows, well_known)


def build_country_index(aliases):
    """Map folded country names, aliases and codes to ISO alpha-2 codes.

    Parameters
    ----------
    aliases
        Dict from alias to alpha-2 code, read from
        ``data/taxonomy/country_aliases.yaml``.

    Returns
    -------
    A tuple ``(names, alpha3)``: folded names to codes, and alpha-3 codes to
    alpha-2 codes.
    """
    names = {}
    alpha3 = {}
    for country in pycountry.countries:
        for attribute in ("name", "official_name", "common_name"):
            value = getattr(country, attribute, None)
            if value:
                names[fold(value)] = country.alpha_2
        alpha3[country.alpha_3] = country.alpha_2
    for alias, code in (aliases or {}).items():
        names[fold(alias)] = code
    return names, alpha3


SEPARATORS = re.compile(r"[,;/|()\[\]{}\u3001\u00b7\u2022]|\s+[\u2013\u2014-]\s+")
POSTAL_CODE = re.compile(r"(?<=[A-Za-z])[\s-]*\d{5,6}$")
SAR_SUFFIX = re.compile(r"(?i)\s+s\.?\s?a\.?\s?r\.?$")
JOINED = re.compile(r"(?i)\s+(?:and|&|\+)\s+")
# Words that can make up a part that only says the event is online or hybrid,
# such as ``Full online`` or ``Virtual Online``.
ONLINE_PART_WORDS = {"online", "virtual", "virtually", "hybrid", "remote", "cyberspace", "webinar", "web",
                     "event", "conference", "meeting", "mode", "format", "only", "full", "fully", "and", "or",
                     "&", "+", "also", "participation", "attendance"}
ONLINE_PART_KEYS = {"online", "virtual", "virtually", "hybrid", "remote", "cyberspace", "webinar"}
# ISO 3166-1 entries that sources often follow with their parent country, as in
# ``Hong Kong, China``. The entry itself is kept.
PARENT_OF = {"HK": "CN", "MO": "CN", "TW": "CN"}
# Countries that are one city, named as the city when no other city is given.
CITY_STATES = {"HK": "Hong Kong", "MO": "Macau", "SG": "Singapore", "MC": "Monaco", "VA": "Vatican City"}


def clean_text(location):
    """Unify the characters that separate the parts of a location.

    Full-width forms (``，`` ``；`` ``（``) become their ASCII forms, the
    ideographic comma ``、`` becomes a comma and ``D.C.`` becomes ``DC``.

    Parameters
    ----------
    location
        Location text.

    Returns
    -------
    The cleaned text.
    """
    text = unicodedata.normalize("NFKC", location or "").replace("\u3001", ",")
    return re.sub(r"\bD\.\s?C\.?(?=\W|$)", "DC", text)


def online_part(part):
    """Whether a part only says that the event is online or hybrid.

    Parameters
    ----------
    part
        One part of a location.

    Returns
    -------
    ``True`` for parts such as ``Online``, ``Full online`` or ``Hybrid event``.
    """
    words = fold(part).replace("-", " ").split()
    return bool(words) and all(word in ONLINE_PART_WORDS for word in words) and any(
        word in ONLINE_PART_KEYS for word in words)


def split_location(location, names=None):
    """Split a location string into its parts.

    Parameters
    ----------
    location
        Text such as ``Toronto, ON, Canada``, ``Hanoi (Vietnam)``,
        ``Nanjing， China`` or ``Casablanca-Morocco``.
    names
        Folded country names (see :func:`build_country_index`). When given, a
        part joined by ``and``, ``&`` or a bare hyphen is split too, unless the
        whole part is a country name (``Bosnia and Herzegovina``).

    Returns
    -------
    A list of stripped parts, left to right.
    """
    parts = []
    for part in SEPARATORS.split(clean_text(location)):
        part = POSTAL_CODE.sub("", part.strip(" .")).strip(" .")
        if not part:
            continue
        pieces = [part]
        if names is not None and fold(part) not in names:
            pieces = [piece for piece in JOINED.split(part) if piece.strip(" .")]
            if not any(online_part(piece) or fold(piece.strip(" .")) in names for piece in pieces):
                pieces = [part]
            if len(pieces) == 1 and "-" in part:
                head, tail = part.rsplit("-", 1)
                if fold(tail) in names and head.strip():
                    pieces = [head, tail]
        parts.extend(piece.strip(" .") for piece in pieces)
    return parts


def tld_country(homepage):
    """Country for a homepage's country-code top-level domain.

    Parameters
    ----------
    homepage
        Homepage URL.

    Returns
    -------
    The alpha-2 code, or ``None`` for generic domains. ``.uk`` gives ``GB``.
    """
    host = host_of(homepage)
    if not host or "." not in host:
        return None
    tld = host.rsplit(".", 1)[1].upper()
    if tld == "UK":
        return "GB"
    if len(tld) == 2 and pycountry.countries.get(alpha_2=tld):
        return tld
    return None


def _result(value, status, method, city=None, reason=None, candidates=None, corrected_city=None):
    """Build a resolution result dict.

    Parameters
    ----------
    value
        Country code, ``ONLINE`` or ``None``.
    status
        ``resolved``, ``ambiguous`` or ``unknown``.
    method
        How the value was found.
    city
        City name if known.
    reason
        Why the value is not resolved, for the review queue.
    candidates
        Possible country codes when ambiguous.
    corrected_city
        The spelling a misspelled city was matched to.

    Returns
    -------
    The result dict.
    """
    return {"value": value, "status": status, "method": method, "city": city, "reason": reason,
            "candidates": sorted(candidates) if candidates else [], "corrected_city": corrected_city}


_SUBDIVISIONS = {}


def subdivision_index():
    """Folded names of country subdivisions to the countries that have them.

    Built from ISO 3166-2 (``pycountry``) plus the US state and Canadian
    province names above, so ``Georgia`` gives ``{"US"}`` and
    ``New South Wales`` gives ``{"AU"}``.

    Returns
    -------
    A tuple ``(all_levels, top_level)`` of dicts from folded name to a set of
    alpha-2 codes. ``top_level`` holds only first-level subdivisions such as
    states and provinces.
    """
    if not _SUBDIVISIONS:
        every, top = {}, {}
        for subdivision in pycountry.subdivisions:
            key = fold(subdivision.name)
            if len(key) < 4:
                continue
            every.setdefault(key, set()).add(subdivision.country_code)
            if getattr(subdivision, "parent_code", None) is None:
                top.setdefault(key, set()).add(subdivision.country_code)
        for code, region_names in (("US", US_STATES.values()), ("CA", CA_PROVINCES.values())):
            for name in region_names:
                every.setdefault(name, set()).add(code)
                top.setdefault(name, set()).add(code)
        _SUBDIVISIONS["all"], _SUBDIVISIONS["top"] = every, top
    return _SUBDIVISIONS["all"], _SUBDIVISIONS["top"]


def is_region_of(part, code):
    """Whether a location part names a subdivision of the given country.

    Parameters
    ----------
    part
        One part of a location, such as ``Arizona`` or ``New South Wales``.
    code
        Alpha-2 country code.

    Returns
    -------
    ``True`` when ``code`` has a state, province or region of that name.
    """
    return code in subdivision_index()[0].get(fold(part), set())


def _not_a_city(part, position, code, cities):
    """Whether a part is a state or region rather than the city.

    US state and Canadian province names are never the city unless a city of
    that name is known (``New York``, ``Washington``). Other regions of
    ``code`` are left out only after the first part, because many cities share
    the name of their province (``Madrid``, ``Kyoto``) and the first part is
    usually the city.
    """
    if part.isupper() and len(part) == 2:
        return True
    key = fold(part)
    if code in (None, "US") and key in US_STATES.values() or code in (None, "CA") and key in CA_PROVINCES.values():
        return not (cities.is_city_of(part, code) if code else cities.countries(part) or cities.well_known_country(part))
    return bool(code) and position > 0 and is_region_of(part, code) and not cities.is_city_of(part, code)


def city_expected(location, code, country_index):
    """Whether a location has a part that should be the city.

    Used by the audit: ``Arizona, USA`` or ``Online, USA`` has several parts
    but none of them is a city.

    Parameters
    ----------
    location
        Location text.
    code
        Resolved alpha-2 code.
    country_index
        Output of :func:`build_country_index`.

    Returns
    -------
    ``True`` when some part is not a country, a US state or Canadian
    province, a region of ``code`` after the first part, or an online or
    hybrid word.
    """
    names, alpha3 = country_index
    for position, part in enumerate(split_location(location, names)):
        key = fold(SAR_SUFFIX.sub("", part))
        if len(key) < 2 or key in UNKNOWN_WORDS or online_part(part) or key in names:
            continue
        if part.isupper() and (part in alpha3 or len(part) == 2):
            continue
        if key in US_STATES.values() or key in CA_PROVINCES.values() or position > 0 and is_region_of(part, code):
            continue
        return True
    return False


def resolve_country(location, homepage, cities, country_index, hint=None):
    """Resolve country and city for one event.

    Parameters
    ----------
    location
        Location text from the source, or ``None``.
    homepage
        Homepage URL, used only to break a tie between city candidates.
    cities
        A :class:`CityTable`.
    country_index
        Output of :func:`build_country_index`.
    hint
        A separate country field from the source, if any.

    Returns
    -------
    A dict with ``value``, ``status``, ``method``, ``city``, ``reason``,
    ``candidates`` and ``corrected_city``.
    """
    names, alpha3 = country_index
    text = clean_text(location).strip()
    if hint and fold(hint) not in UNKNOWN_WORDS and fold(hint) not in fold(text):
        text = f"{text}, {hint}" if text else str(hint)
    folded = fold(text)
    if folded in UNKNOWN_WORDS:
        return _result(None, "unknown", "empty", reason="no location given")
    hybrid = re.search(r"\bhybrid\b", folded) is not None
    online = any(re.search(r"\b" + re.escape(word) + r"\b", folded) for word in ONLINE_WORDS)
    place_parts = [part for part in split_location(text, names)
                   if len(part) > 1 and fold(part) not in UNKNOWN_WORDS and not online_part(part)]
    mentions = {}
    us_signal = False
    province_signal = False
    for position, part in enumerate(place_parts):
        key = fold(SAR_SUFFIX.sub("", part))
        if part.isupper() and part in CA_PROVINCES:
            province_signal = True
        if part.isupper() and len(part) == 2 and part in US_STATES and position > 0:
            us_signal = True
            continue
        if key in set(US_STATES.values()) - AMBIGUOUS_STATE_NAMES:
            us_signal = True
            continue
        code = None
        if key in names:
            code = names[key]
        elif part.isupper() and part in alpha3:
            code = alpha3[part]
        elif part.isupper() and len(part) == 2 and position == len(place_parts) - 1 and position > 0:
            country = pycountry.countries.get(alpha_2=part)
            code = country.alpha_2 if country else None
        else:
            words = key.split()
            for size in (3, 2, 1):
                if len(words) > size and " ".join(words[-size:]) in names:
                    code = names[" ".join(words[-size:])]
                    break
        if code:
            mentions.setdefault(code, []).append(position)
    for child, parent in PARENT_OF.items():
        if child in mentions and parent in mentions:
            mentions.pop(parent)
    # A country named only by a region of another named country is that region:
    # "Atlanta, Georgia, USA", "Sydney, New South Wales, Australia".
    if len(mentions) > 1:
        regional = {code for code, positions in mentions.items()
                    if all(any(is_region_of(place_parts[position], other) for other in mentions if other != code)
                           for position in positions)}
        if regional != set(mentions):
            for code in regional:
                mentions.pop(code)
    mentioned = {position for positions in mentions.values() for position in positions}
    # Positions of countries dropped above are regions or parents, never the city.
    named = {position for position, part in enumerate(place_parts)
             if fold(SAR_SUFFIX.sub("", part)) in names}

    def city_parts_for(code):
        return [part for position, part in enumerate(place_parts)
                if position not in mentioned and position not in named and not _not_a_city(part, position, code, cities)]

    code = None
    if len(mentions) == 1:
        code = next(iter(mentions))
        # "Atlanta, Georgia": a country that is also a region of another country
        # gives way when a city in the text belongs only to that other country.
        elsewhere = set.intersection(*[subdivision_index()[0].get(fold(place_parts[position]), set())
                                       for position in mentions[code]]) - {code}
        if elsewhere:
            for part in city_parts_for(None):
                options = set(cities.countries(part)) | ({cities.well_known_country(part)} - {None})
                hits = options & elsewhere
                if code not in options and len(hits) == 1:
                    code = next(iter(hits))
                    break
    elif len(mentions) > 1:
        city_parts = city_parts_for(None)
        return _result(None, "ambiguous", "text_country", city=city_parts[0] if city_parts else None,
                       candidates=mentions.keys(), reason="the location names more than one country")
    elif province_signal and us_signal:
        code = "CA"
    elif us_signal:
        code = "US"
    if code:
        city_parts = city_parts_for(code)
        if online and not hybrid and not city_parts:
            return _result("ONLINE", "resolved", "keyword")
        city = city_parts[0] if city_parts else None
        if city is None and len(mentions.get(code, ())) > 1:
            # "Luxembourg, Luxembourg", "Kuwait, Kuwait": the first is the city.
            city = place_parts[mentions[code][0]]
        city = city or CITY_STATES.get(code)
        return _result(code, "resolved", "text_country", city=city)

    city_parts = city_parts_for(None)
    tld = tld_country(homepage)
    decided = []
    ambiguous = None
    unmatched = []
    for part in city_parts:
        options = cities.countries(part)
        known = cities.well_known_country(part)
        if len(options) == 1:
            decided.append((next(iter(options)), "city_table", part))
        elif options and tld in options:
            decided.append((tld, "city_table+tld", part))
        elif known:
            decided.append((known, "well_known_city", part))
        elif options:
            ambiguous = ambiguous or (part, options)
        else:
            unmatched.append(part)
    codes = {item[0] for item in decided}
    if len(codes) > 1:
        return _result(None, "ambiguous", decided[0][1], city=decided[0][2], candidates=codes,
                       reason="the location names cities in more than one country")
    if decided:
        return _result(decided[0][0], "resolved", decided[0][1], city=decided[0][2])
    if ambiguous:
        part, options = ambiguous
        return _result(None, "ambiguous", "city_table", city=part, candidates=options.keys(),
                       reason=f"{part} exists in several countries")
    for part in unmatched:
        match = cities.fuzzy(part)
        if not match:
            continue
        options = cities.countries(match)
        known = cities.well_known_country(match)
        if known and not (tld and tld in options):
            options = {known: 0}
        shown_city = match.title()
        if len(options) == 1:
            return _result(next(iter(options)), "resolved", "city_fuzzy", city=shown_city, corrected_city=match)
        if tld and tld in options:
            return _result(tld, "resolved", "city_fuzzy+tld", city=shown_city, corrected_city=match)
        return _result(None, "ambiguous", "city_fuzzy", city=shown_city, candidates=options.keys(),
                       corrected_city=match, reason=f"{shown_city} exists in several countries")
    # A first-level region that only one country has: "Salvador, Bahia", "Selangor".
    top = subdivision_index()[1]
    for part in place_parts:
        regions = top.get(fold(part), set())
        if len(regions) == 1:
            code = next(iter(regions))
            others = [other for other in city_parts if other != part]
            return _result(code, "resolved", "region", city=others[0] if others else None)
    if (online or hybrid) and not city_parts:
        return _result("ONLINE", "resolved", "keyword")
    reason = "no country or known city in the location"
    if tld:
        reason += f" (homepage domain suggests {tld}, not used alone)"
    city = city_parts[0] if city_parts else None
    return _result(None, "unknown", "none", city=city, reason=reason, candidates=[tld] if tld else None)
