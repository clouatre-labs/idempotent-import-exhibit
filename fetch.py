"""Download the 24 registered KEV files and add them to data/manifest.json.

Run it only after v0.1.0 is public (METHODOLOGY.md).
"""

import gzip
import hashlib
import json
import time
from datetime import UTC, datetime
from http.client import HTTPException
from urllib.request import urlopen

from replay import REGISTRIES, ROOT, RejectedFile, read_csv, write_json

BASE = "https://raw.githubusercontent.com/cisagov/kev-data"
ATTEMPTS = 5


def download(url):
    for attempt in range(1, ATTEMPTS + 1):
        try:
            with urlopen(url, timeout=60) as response:
                return response.read()
        except (OSError, HTTPException):
            if attempt == ATTEMPTS:
                raise
            time.sleep(2**attempt)


def count_rows(data):
    """Return the row count, or None when replay.py would reject the file."""
    try:
        return len(read_csv(data, REGISTRIES["kev"]["id"])[1])
    except RejectedFile:
        return None


def main(base=BASE, root=ROOT):
    data_dir = root / "data"
    entries = []
    for line in (data_dir / "kev-versions.txt").read_text("utf-8").splitlines():
        committed_at, commit = line.split()
        version_date = committed_at[:10]
        url = f"{base}/{commit}/known_exploited_vulnerabilities.csv"
        data = download(url)
        file = f"kev-{version_date}.csv.gz"
        (data_dir / file).write_bytes(gzip.compress(data, mtime=0))
        entries.append(
            {
                "file": file,
                "commit": commit,
                "url": url,
                "version_date": version_date,
                "sha256": hashlib.sha256(data).hexdigest(),
                "rows": count_rows(data),
                "retrieved_at": datetime.now(UTC).isoformat(timespec="seconds"),
            }
        )
    path = data_dir / "manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    write_json(path, {**manifest, "kev": entries})
    print(f"{len(entries)} files saved")


if __name__ == "__main__":
    main()
