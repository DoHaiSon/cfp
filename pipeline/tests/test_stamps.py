"""The "Updated" date and the commit moves only with new data."""

import json
import subprocess

from pipeline.normalize import build, stamps

FIRST = "2026-12-15T00:00:00Z"
SECOND = "2026-12-15T00:05:00Z"
THIRD = "2026-12-15T00:10:00Z"


def _index(root):
    return json.loads((root / "data" / "public" / "index.json").read_text(encoding="utf-8"))


def _git(root, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.org", *args],
                   cwd=root, check=True, capture_output=True)


def _commit_outputs(root, message):
    _git(root, "add", "-A", "data")
    _git(root, "commit", "-q", "-m", message)


def _stage_outputs(root):
    _git(root, "add", *stamps.OUTPUT_DIRS)


def test_first_run_sets_the_date_to_the_run_time(fixture_root):
    result = build.run(fixture_root, generated_at=FIRST)
    assert result["index"]["data_updated_at"] == FIRST
    assert _index(fixture_root)["data_updated_at"] == FIRST


def test_run_with_the_same_data_keeps_the_date(fixture_root):
    build.run(fixture_root, generated_at=FIRST)
    result = build.run(fixture_root, generated_at=SECOND)
    assert result["index"]["generated_at"] == SECOND
    assert result["index"]["data_updated_at"] == FIRST
    assert _index(fixture_root)["data_updated_at"] == FIRST


def test_changed_content_moves_the_date(fixture_root):
    build.run(fixture_root, generated_at=FIRST)
    # The published files differ from what this run writes, as after new data.
    public = fixture_root / "data" / "public"
    detail = next((public / "editions").glob("*.json"))
    value = json.loads(detail.read_text(encoding="utf-8"))
    value["name"] = "Old name"
    detail.write_text(json.dumps(value), encoding="utf-8")
    result = build.run(fixture_root, generated_at=SECOND)
    assert result["index"]["data_updated_at"] == SECOND


def test_changed_ranking_or_topic_list_moves_the_date(fixture_root):
    build.run(fixture_root, generated_at=FIRST)
    topics_path = fixture_root / "data" / "public" / "topics.json"
    topics = json.loads(topics_path.read_text(encoding="utf-8"))
    topics["topics"] = topics["topics"][1:]
    topics_path.write_text(json.dumps(topics), encoding="utf-8")
    assert build.run(fixture_root, generated_at=SECOND)["index"]["data_updated_at"] == SECOND
    build.run(fixture_root, generated_at=THIRD)
    rankings_path = fixture_root / "data" / "public" / "rankings.json"
    rankings = json.loads(rankings_path.read_text(encoding="utf-8"))
    rankings["sources"] = []
    rankings_path.write_text(json.dumps(rankings), encoding="utf-8")
    assert build.run(fixture_root, generated_at="2026-12-15T00:15:00Z")["index"]["data_updated_at"] == \
        "2026-12-15T00:15:00Z"


def test_index_without_the_field_carries_its_run_time(fixture_root):
    build.run(fixture_root, generated_at=FIRST)
    path = fixture_root / "data" / "public" / "index.json"
    index = _index(fixture_root)
    del index["data_updated_at"]
    path.write_text(json.dumps(index), encoding="utf-8")
    assert build.run(fixture_root, generated_at=SECOND)["index"]["data_updated_at"] == FIRST


def test_hash_ignores_run_times_only():
    index = {"generated_at": FIRST, "data_updated_at": FIRST, "editions": [{"id": "a-2027"}]}
    details = {"a-2027": {"id": "a-2027", "name": "A"}}
    base = stamps.published_hash(index, {"generated_at": FIRST}, {"generated_at": FIRST}, details)
    later = stamps.published_hash(dict(index, generated_at=SECOND, data_updated_at=SECOND),
                                  {"generated_at": SECOND}, {"generated_at": SECOND}, details)
    assert base == later
    renamed = stamps.published_hash(index, {"generated_at": FIRST}, {"generated_at": FIRST},
                                    {"a-2027": {"id": "a-2027", "name": "B"}})
    assert renamed != base
    more = stamps.published_hash(index, {"generated_at": FIRST}, {"generated_at": FIRST},
                                 dict(details, **{"b-2027": {"id": "b-2027"}}))
    assert more != base


def test_rerun_with_no_new_data_commits_nothing(fixture_root):
    _git(fixture_root, "init", "-q")
    build.run(fixture_root, generated_at=FIRST)
    _commit_outputs(fixture_root, "first run")
    build.run(fixture_root, generated_at=SECOND)
    _stage_outputs(fixture_root)
    # The files do change (run times, the review queue's "new" marks)...
    listing = subprocess.run(["git", "diff", "--cached", "--name-only"], cwd=fixture_root,
                             capture_output=True, text=True, check=True).stdout
    assert "data/public/index.json" in listing
    # ...but not in their data.
    assert stamps.staged_data_changed(fixture_root) == (False, [])


def test_new_data_is_committed(fixture_root):
    _git(fixture_root, "init", "-q")
    build.run(fixture_root, generated_at=FIRST)
    _commit_outputs(fixture_root, "first run")
    # One raw file less: some edition goes away or loses a record.
    raw_files = sorted(path for path in (fixture_root / "data" / "raw").rglob("*") if path.is_file())
    raw_files[0].unlink()
    result = build.run(fixture_root, generated_at=SECOND)
    _stage_outputs(fixture_root)
    changed, paths = stamps.staged_data_changed(fixture_root)
    assert changed and paths
    assert result["index"]["data_updated_at"] == SECOND


def test_queue_new_marks_are_not_data():
    old = json.dumps({"generated_at": FIRST, "items": [{"id": "x", "new": True}]})
    new = json.dumps({"generated_at": SECOND, "items": [{"id": "x", "new": False}]})
    assert stamps._comparable("data/review/queue.json", old) == stamps._comparable("data/review/queue.json", new)
    other = json.dumps({"generated_at": SECOND, "items": [{"id": "y", "new": False}]})
    assert stamps._comparable("data/review/queue.json", old) != stamps._comparable("data/review/queue.json", other)


def test_main_prints_the_verdict(fixture_root, capsys):
    _git(fixture_root, "init", "-q")
    build.run(fixture_root, generated_at=FIRST)
    _commit_outputs(fixture_root, "first run")
    build.run(fixture_root, generated_at=SECOND)
    _stage_outputs(fixture_root)
    stamps.main([str(fixture_root)])
    assert capsys.readouterr().out.strip() == "unchanged"
