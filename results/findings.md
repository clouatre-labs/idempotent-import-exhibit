# Findings

After an import that raises no error, does the database match the source? Not with every strategy. After the last version of both registries, only `sync` and `snapshot`, the strategies that also delete absent rows, match the source. `ignore` leaves stale rows in both registries. `ignore` and `upsert` leave delisted rows in both.

Every count is in [analysis.json](analysis.json). The definitions and the decision rules are in [METHODOLOGY.md](../METHODOLOGY.md). A changed row counts once as missing, for its current version, and once as stale, for the version still stored. Do not add the two.

## Timeline

All times are UTC.

| Time | Step |
|---|---|
| 2026-12-27T18:50:16Z | Version 0.1.0, with the protocol, is published on Zenodo ([10.5281/zenodo.25695151](https://doi.org/10.5281/zenodo.25695151)) |
| 2026-12-27T18:50:42Z | First KEV file retrieved |
| 2026-12-27T18:50:49Z | Last of the 24 KEV files retrieved |
| 2026-12-27T18:50:53Z | `replay.py` starts |
| 2026-12-27T18:50:56Z | `replay.py` exits 0, on its first execution over the 24 files |

The retrieval time of each file is in [manifest.json](../data/manifest.json).

## Part 2: confirmatory (KEV)

| Strategy | Rows held | Missing | Stale | Delisted |
|---|---|---|---|---|
| `ignore` | 1,868 | 227 | 227 | 1 |
| `upsert` | 1,868 | 0 | 0 | 1 |
| `sync` | 1,867 | 0 | 0 | 0 |
| `snapshot` | 1,867 | 0 | 0 | 0 |

Counts after the last of 24 loads. The last file has 1,867 rows.

### H0 (instrument): holds

`snapshot` scores 0 / 0 / 0 after each of the 24 loads. Decision: H1 and H2 can be read.

### H1 (primary): holds

`sync` scores 0 / 0 / 0 after each of the 24 loads. No file repeats a `cveID`. Decision, as registered: the recommendation is the simpler of the two, defined in the protocol as `snapshot`. `sync` is also reported as valid for KEV. It needs a key that is unique in the source.

### H2: holds

`ignore` holds 227 stale rows after the last load. Decision, as registered: the claim about stale rows is not limited to OPC.

### Counts without a prediction

- `upsert` holds 1 delisted row. It appears at the 2025-06-25 load and stays until the last one.
- `ignore` holds an outdated `knownRansomwareCampaignUse` for 100 CVEs that are still listed.

### Files and columns

- Rejected files: none.
- Columns loaded: 11, listed in `analysis.json`.
- Column excluded: `forensicTriage`, because it is not in every file.

## Part 1: exploratory (OPC)

Missing / stale / delisted rows after the last load. The last file has 10,152 rows.

| Strategy | One file | Last pair | Nine versions |
|---|---|---|---|
| `ignore` | 717 / 0 / 0 | 1,412 / 695 / 824 | 3,043 / 2,326 / 2,574 |
| `upsert` | 717 / 0 / 0 | 717 / 0 / 824 | 717 / 0 / 2,574 |
| `sync` | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| `snapshot` | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |

- All 12 cells match the values expected from the prototype that preceded this repository.
- `sync` has 1 missing row after the 2024-02-14 load, because that file holds one exact duplicate row. It has none after any later load.
- After the last pair, `ignore` and `upsert` each hold 10,259 rows, close to the 10,152 of the source. Of these, 1,519 under `ignore` and 824 under `upsert` are not in the source.

## Deviations from the protocol

None. `replay.py`, `fetch.py` and `METHODOLOGY.md` are identical to version 0.1.0. This command prints nothing:

```bash
git diff v0.1.0 -- replay.py fetch.py METHODOLOGY.md
```

## Independent check

Both parts were reimplemented from `METHODOLOGY.md` and `data/` alone, with dictionaries instead of SQL. The counts are the same for all 144 scored loads (48 for OPC, 96 for KEV), and so is the count of 100 outdated values. This code is not archived.

## Limits

- Two registries do not represent all registries.
- Web crawlers chose the dates of the OPC versions. The last pair spans 304 days.
- The KEV history was already public, and its general behavior may have been known to the author or the tools used. The registration proves the order of the steps, not that nobody had seen the data.
- H1 depends only on whether a file repeats a `cveID`. It is a property of the data, not a discovery about SQL.
- `snapshot` matches the source by construction, so H0 checks storage and scoring, not parsing. `snapshot` would also copy a truncated file.
- A stale row differs in at least one column, so the count includes edits of wording, not only of facts.
- The sources give no reason for a removal. A delisted entry is only one that is no longer listed.
- Counts are exact for these files, so no p-value or confidence interval is reported.
