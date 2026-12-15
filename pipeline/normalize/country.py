"""Resolve the country of an event from its location text (section 4.3).

The order is: reviewer override, a country name or code in the text, a city
that exists in exactly one country, and only then the homepage's country
domain as a tie-breaker. A city found in several countries stays ``ambiguous``
unless the domain points at one of them.
"""

import csv
import re
import zipfile
from pathlib import Path

import pycountry
from rapidfuzz.distance import JaroWinkler

from .text import fold, host_of

ONLINE_WORDS = ("online", "virtual", "virtually", "remote", "web conference", "webinar")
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
# Names that are also countries or common city names, so they say nothing alone.
AMBIGUOUS_STATE_NAMES = {"georgia", "washington", "new york"}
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

    def __init__(self, rows=()):
        """Build the index.

        Parameters
        ----------
        rows
            Iterable of ``(names, country_code, population)`` where ``names``
            is a list of spellings for the same city.
        """
        self.by_name = {}
        self.names = []
        for names, country, population in rows:
            for name in names:
                key = fold(name)
                if len(key) < 3:
                    continue
                entry = self.by_name.setdefault(key, {})
                entry[country] = max(entry.get(country, 0), population)
        self.names = sorted(self.by_name)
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


def load_city_table(geonames_path=None, seed_path=None):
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
        table = CityTable(rows)
        table.source = "geonames"
        return table
    if seed_path and Path(seed_path).exists():
        with open(seed_path, encoding="utf-8") as handle:
            for row in csv.DictReader(handle, delimiter="\t"):
                names = [row["name"]] + [alt for alt in (row.get("alternate_names") or "").split("|") if alt]
                rows.append((names, row["country"], int(row.get("population") or 0)))
    return CityTable(rows)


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


def split_location(location):
    """Split a location string into its parts.

    Parameters
    ----------
    location
        Text such as ``Toronto, ON, Canada`` or ``Hanoi (Vietnam)``.

    Returns
    -------
    A list of stripped parts, left to right.
    """
    parts = re.split(r"[,;/|()\[\]]|\s+[–—-]\s+", location)
    return [part.strip(" .") for part in parts if part and part.strip(" .")]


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
    text = (location or "").strip()
    if hint and fold(hint) not in UNKNOWN_WORDS and fold(hint) not in fold(text):
        text = f"{text}, {hint}" if text else str(hint)
    folded = fold(text)
    if folded in UNKNOWN_WORDS:
        return _result(None, "unknown", "empty", reason="no location given")
    hybrid = re.search(r"\bhybrid\b", folded) is not None
    online = any(re.search(r"\b" + re.escape(word) + r"\b", folded) for word in ONLINE_WORDS)
    parts = split_location(text)
    place_parts = [part for part in parts if not re.fullmatch(
        r"(?i)(online|virtual|virtually|hybrid|remote|hybrid event|online event|virtual event|hybrid mode|online conference|virtual conference)", part)]
    found = {}
    us_signal = False
    province_signal = False
    for position, part in enumerate(place_parts):
        key = fold(part)
        if part.isupper() and part in CA_PROVINCES:
            province_signal = True
        if part.isupper() and len(part) == 2 and part in US_STATES and position > 0:
            us_signal = True
            continue
        if key in {name for name in US_STATES.values()} - AMBIGUOUS_STATE_NAMES:
            us_signal = True
            continue
        if key in names:
            found.setdefault(names[key], position)
            continue
        if part.isupper() and part in alpha3:
            found.setdefault(alpha3[part], position)
            continue
        if part.isupper() and len(part) == 2 and position == len(place_parts) - 1 and position > 0:
            country = pycountry.countries.get(alpha_2=part)
            if country:
                found.setdefault(country.alpha_2, position)
                continue
        words = key.split()
        for size in (3, 2, 1):
            if len(words) > size and " ".join(words[-size:]) in names:
                found.setdefault(names[" ".join(words[-size:])], position)
                break
    if province_signal and us_signal and "CA" not in found:
        us_signal = False
        found.setdefault("CA", len(place_parts))
    if us_signal:
        found.setdefault("US", len(place_parts))
    city_parts = [part for position, part in enumerate(place_parts)
                  if position not in found.values() and not (part.isupper() and len(part) == 2)
                  and fold(part) not in US_STATES.values() and fold(part) not in CA_PROVINCES.values()]
    city = city_parts[0] if city_parts else None
    if len(found) == 1:
        code = next(iter(found))
        return _result(code, "resolved", "text_country", city=city)
    if len(found) > 1:
        return _result(None, "ambiguous", "text_country", city=city, candidates=found.keys(),
                       reason="the location names more than one country")
    tld = tld_country(homepage)
    for part in city_parts:
        options = cities.countries(part)
        corrected = None
        if not options:
            match = cities.fuzzy(part)
            if match:
                options = cities.countries(match)
                corrected = match
        if not options:
            continue
        method = "city_table" if corrected is None else "city_fuzzy"
        shown_city = part if corrected is None else corrected.title()
        if len(options) == 1:
            return _result(next(iter(options)), "resolved", method, city=shown_city, corrected_city=corrected)
        if tld and tld in options:
            return _result(tld, "resolved", method + "+tld", city=shown_city, corrected_city=corrected)
        return _result(None, "ambiguous", method, city=shown_city, candidates=options.keys(),
                       corrected_city=corrected, reason=f"{shown_city} exists in several countries")
    if online and not place_parts:
        return _result("ONLINE", "resolved", "keyword")
    if (online or hybrid) and not city_parts:
        return _result("ONLINE", "resolved", "keyword")
    reason = "no country or known city in the location"
    if tld:
        reason += f" (homepage domain suggests {tld}, not used alone)"
    return _result(None, "unknown", "none", city=city, reason=reason, candidates=[tld] if tld else None)
