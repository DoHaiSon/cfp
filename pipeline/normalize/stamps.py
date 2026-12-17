"""Telling new data from a new run time.

Every normalization writes its run time (``generated_at``) into the outputs,
so the outputs change on every run even when no edition, ranking or topic
did. Two things here keep that run time from reaching the site's visitors:

``data_updated_at``
    The time the published data last changed, written into ``index.json``
    beside ``generated_at``. :func:`data_updated_at` keeps the last value
    when the published content is the same as in ``data/public`` before the
    run, and takes the run time when it differs. The site's "Updated" date
    reads this field.

``python -m pipeline.normalize.stamps``
    Run by the Normalize workflow after ``git add``. It prints ``changed``
    when the staged outputs differ from the last commit in more than run
    times, and ``unchanged`` otherwise, and the workflow commits nothing in
    that case. A failed run never gets this far, so it commits nothing
    either.
"""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

# Top-level keys that hold the time of a run, not data.
RUN_STAMP_KEYS = ("generated_at", "data_updated_at", "data_generated_at")

# Folders the Normalize workflow commits.
OUTPUT_DIRS = ("data/public", "data/state", "data/review")

# Reports written from the other outputs, with the run time in their text.
# They change with the run time alone, so they never decide a commit, and
# they are committed with the outputs they are written from.
REPORTS = ("data/review/quality.md", "data/review/issue.md", "data/review/audit.json")


def strip_stamps(value):
    """``value`` without its run-time keys when it is a dict."""
    if not isinstance(value, dict):
        return value
    return {key: item for key, item in value.items() if key not in RUN_STAMP_KEYS}


def _canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def published_hash(index, rankings, topics, details):
    """SHA-256 of the published content, run times left out.

    Parameters
    ----------
    index, rankings, topics
        Contents of ``index.json``, ``rankings.json`` and ``topics.json``
        (``None`` for a missing file).
    details
        Edition id to the content of ``editions/<id>.json``.

    Returns
    -------
    A hex digest. The same data gives the same digest whether it comes from
    the normalization or from the files it wrote.
    """
    digest = hashlib.sha256()
    for name, value in (("index", index), ("rankings", rankings), ("topics", topics)):
        digest.update(f"{name}\0{_canonical(strip_stamps(value))}\n".encode("utf-8"))
    for edition_id in sorted(details):
        digest.update(f"edition:{edition_id}\0{_canonical(strip_stamps(details[edition_id]))}\n".encode("utf-8"))
    return digest.hexdigest()


def _read_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def load_published(public_dir):
    """The published content in ``public_dir``, or ``None`` without an index.

    Returns
    -------
    A tuple ``(index, rankings, topics, details)`` as
    :func:`published_hash` takes it.
    """
    public_dir = Path(public_dir)
    index = _read_json(public_dir / "index.json")
    if not isinstance(index, dict):
        return None
    details = {}
    editions_dir = public_dir / "editions"
    if editions_dir.is_dir():
        for path in sorted(editions_dir.glob("*.json")):
            details[path.stem] = _read_json(path)
    return index, _read_json(public_dir / "rankings.json"), _read_json(public_dir / "topics.json"), details


def data_updated_at(public_dir, new_hash, generated_at):
    """Time the published data last changed.

    Parameters
    ----------
    public_dir
        ``data/public`` as it was before this run writes it.
    new_hash
        :func:`published_hash` of this run's content.
    generated_at
        This run's time.

    Returns
    -------
    The ``data_updated_at`` of the last index (or its ``generated_at`` when
    it has none) when the content is unchanged, else ``generated_at``.
    """
    previous = load_published(public_dir)
    if previous is None or published_hash(*previous) != new_hash:
        return generated_at
    index = previous[0]
    return index.get("data_updated_at") or index.get("generated_at") or generated_at


def _comparable(path, text):
    """The part of an output file that is data, for comparing two versions."""
    if not path.endswith(".json"):
        return text
    try:
        value = json.loads(text)
    except ValueError:
        return text
    value = strip_stamps(value)
    # The review queue marks an entry "new" against the queue of the last
    # run, so the mark flips on a second run with the same data.
    if path == "data/review/queue.json" and isinstance(value, dict) and isinstance(value.get("items"), list):
        value = dict(value, items=[strip_new(item) for item in value["items"]])
    return _canonical(value)


def strip_new(item):
    """A review queue entry without its ``new`` mark."""
    return {key: val for key, val in item.items() if key != "new"} if isinstance(item, dict) else item


def _git(root, *args):
    result = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=True)
    return result.stdout


def staged_data_changed(root, base="HEAD"):
    """Whether the staged outputs differ from ``base`` in more than run times.

    Parameters
    ----------
    root
        Repository root, with the outputs staged (``git add``).
    base
        Commit to compare with.

    Returns
    -------
    ``(changed, paths)``: true and the paths whose data changed, or false
    and an empty list when only run times and the reports changed.
    """
    listing = _git(root, "diff", "--cached", "--name-status", "--no-renames", base, "--", *OUTPUT_DIRS)
    changed = []
    for line in listing.splitlines():
        status, _, path = line.partition("\t")
        if not path or path in REPORTS:
            continue
        if status != "M":
            changed.append(path)
            continue
        old = _git(root, "show", f"{base}:{path}")
        new = _git(root, "show", f":{path}")
        if _comparable(path, old) != _comparable(path, new):
            changed.append(path)
    return bool(changed), changed


def main(argv=None):
    """Print ``changed`` or ``unchanged`` for the staged outputs."""
    argv = sys.argv[1:] if argv is None else argv
    root = Path(argv[0]) if argv else Path.cwd()
    changed, paths = staged_data_changed(root)
    if changed:
        shown = ", ".join(paths[:5]) + (f" and {len(paths) - 5} more" if len(paths) > 5 else "")
        print(f"data changed in {shown}", file=sys.stderr)
    else:
        print("only run times changed", file=sys.stderr)
    print("changed" if changed else "unchanged")
    return 0


if __name__ == "__main__":
    sys.exit(main())
