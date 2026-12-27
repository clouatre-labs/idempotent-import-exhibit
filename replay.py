"""Replay registry versions through four import strategies and count what differs.

Reads data/manifest.json, writes results/analysis.json. No network, no dependency.
"""

import csv
import gzip
import io
import json
import sqlite3
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STRATEGIES = ("ignore", "upsert", "sync", "snapshot")
REGISTRIES = {
    "opc": {
        "id": "NO_PERMIS",
        "sync_key": [
            "NO_PERMIS",
            "ETABLISSEMENT_APP",
            "ETABLISSEMENT_NO",
            "ETABLISSEMENT_CODE_POSTAL",
        ],
    },
    "kev": {"id": "cveID", "sync_key": ["cveID"]},
}
RANSOMWARE = "knownRansomwareCampaignUse"
csv.field_size_limit(2**31 - 1)  # The default would reject a valid long field.


class RejectedFile(ValueError):
    """The file breaks a registered reading rule (METHODOLOGY.md, rule 1)."""


def read_csv(data, id_column):
    """Return the header and the non-blank rows, or raise RejectedFile."""
    try:
        text = io.StringIO(data.decode("utf-8-sig"), newline="")
        lines = [line for line in csv.reader(text, strict=True) if line]
    except UnicodeDecodeError:
        raise RejectedFile("not valid UTF-8") from None
    except csv.Error:
        raise RejectedFile("not strict CSV") from None
    if not lines or id_column not in lines[0]:
        raise RejectedFile(f"no {id_column} column")
    header, *rows = lines
    for number, row in enumerate(rows, start=1):
        if len(row) != len(header):
            raise RejectedFile(
                f"data row {number} has {len(row)} fields, the header has {len(header)}"
            )
    return header, rows


def read_registry(entries, id_column, data_dir):
    """Read every file; keep the columns present in all accepted files."""
    accepted, rejected = [], []
    for entry in entries:
        data = gzip.decompress((data_dir / entry["file"]).read_bytes())
        try:
            accepted.append((entry["version_date"], *read_csv(data, id_column)))
        except RejectedFile as error:
            rejected.append(
                {"version_date": entry["version_date"], "reason": str(error)}
            )
    if not accepted:
        raise ValueError("every file was rejected")
    headers = [header for _, header, _ in accepted]
    columns = [name for name in headers[-1] if all(name in h for h in headers)]
    versions = []
    for version_date, header, rows in accepted:
        positions = [header.index(name) for name in columns]
        versions.append((version_date, [tuple(r[p] for p in positions) for r in rows]))
    excluded = sorted({name for h in headers for name in h} - set(columns))
    return columns, excluded, versions, rejected


def quoted(names):
    return ", ".join('"' + name.replace('"', '""') + '"' for name in names)


def create_table(db, columns, key):
    fields = ", ".join(f"{quoted([name])} TEXT NOT NULL" for name in columns)
    unique = f", UNIQUE ({quoted(key)})" if key else ""
    db.execute(f"CREATE TABLE registry ({fields}{unique})")


def load(db, strategy, columns, key, rows):
    """Import one file in one transaction."""
    values = f"VALUES ({', '.join('?' * len(columns))})"
    insert = f"INSERT INTO registry {values}"
    db.execute("BEGIN")
    try:
        if strategy == "snapshot":
            db.execute("DELETE FROM registry")
            db.executemany(insert, rows)
        elif strategy == "ignore":
            db.executemany(f"{insert} ON CONFLICT ({quoted(key)}) DO NOTHING", rows)
        else:
            update = ", ".join(
                f"{quoted([c])} = excluded.{quoted([c])}" for c in columns
            )
            db.executemany(
                f"{insert} ON CONFLICT ({quoted(key)}) DO UPDATE SET {update}",
                rows,
            )
        if strategy == "sync":
            db.execute("CREATE TEMP TABLE source AS SELECT * FROM registry LIMIT 0")
            db.executemany(f"INSERT INTO source {values}", rows)
            db.execute(
                f"DELETE FROM registry WHERE ({quoted(key)}) NOT IN "
                f"(SELECT {quoted(key)} FROM source)"
            )
            db.execute("DROP TABLE source")
        db.execute("COMMIT")
    except BaseException:
        db.execute("ROLLBACK")
        raise


def score(stored, source, id_index):
    """Compare full rows as multisets."""
    listed = {row[id_index] for row in source}
    extra = Counter(stored) - Counter(source)
    stale = sum(count for row, count in extra.items() if row[id_index] in listed)
    return {
        "rows": len(stored),
        "missing": (Counter(source) - Counter(stored)).total(),
        "stale": stale,
        "delisted": extra.total() - stale,
    }


def replay(strategy, registry, columns, versions):
    """Load the versions in order; return the score of each load and the final rows."""
    key = {"sync": registry["sync_key"], "snapshot": []}.get(strategy, [registry["id"]])
    db = sqlite3.connect(":memory:", isolation_level=None)
    create_table(db, columns, key)
    loads, stored = [], []
    for version_date, rows in versions:
        load(db, strategy, columns, key, rows)
        stored = db.execute("SELECT * FROM registry").fetchall()
        counts = score(stored, rows, columns.index(registry["id"]))
        loads.append({"version_date": version_date, **counts})
    db.close()
    return loads, stored


def analyse(registry, entries, runs, data_dir):
    """Replay each run; return the analysis part and the final rows by run and strategy."""
    columns, excluded, versions, rejected = read_registry(
        entries, registry["id"], data_dir
    )
    id_index = columns.index(registry["id"])
    part = {
        "columns": columns,
        "columns_excluded": excluded,
        "versions": [
            {
                "version_date": version_date,
                "rows": len(rows),
                "distinct_ids": len({row[id_index] for row in rows}),
            }
            for version_date, rows in versions
        ],
        "runs": {},
    }
    stored = {}
    for run, count in runs.items():
        part["runs"][run] = {}
        for strategy in STRATEGIES:
            loads, final = replay(strategy, registry, columns, versions[-count:])
            part["runs"][run][strategy] = loads
            stored[run, strategy] = final
    return part, versions, rejected, stored


def outdated_ransomware_cves(columns, stored, source):
    """Count listed CVEs whose stored ransomware value is not in the last file."""
    if RANSOMWARE not in columns:
        return None
    cve, value = columns.index("cveID"), columns.index(RANSOMWARE)
    current = {}
    for row in source:
        current.setdefault(row[cve], set()).add(row[value])
    return sum(
        row[cve] in current and row[value] not in current[row[cve]] for row in stored
    )


def matches(load):
    return load["missing"] == load["stale"] == load["delisted"] == 0


def analyse_opc(entries, data_dir):
    runs = {"one_file": 1, "last_pair": 2, "all_versions": len(entries)}
    part, _, rejected, _ = analyse(REGISTRIES["opc"], entries, runs, data_dir)
    if rejected:
        raise ValueError(f"OPC file rejected: {rejected}")
    return part


def analyse_kev(entries, data_dir):
    """Part 2. Stop if the list is not the registered one, or if H0 fails."""
    lines = (data_dir / "kev-versions.txt").read_text(encoding="utf-8").splitlines()
    if [entry["commit"] for entry in entries] != [line.split()[1] for line in lines]:
        sys.exit("Part 2 not run: the KEV files do not match kev-versions.txt")
    runs = {"all_versions": len(entries)}
    part, versions, rejected, stored = analyse(
        REGISTRIES["kev"], entries, runs, data_dir
    )
    if not all(matches(load) for load in part["runs"]["all_versions"]["snapshot"]):
        sys.exit("H0 fails: snapshot differs from the source. No Part 2 result.")
    part["rejected"] = rejected
    part["ignore_outdated_ransomware_cves"] = outdated_ransomware_cves(
        part["columns"], stored["all_versions", "ignore"], versions[-1][1]
    )
    return part


def write_json(path, value):
    text = json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False) + "\n"
    path.write_text(text, encoding="utf-8", newline="\n")


def print_summary(analysis):
    print("registry run           strategy  missing  stale  delisted")
    for name, part in analysis.items():
        for run, strategies in part["runs"].items():
            for strategy, loads in strategies.items():
                last = loads[-1]
                print(
                    f"{name:8} {run:13} {strategy:8} {last['missing']:8,}"
                    f" {last['stale']:6,} {last['delisted']:9,}"
                )
    if "kev" in analysis:
        loads = analysis["kev"]["runs"]["all_versions"]
        h1 = all(matches(load) for load in loads["sync"])
        h2 = loads["ignore"][-1]["stale"] > 0
        print(
            f"H0 holds. H1 {'holds' if h1 else 'fails'}. H2 {'holds' if h2 else 'fails'}."
        )


def main(root=ROOT):
    data_dir = root / "data"
    manifest = json.loads((data_dir / "manifest.json").read_text(encoding="utf-8"))
    analysis = {"opc": analyse_opc(manifest["opc"], data_dir)}
    if "kev" in manifest:
        analysis["kev"] = analyse_kev(manifest["kev"], data_dir)
    write_json(root / "results" / "analysis.json", analysis)
    print_summary(analysis)


if __name__ == "__main__":
    main()
