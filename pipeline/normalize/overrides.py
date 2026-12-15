"""Read reviewer corrections from ``data/overrides/*.yaml`` (section 4.7).

Every file holds a list of entries. Four shapes are understood::

    # Set fields of one edition, found by edition id or by a source ref.
    - edition: edas:36063
      country: TR
      city: Istanbul
      topics: [control, robotics]
      publisher: IEEE
      kind: conference
      parent_id: icassp-2027

    # Decide how a series joins a ranking table.
    - series: icca
      ranking:
        ICORE2026: {acronym: ICCA, title: International Conference on Control and Automation}
        CORE2023: none

    # Mark two source records as the same edition, or as different ones.
    - same: [edas:36063, wikicfp:190012]
    - different: [edas:36063, wikicfp:190013]

    # Clear a flag that a rule set by mistake.
    - edition: icca-2026
      clear_flags: [test_or_mockup]

Overrides are applied before every automatic rule.
"""

from pathlib import Path

import yaml

EDITION_FIELDS = ("country", "city", "topics", "publisher", "kind", "parent_id", "homepage",
                  "start", "end", "name", "series_id", "clear_flags", "acronym", "year", "location")


def load_overrides(folder):
    """Load and sort every override entry.

    Parameters
    ----------
    folder
        Path to ``data/overrides``.

    Returns
    -------
    A dict with ``editions`` (dict from edition id or source ref to fields),
    ``series`` (dict from series id to a dict from ranking table to
    decision), ``same`` and ``different`` (lists of ref pairs) and ``errors``
    (list of messages about entries that were not understood).
    """
    result = {"editions": {}, "series": {}, "same": [], "different": [], "errors": []}
    for path in sorted(Path(folder).glob("*.y*ml")):
        try:
            entries = yaml.safe_load(path.read_text(encoding="utf-8")) or []
        except yaml.YAMLError as error:
            result["errors"].append(f"{path.name}: {error}")
            continue
        if not isinstance(entries, list):
            result["errors"].append(f"{path.name}: the file must hold a list of entries")
            continue
        for number, entry in enumerate(entries, start=1):
            if not isinstance(entry, dict):
                result["errors"].append(f"{path.name} entry {number}: not a mapping")
                continue
            if "edition" in entry:
                fields = {key: value for key, value in entry.items() if key in EDITION_FIELDS}
                unknown = sorted(set(entry) - set(EDITION_FIELDS) - {"edition", "note"})
                if unknown:
                    result["errors"].append(f"{path.name} entry {number}: unknown fields {unknown}")
                result["editions"].setdefault(str(entry["edition"]), {}).update(fields)
            elif "series" in entry:
                ranking = entry.get("ranking") or {}
                result["series"].setdefault(str(entry["series"]), {}).update(
                    {str(key): value for key, value in ranking.items()})
            elif "same" in entry or "different" in entry:
                key = "same" if "same" in entry else "different"
                refs = [str(ref) for ref in entry[key] or []]
                for left, right in zip(refs, refs[1:]):
                    result[key].append((left, right))
            else:
                result["errors"].append(f"{path.name} entry {number}: no edition, series, same or different key")
    return result


def edition_override(overrides, edition_id, refs):
    """Merged reviewer fields for one edition.

    Parameters
    ----------
    overrides
        Output of :func:`load_overrides`.
    edition_id
        Edition id.
    refs
        Source refs of the edition's records.

    Returns
    -------
    A dict of fields. Entries keyed by a source ref are applied first and an
    entry keyed by the edition id wins over them.
    """
    fields = {}
    for ref in sorted(refs):
        fields.update(overrides["editions"].get(ref, {}))
    fields.update(overrides["editions"].get(edition_id, {}))
    return fields
