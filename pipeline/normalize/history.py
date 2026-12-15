"""Build the change history of each milestone and count deadline extensions.

Each raw snapshot is an observation of a milestone at the time it was
fetched. Walking the observations in time order gives every change of value.
A change counts as an extension only when the same source moved the same
deadline later. A change that comes from a different source is recorded as a
source change, because two sites disagreeing is not an extension.

History from earlier runs is kept in ``data/state/history.json`` so old raw
files can be removed without losing it.
"""

import json
from pathlib import Path

from .dates import to_utc

EXTENDABLE = ("abstract", "submission", "rebuttal", "camera_ready", "registration")


def observations(cluster):
    """Milestone observations of one edition, grouped by track and type.

    Parameters
    ----------
    cluster
        Candidate records of the edition.

    Returns
    -------
    A dict from ``(track, type)`` to a list of observation dicts with
    ``observed_at``, ``at``, ``source``, ``ref``, ``official``, ``status``,
    ``time_assumed``, ``zone_assumed``, ``url`` and ``previous``.
    """
    grouped = {}
    for candidate in cluster:
        for milestone in candidate["milestones"]:
            key = (milestone["track"], milestone["type"])
            grouped.setdefault(key, []).append({
                "observed_at": candidate["fetched_at"],
                "at": milestone["at"],
                "source": candidate["source"],
                "ref": candidate["ref"],
                "official": candidate["official"],
                "status": milestone["status"],
                "time_assumed": milestone["time_assumed"],
                "zone_assumed": milestone["zone_assumed"],
                "url": candidate.get("source_url"),
                "previous": milestone.get("previous") or [],
                "raw_type": milestone.get("raw_type"),
            })
    for items in grouped.values():
        items.sort(key=lambda item: (item["observed_at"], not item["official"], item["ref"]))
    return grouped


def _later(new, old):
    """Whether one deadline is later than another.

    Parameters
    ----------
    new
        ISO string.
    old
        ISO string.

    Returns
    -------
    True when both parse and ``new`` is after ``old``.
    """
    new_time, old_time = to_utc(new), to_utc(old)
    return bool(new_time and old_time and new_time > old_time)


def timeline(items, milestone_type):
    """Current value and change history of one milestone.

    Parameters
    ----------
    items
        Observations from :func:`observations`, sorted by time.
    milestone_type
        Milestone type, which decides whether moving later is an extension.

    Returns
    -------
    A dict with ``current`` (the chosen observation), ``history`` (list of
    change dicts with ``old``, ``new``, ``detected_at``, ``source`` and
    ``kind``) and ``extended_count``.
    """
    history = []
    latest_by_source = {}
    chosen = None
    for item in items:
        for old in item["previous"]:
            if old != item["at"] and not any(entry["old"] == old and entry["new"] == item["at"] for entry in history):
                history.append({"old": old, "new": item["at"], "detected_at": item["observed_at"],
                                "source": item["source"], "kind": _kind(old, item["at"], milestone_type, True),
                                "reported_by_source": True})
        latest_by_source[item["source"]] = item
        best = max(latest_by_source.values(), key=lambda entry: (entry["official"], entry["observed_at"]))
        if chosen is not None and best["at"] != chosen["at"] and best["at"] and chosen["at"]:
            same_source = best["source"] == chosen["source"]
            history.append({"old": chosen["at"], "new": best["at"], "detected_at": best["observed_at"],
                            "source": best["source"], "kind": _kind(chosen["at"], best["at"], milestone_type, same_source)})
        chosen = best
    extended = sum(1 for entry in history if entry["kind"] == "extended")
    return {"current": chosen, "history": history, "extended_count": extended}


def _kind(old, new, milestone_type, same_source):
    """Classify one change.

    Parameters
    ----------
    old
        Previous ISO value.
    new
        New ISO value.
    milestone_type
        Milestone type.
    same_source
        Whether one source reported both values.

    Returns
    -------
    ``extended``, ``moved_earlier``, ``changed`` or ``source_change``.
    """
    if not same_source:
        return "source_change"
    if _later(new, old):
        return "extended" if milestone_type in EXTENDABLE else "changed"
    if _later(old, new):
        return "moved_earlier"
    return "changed"


def load_state(path):
    """Read stored history.

    Parameters
    ----------
    path
        Path to ``data/state/history.json``.

    Returns
    -------
    A dict from edition id to a dict from ``track/type`` to a list of
    change dicts. Empty when the file is missing.
    """
    path = Path(path)
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def merge_state(stored, computed):
    """Add stored changes that the current raw files no longer show.

    Parameters
    ----------
    stored
        List of change dicts from the state file.
    computed
        List of change dicts from this run.

    Returns
    -------
    The combined list sorted by detection time, without repeats.
    """
    seen = {(entry["old"], entry["new"]) for entry in computed}
    combined = list(computed)
    for entry in stored or []:
        if (entry["old"], entry["new"]) not in seen:
            combined.append(entry)
            seen.add((entry["old"], entry["new"]))
    combined.sort(key=lambda entry: entry["detected_at"])
    return combined
