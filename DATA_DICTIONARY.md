# Data Dictionary

`validate_schema.py` enforces the two JSON formats below. Run `uv run python validate_schema.py` before every pull request.

## data/

| File | Content |
|---|---|
| `opc-YYYY-MM-DD.csv.gz` | One version of the OPC list, dated by its last-modified date (HTTP header for archived files, portal metadata for 2026-12-27). Unmodified apart from compression |
| `kev-versions.txt` | The 24 registered commits, one per line: commit time in UTC, then commit hash |
| `kev-YYYY-MM-DD.csv.gz` | One version of the KEV catalog, dated by its commit. Absent until Part 2 is run |
| `manifest.json` | Origin, hash and row count of every file above |

## data/manifest.json

`opc` and `kev` are lists in load order. `kev` is absent until Part 2 is run. `kev_versions` is one entry for `kev-versions.txt`, with `file`, `url`, `sha256` and `rows`.

| Field | Type | Description |
|---|---|---|
| `file` | string | File name in `data/` |
| `url` | string | Download address |
| `version_date` | string | YYYY-MM-DD |
| `sha256` | string | SHA-256 of the decompressed file |
| `rows` | integer or null | Data rows, without the header and blank lines; null if a KEV file is rejected |
| `commit` | string | KEV only: commit hash in `cisagov/kev-data` |
| `retrieved_at` | string | KEV only: download time in UTC |

The hash covers the decompressed file, so it can be compared with the source:

```bash
gunzip -c data/<file> | shasum -a 256
```

## results/analysis.json

`replay.py` writes this file. It has one object per registry: `opc`, and `kev` once Part 2 is run.

| Field | Type | Description |
|---|---|---|
| `columns` | array | Columns loaded: those present in every accepted file |
| `columns_excluded` | array | Columns absent from at least one accepted file |
| `versions` | array | Per accepted file: `version_date`, `rows`, `distinct_ids` (distinct permits or CVEs) |
| `runs` | object | Run name, then strategy, then one score per load |
| `rejected` | array | KEV only: `version_date` and `reason` of each rejected file |
| `ignore_outdated_ransomware_cves` | integer or null | KEV only: see rule 3 in [METHODOLOGY.md](METHODOLOGY.md); null if not measurable |

OPC runs are `one_file`, `last_pair` and `all_versions`. KEV has `all_versions` only. Strategies are `ignore`, `upsert`, `sync` and `snapshot`.

Each score has these fields:

| Field | Type | Description |
|---|---|---|
| `version_date` | string | File just loaded |
| `rows` | integer | Rows in the database |
| `missing` | integer | Rows in the source, not in the database |
| `stale` | integer | Rows in the database, not in the source, entry still listed |
| `delisted` | integer | Rows in the database, entry no longer listed |
