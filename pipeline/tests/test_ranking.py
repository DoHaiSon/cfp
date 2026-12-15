"""Tests for joining series to ranking tables (plan section 4.5)."""

from pipeline.normalize.ranking import load_table, match_series

from .conftest import FIXTURES


def rows():
    return load_table(FIXTURES / "raw" / "rankings" / "ICORE2026.csv")


def test_unique_acronym():
    result = match_series("ICASSP", "IEEE International Conference on Acoustics, Speech and Signal Processing", rows())
    assert (result["rank"], result["match"]) == ("B", "exact_acronym")


def test_shared_acronym_picks_closest_title():
    result = match_series("ICCA", "IEEE International Conference on Control and Automation", rows())
    assert (result["rank"], result["match"]) == ("C", "fuzzy_title")


def test_titles_too_close_are_ambiguous():
    result = match_series("SPC", "International Conference on Signal Processing and Communications", rows())
    assert result["match"] in ("fuzzy_title", "ambiguous")
    close = match_series(None, "Signal Processing Communications Conference International", rows())
    assert close["match"] == "ambiguous"


def test_acronym_with_unrelated_title_is_ambiguous():
    result = match_series("WCNC", "Workshop on Clouds and Networked Computing", rows())
    assert result["match"] == "ambiguous" and result["rank"] is None


def test_no_match():
    result = match_series("ZZZ", "Completely Unrelated Meeting", rows())
    assert result["match"] == "none"


def test_override_rank_and_none():
    assert match_series("ZZZ", "x", rows(), override={"rank": "A*"})["rank"] == "A*"
    assert match_series("ICASSP", "x", rows(), override="none")["rank"] is None
    pointed = match_series("ICCA", "x", rows(), override={"title": "International Conference on Computer Applications"})
    assert (pointed["rank"], pointed["match"]) == ("Unranked", "override")
