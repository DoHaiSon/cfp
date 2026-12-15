"""Download the GeoNames ``cities15000`` table into ``data/cache``.

GeoNames data is licensed CC BY 4.0 (https://www.geonames.org/). The file is
not kept in git. The normalize workflow caches it between runs.

Usage::

    python -m pipeline.fetch_geonames
"""

import sys
import urllib.request
from pathlib import Path

URL = "https://download.geonames.org/export/dump/cities15000.zip"
TARGET = Path(__file__).resolve().parents[1] / "data" / "cache" / "cities15000.zip"


def main():
    """Download the file unless it is already present.

    Returns
    -------
    Exit code, 0 on success or when the file exists.
    """
    if TARGET.exists() and TARGET.stat().st_size > 100_000:
        print(f"{TARGET} already present")
        return 0
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(URL, headers={"User-Agent": "cfp-tracker/1.0"})
    with urllib.request.urlopen(request, timeout=120) as response:
        TARGET.write_bytes(response.read())
    print(f"saved {TARGET} ({TARGET.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
