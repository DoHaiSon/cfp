"""Command line entry point: ``python -m pipeline.normalize``."""

import argparse
import json
import os
import sys
from pathlib import Path

from .build import run

ROOT = Path(__file__).resolve().parents[2]


def main(argv=None):
    """Run the normalization and print a short summary.

    Parameters
    ----------
    argv
        Command line arguments, defaults to ``sys.argv[1:]``.

    Returns
    -------
    Exit code 0, or 1 when a raw record is missing from every output.
    """
    parser = argparse.ArgumentParser(description="Normalize raw CFP data into data/public")
    parser.add_argument("--root", default=str(ROOT), help="repository root")
    parser.add_argument("--geonames", default=str(ROOT / "data" / "cache" / "cities15000.zip"),
                        help="GeoNames cities15000 file (zip or txt)")
    parser.add_argument("--generated-at", default=None, help="fixed ISO time for reproducible output")
    args = parser.parse_args(argv)
    result = run(args.root, generated_at=args.generated_at, geonames=args.geonames)
    coverage = result["coverage"]
    print(json.dumps({key: value for key, value in coverage.items() if key != "missing"}, indent=2))
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        with open(summary_path, "a", encoding="utf-8") as handle:
            handle.write(result["quality"])
    for metric in result["metrics"]:
        if not metric["ok"]:
            print(f"::warning::{metric['label']} crossed its limit")
    if coverage["missing"]:
        print("Raw records missing from every output: " + ", ".join(coverage["missing"][:20]), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
