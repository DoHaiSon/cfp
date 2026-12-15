"""Tests for country normalization (plan section 4.3)."""

from pipeline.normalize.country import resolve_country


def resolve(location, cities, country_index, homepage=None, hint=None):
    return resolve_country(location, homepage, cities, country_index, hint)


def test_country_named_in_text(cities, country_index):
    result = resolve("Toronto, ON, Canada", cities, country_index)
    assert (result["value"], result["status"], result["method"]) == ("CA", "resolved", "text_country")


def test_alias(cities, country_index):
    assert resolve("San Diego, CA, USA", cities, country_index)["value"] == "US"
    assert resolve("Hanoi, Viet Nam", cities, country_index)["value"] == "VN"
    assert resolve("London, UK", cities, country_index)["value"] == "GB"


def test_istambul_typo_is_fixed_by_fuzzy_match(cities, country_index):
    result = resolve("Istambul", cities, country_index)
    assert (result["value"], result["status"], result["method"]) == ("TR", "resolved", "city_fuzzy")
    assert result["city"] == "Istanbul"


def test_unknown_word(cities, country_index):
    result = resolve("unknown", cities, country_index)
    assert result["status"] == "unknown" and result["value"] is None


def test_empty(cities, country_index):
    assert resolve(None, cities, country_index)["status"] == "unknown"


def test_vienna_is_ambiguous(cities, country_index):
    result = resolve("Vienna", cities, country_index)
    assert result["status"] == "ambiguous" and result["value"] is None
    assert set(result["candidates"]) >= {"AT", "US"}


def test_vienna_with_austrian_domain(cities, country_index):
    result = resolve("Vienna", cities, country_index, homepage="https://conf.tuwien.ac.at/")
    assert result["value"] == "AT" and result["status"] == "resolved"


def test_tld_alone_does_not_decide(cities, country_index):
    result = resolve("Nowhereville", cities, country_index, homepage="https://example.de/")
    assert result["status"] == "unknown"


def test_online_and_hybrid(cities, country_index):
    assert resolve("Online", cities, country_index)["value"] == "ONLINE"
    assert resolve("Virtual event", cities, country_index)["value"] == "ONLINE"
    assert resolve("Hybrid", cities, country_index)["value"] == "ONLINE"
    assert resolve("Paris, France (hybrid)", cities, country_index)["value"] == "FR"


def test_unique_city(cities, country_index):
    result = resolve("Bangalore", cities, country_index)
    assert result["value"] == "IN" and result["method"] == "city_table"


def test_full_width_and_ideographic_separators(cities, country_index):
    for location in ("Nanjing， China", "Nanjing、China", "Nanjing；China", "Nanjing（China）"):
        result = resolve(location, cities, country_index)
        assert (result["value"], result["city"]) == ("CN", "Nanjing"), location


def test_country_joined_by_hyphen_or_and(cities, country_index):
    assert resolve("Casablanca-Morocco", cities, country_index)["value"] == "MA"
    assert resolve("Casablanca-Morocco", cities, country_index)["city"] == "Casablanca"
    assert resolve("Cluj-Napoca, Romania", cities, country_index)["city"] == "Cluj-Napoca"
    assert resolve("Bosnia and Herzegovina", cities, country_index)["value"] == "BA"
    result = resolve("Bruges, Belgium and Online", cities, country_index)
    assert (result["value"], result["city"]) == ("BE", "Bruges")
    result = resolve("Pompeii, Italy & Virtual", cities, country_index)
    assert (result["value"], result["city"]) == ("IT", "Pompeii")


def test_trailing_postal_code_is_dropped(cities, country_index):
    result = resolve("East Delhi Campus, Delhi-110032", cities, country_index)
    assert (result["value"], result["city"]) == ("IN", "Delhi")


def test_hong_kong_and_macau_keep_their_own_code(cities, country_index):
    for location, code, city in (("Hong Kong SAR, China", "HK", "Hong Kong"), ("Hong Kong, China", "HK", "Hong Kong"),
                                 ("Macau, China", "MO", "Macau"), ("Macao SAR, China", "MO", "Macau"),
                                 ("Taipei, Taiwan, China", "TW", "Taipei")):
        result = resolve(location, cities, country_index)
        assert (result["value"], result["status"], result["city"]) == (code, "resolved", city), location


def test_region_named_like_another_country(cities, country_index):
    result = resolve("Atlanta, Georgia, USA", cities, country_index)
    assert (result["value"], result["city"]) == ("US", "Atlanta")
    assert resolve("Atlanta, Georgia", cities, country_index)["value"] == "US"
    assert resolve("Tbilisi, Georgia", cities, country_index)["value"] == "GE"
    result = resolve("Sydney, New South Wales, Australia", cities, country_index)
    assert (result["value"], result["city"]) == ("AU", "Sydney")
    result = resolve("Perth, WA, Australia", cities, country_index)
    assert (result["value"], result["city"]) == ("AU", "Perth")


def test_us_state_is_not_the_city(cities, country_index):
    for location in ("Arizona, USA", "Virginia, USA"):
        result = resolve(location, cities, country_index)
        assert (result["value"], result["city"]) == ("US", None), location
    assert resolve("Hilton Resort, Arizona, USA", cities, country_index)["city"] == "Hilton Resort"


def test_state_names_that_are_also_cities(cities, country_index):
    for location in ("New York, USA", "New York, United States", "Washington, DC", "Washington, D.C.",
                     "Washington, DC, USA (Hybrid)", "Washington, DC and Online"):
        result = resolve(location, cities, country_index)
        assert result["value"] == "US" and result["city"] in ("New York", "Washington"), location
    result = resolve("New Brunswick, NJ, USA", cities, country_index)
    assert (result["value"], result["city"]) == ("US", "New Brunswick")


def test_well_known_city_alone(cities, country_index):
    for location, code in (("Madinah", "SA"), ("Padua", "IT"), ("Paris", "FR"), ("Sydney", "AU")):
        result = resolve(location, cities, country_index)
        assert (result["value"], result["status"], result["city"]) == (code, "resolved", location), location


def test_well_known_list_does_not_override_domain(cities, country_index):
    result = resolve("Sydney", cities, country_index, homepage="https://conf.example.ca/")
    assert result["value"] == "CA"


def test_names_shared_by_real_venues_stay_ambiguous(cities, country_index):
    assert resolve("Athens", cities, country_index)["status"] == "ambiguous"
    assert resolve("Vienna", cities, country_index)["status"] == "ambiguous"
    assert resolve("Nowhereville", cities, country_index)["status"] == "unknown"


def test_cities_in_several_countries(cities, country_index):
    result = resolve("Sydney, Paris, Atlanta", cities, country_index)
    assert result["status"] == "ambiguous" and set(result["candidates"]) == {"AU", "FR", "US"}


def test_misspelled_well_known_city(cities, country_index):
    result = resolve("Le Harve and Online", cities, country_index)
    assert (result["value"], result["city"]) == ("FR", "Le Havre")


def test_region_unique_to_one_country(cities, country_index):
    result = resolve("Salvador, Bahia", cities, country_index)
    assert (result["value"], result["method"], result["city"]) == ("BR", "region", "Salvador")
    assert resolve("Selangor", cities, country_index)["value"] == "MY"


def test_online_with_country_has_no_city(cities, country_index):
    for location in ("Virtual, USA", "Online, Vietnam", "Full online", "Virtual Online", "N/A, Cyberspace"):
        result = resolve(location, cities, country_index)
        assert (result["value"], result["city"]) == ("ONLINE", None), location
    result = resolve("Hybrid, USA", cities, country_index)
    assert (result["value"], result["city"]) == ("US", None)


def test_city_expected(country_index):
    from pipeline.normalize.country import city_expected
    assert not city_expected("Arizona, USA", "US", country_index)
    assert not city_expected("Online, USA", "US", country_index)
    assert city_expected("Sydney, New South Wales, Australia", "AU", country_index)
    assert city_expected("Paris, France", "FR", country_index)
    assert city_expected("Nanjing， China", "CN", country_index)


def test_joined_venue_names_are_not_split(cities, country_index):
    result = resolve("Chaminade Resort & Spa, Santa Cruz, California, USA", cities, country_index)
    assert (result["value"], result["city"]) == ("US", "Chaminade Resort & Spa")
    result = resolve("Bogota, Colombia and Tianjin, China (Hybrid)", cities, country_index)
    assert result["status"] == "ambiguous" and set(result["candidates"]) == {"CO", "CN"}


def test_year_is_not_a_postal_code(cities, country_index):
    assert resolve("WACV 2027, Orlando, Florida (USA)", cities, country_index)["city"] == "WACV 2027"
    assert resolve("IL 60606, USA", cities, country_index)["city"] is None


def test_country_named_twice_names_its_city(cities, country_index):
    result = resolve("Luxembourg, Luxembourg", cities, country_index)
    assert (result["value"], result["city"]) == ("LU", "Luxembourg")
