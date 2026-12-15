"""Regression test on the real EDAS RSS feed (plan section 4.9).

The plan measured 228 events after merging the EDAS file that existed when it
was written. The feed changes over time, so the test reads the oldest
snapshot in ``data/raw/edas/rss/`` and compares with the count recorded for
that snapshot in ``EXPECTED``. A snapshot without a recorded count only checks
that nothing is lost. The test is skipped until the fetch workflow has stored
a snapshot.
"""

import shutil
from pathlib import Path

import pytest

from pipeline.adapters import edas_rss
from pipeline.normalize import build

from .conftest import REPO, TAXONOMY

SNAPSHOTS = REPO / "data" / "raw" / "edas" / "rss"
# Snapshot file name to the number of events after merging, measured by hand.
# 2026-12-15: 231 events before the 14 journals of the feed were left out.
EXPECTED = {"2026-12-15.xml": 217}
PLAN_COUNT = 228


def oldest_snapshot():
    files = sorted(SNAPSHOTS.glob("*.xml")) if SNAPSHOTS.exists() else []
    return files[0] if files else None


@pytest.mark.skipif(oldest_snapshot() is None, reason="no EDAS RSS snapshot in data/raw/edas/rss yet")
def test_edas_snapshot_merges_to_expected_count(tmp_path):
    snapshot = oldest_snapshot()
    data = tmp_path / "data"
    (data / "raw" / "edas").mkdir(parents=True)
    shutil.copytree(TAXONOMY, data / "taxonomy")
    edas_rss.convert_file(snapshot, data / "raw" / "edas")
    result = build.run(tmp_path, generated_at="2026-12-15T00:00:00Z")
    coverage = result["coverage"]
    assert coverage["missing"] == []
    events = len(result["index"]["editions"]) + sum(
        1 for entry in result["queue"]["items"] if entry["kind"] == "unparsed_record")
    expected = EXPECTED.get(snapshot.name)
    if expected is not None:
        assert events == expected
