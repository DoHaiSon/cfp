"""Shared helpers for the pipeline tests."""

import shutil
from pathlib import Path

import pytest

from pipeline.normalize import country, build
from pipeline.normalize.extract import extract
from pipeline.normalize.topics import Taxonomy

REPO = Path(__file__).resolve().parents[2]
FIXTURES = Path(__file__).resolve().parent / "fixtures"
TAXONOMY = REPO / "data" / "taxonomy"


def candidate(source="edas", official=True, **fields):
    """Candidate record built through the real extract step.

    Parameters
    ----------
    source
        Source name.
    official
        Whether the source counts as official.
    **fields
        Raw record fields.

    Returns
    -------
    The candidate dict.
    """
    raw = {"schema": "cfp.raw/1", "source": source, "fetched_at": "2026-12-01T00:00:00Z"}
    raw.update(fields)
    return extract(raw, {"official": official})


@pytest.fixture(scope="session")
def cities():
    """City table from the seed file."""
    return country.load_city_table(None, TAXONOMY / "cities_seed.tsv",
                                   build.load_yaml(TAXONOMY / "well_known_cities.yaml", {}))


@pytest.fixture(scope="session")
def country_index():
    """Country name index with the repository aliases."""
    return country.build_country_index(build.load_yaml(TAXONOMY / "country_aliases.yaml", {}))


@pytest.fixture(scope="session")
def taxonomy():
    """Topic taxonomy of the repository."""
    return Taxonomy(build.load_yaml(TAXONOMY / "topics.yaml", []),
                    build.load_yaml(TAXONOMY / "source_topic_map.yaml", {}),
                    build.load_yaml(TAXONOMY / "for_topic_map.yaml", {}),
                    build.load_yaml(TAXONOMY / "topic_fallback.yaml", {}),
                    build.load_yaml(TAXONOMY / "source_label_rules.yaml", {}))


@pytest.fixture()
def fixture_root(tmp_path):
    """A repository copy with the fixture raw data and the real taxonomy."""
    data = tmp_path / "data"
    data.mkdir()
    shutil.copytree(TAXONOMY, data / "taxonomy")
    shutil.copytree(FIXTURES / "raw", data / "raw")
    shutil.copytree(FIXTURES / "overrides", data / "overrides")
    return tmp_path


@pytest.fixture()
def fixture_run(fixture_root):
    """Result of a full pipeline run over the fixture data."""
    result = build.run(fixture_root, generated_at="2026-12-15T00:00:00Z")
    result["root"] = fixture_root
    return result
