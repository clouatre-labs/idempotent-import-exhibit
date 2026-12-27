"""Check data/ against its manifest and results/analysis.json against both."""

import gzip
import hashlib
import json
import sys
from itertools import pairwise

from replay import REGISTRIES, ROOT, STRATEGIES, RejectedFile, read_csv

OPC_FIELDS = {"file", "url", "version_date", "sha256", "rows"}
ENTRY_FIELDS = {"opc": OPC_FIELDS, "kev": OPC_FIELDS | {"commit", "retrieved_at"}}
PART_FIELDS = {"columns", "columns_excluded", "versions", "runs"}
KEV_FIELDS = PART_FIELDS | {"rejected", "ignore_outdated_ransomware_cves"}
RUNS = {
    "opc": {"one_file": 1, "last_pair": 2, "all_versions": 9},
    "kev": {"all_versions": 24},
}
COUNTS = {"rows", "missing", "stale", "delisted"}


def check(condition, message):
    if not condition:
        sys.exit(f"FAIL {message}")


def is_count(value):
    return type(value) is int and value >= 0


def check_file(name, entry):
    data = gzip.decompress((ROOT / "data" / entry["file"]).read_bytes())
    check(hashlib.sha256(data).hexdigest() == entry["sha256"], f"{entry['file']}: hash")
    try:
        rows = len(read_csv(data, REGISTRIES[name]["id"])[1])
    except RejectedFile:
        rows = None
    check(rows == entry["rows"], f"{entry['file']}: row count")


def check_versions_file(entry):
    data = (ROOT / "data" / entry["file"]).read_bytes()
    check(set(entry) == {"file", "url", "sha256", "rows"}, "kev_versions: fields")
    check(hashlib.sha256(data).hexdigest() == entry["sha256"], "kev-versions.txt: hash")
    lines = [line.split() for line in data.decode().splitlines()]
    months = [committed_at[:7] for committed_at, _ in lines]
    check(len(lines) == entry["rows"] == 24, "kev-versions.txt: 24 lines")
    check(months == sorted(set(months)), "kev-versions.txt: one line per month")
    check(len({commit for _, commit in lines}) == 24, "kev-versions.txt: commits")


def check_part(name, part, entries):
    check(
        set(part) == (KEV_FIELDS if name == "kev" else PART_FIELDS), f"{name}: fields"
    )
    rows = {e["version_date"]: e["rows"] for e in entries if e["rows"] is not None}
    for version in part["versions"]:
        check(
            set(version) == {"version_date", "rows", "distinct_ids"}, f"{name}: version"
        )
        check(is_count(version["distinct_ids"]), f"{name}: distinct_ids")
    found = {v["version_date"]: v["rows"] for v in part["versions"]}
    check(found == rows, f"{name}: versions differ from the manifest")
    if name == "kev":
        rejected = [r["version_date"] for r in part["rejected"]]
        expected = [e["version_date"] for e in entries if e["rows"] is None]
        check(rejected == expected, "kev: rejected files")
        outdated = part["ignore_outdated_ransomware_cves"]
        check(outdated is None or is_count(outdated), "kev: ransomware count")
    check(set(part["runs"]) == set(RUNS[name]), f"{name}: runs")
    for run, strategies in part["runs"].items():
        check(set(strategies) == set(STRATEGIES), f"{name} {run}: strategies")
        for strategy, loads in strategies.items():
            where = f"{name} {run} {strategy}"
            dates = [load["version_date"] for load in loads]
            check(dates == list(rows)[-RUNS[name][run] :], f"{where}: loads")
            for load in loads:
                check(set(load) == COUNTS | {"version_date"}, f"{where}: fields")
                check(all(is_count(load[c]) for c in COUNTS), f"{where}: counts")
                source = (
                    load["rows"] - load["stale"] - load["delisted"] + load["missing"]
                )
                check(source == rows[load["version_date"]], f"{where}: balance")


def main():
    manifest = json.loads((ROOT / "data/manifest.json").read_text("utf-8"))
    analysis = json.loads((ROOT / "results/analysis.json").read_text("utf-8"))
    registries = set(manifest) - {"kev_versions"}
    check(registries in ({"opc"}, {"opc", "kev"}), "manifest: fields")
    check(set(analysis) == registries, "analysis and manifest: registries")
    check_versions_file(manifest["kev_versions"])
    listed = {"manifest.json", manifest["kev_versions"]["file"]}
    for name in sorted(registries):
        entries = manifest[name]
        check(len(entries) == RUNS[name]["all_versions"], f"{name}: number of files")
        check(
            all(set(e) == ENTRY_FIELDS[name] for e in entries), f"{name}: entry fields"
        )
        dates = [entry["version_date"] for entry in entries]
        check(all(a < b for a, b in pairwise(dates)), f"{name}: date order")
        listed |= {entry["file"] for entry in entries}
        for entry in entries:
            check_file(name, entry)
        check_part(name, analysis[name], entries)
    check({p.name for p in (ROOT / "data").iterdir()} == listed, "data/: file list")
    print(f"OK: {len(listed)} files in data/, analysis.json matches the manifest")


if __name__ == "__main__":
    main()
