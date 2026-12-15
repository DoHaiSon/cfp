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
