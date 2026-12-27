# Methodology

This protocol was archived with version 0.1.0 before any file of the Part 2 dataset was downloaded.

## Question

After an import that raises no error, does the database match the source?

Loading an unchanged file a second time leaves every strategy where it was. What matters is what happens when the source changes, so this study replays past versions of two public registries.

## Data

| Part | Registry | Versions | Licence |
|---|---|---|---|
| 1 | Permits and exemptions in force, Office de la protection du consommateur (OPC), Quebec | 9, from 2024-02-14 to 2026-12-27 | CC BY 4.0 |
| 2 | Known Exploited Vulnerabilities catalog (KEV), CISA | 24, from January 2025 to December 2026 | CC0 |

- **OPC.** The portal returns the current file for any date in the URL, so a past version exists only if someone captured it. Eight versions come from the Internet Archive and one from the portal. The archived files are dated by their `Last-Modified` header, the portal file by the last-modified date in the portal metadata. The files are unmodified apart from compression.
- **OPC key.** The permit number is not a unique key. The 2026-12-27 file has 10,152 rows and 9,435 distinct permits, because one permit covers up to 76 establishments.
- **KEV.** The versions are commits of `cisagov/kev-data`. The rule is: the last commit of each UTC month that touches `known_exploited_vulnerabilities.csv`, from January 2025 (`49c9495366c4e9b9abc9db85f91657d8bb9a0be2`) to December 2026 (`2907ab2297f5f3350e92cc0e1359bcc703371a57`). This gives 24 versions, listed in [data/kev-versions.txt](data/kev-versions.txt). A later December commit does not change the list.

## Strategies

| Name | SQL | OPC key | KEV key |
|---|---|---|---|
| `ignore` | `ON CONFLICT DO NOTHING` | `NO_PERMIS` | `cveID` |
| `upsert` | `ON CONFLICT DO UPDATE` | `NO_PERMIS` | `cveID` |
| `sync` | upsert, then delete the rows whose key is absent from the source | `NO_PERMIS`, `ETABLISSEMENT_APP`, `ETABLISSEMENT_NO`, `ETABLISSEMENT_CODE_POSTAL` | `cveID` |
| `snapshot` | delete all, insert all | none | none |

- Each strategy has its own database. Each file loads in one transaction, in file order.
- When a key repeats, `ignore` keeps the first row and `upsert` and `sync` keep the last.
- Files are read as UTF-8, with any byte-order mark removed. Every column is stored as text, and values are stored and compared exactly as read, without trimming.
- An empty value is stored as `''`, because NULL values defeat a UNIQUE index.

## Metrics

After each load, the database is compared with the file just loaded. Rows are compared in full, as multisets. The three counts never overlap:

- **missing**: in the source, not in the database.
- **stale**: in the database, not in the source, and the permit or CVE is still listed.
- **delisted**: in the database, and the permit or CVE is no longer listed.

Missing includes changed rows: when `ignore` keeps the old form of a row, that row counts once as missing and once as stale. For every load, database rows = source rows - missing + stale + delisted.

Counts are exact for these files, so no p-value or confidence interval is reported.

## Part 1: exploratory (OPC)

These files were analysed before this protocol was written, so Part 1 tests no hypothesis. It has three runs:

- `one_file`: the 2026-12-27 file alone.
- `last_pair`: 2026-02-26, then 2026-12-27.
- `all_versions`: the nine versions in date order.

## Part 2: confirmatory (KEV)

The 24 files load in order into one database per strategy.

- **H0 (instrument):** `snapshot` scores 0 / 0 / 0 after each load. If it does not, the script is wrong: it is fixed, the deviation is recorded, and Part 2 is rerun before H1 and H2 are read.
- **H1 (primary):** `sync` scores 0 / 0 / 0 after each load. It fails if a file repeats a `cveID`. If H1 fails, the recommendation is `snapshot` only. If it holds, the recommendation is the simpler of the two.
- **H2:** `ignore` holds at least one stale row after the last load. If H2 fails, the claim about stale rows is limited to OPC.

Two counts are reported without a prediction:

- the delisted rows left by `upsert`;
- the CVEs for which `ignore` holds an outdated `knownRansomwareCampaignUse`, the field that changes patching priority.

Every result is published, whatever it is.

### Rules fixed in advance

1. **Rejected file.** A file that is not valid UTF-8, does not parse as strict CSV, lacks a `cveID` column, or has a non-blank row whose field count differs from the header is an import error: all four strategies skip it, that load has no score, and `findings.md` names it. Blank lines are ignored.
2. **Columns.** Columns are matched by exact header name. The loaded set is those present in every accepted file, and full-row comparison means these columns. `findings.md` lists any other column.
3. **Ransomware field.** After the last load, a CVE counts once if it is still listed and the value stored by `ignore` equals none of the values the last file gives for it. If the column is not in every accepted file, the count is reported as not measurable.
4. **Repeated `cveID`.** A repeated `cveID` is loaded as is, never deduplicated or repaired, and fails H1 even if the rows are identical.
5. **Download.** A failed download is retried for the same commit and path. No other commit replaces it, and Part 2 is reported as not run until all 24 files are in hand.
6. **The run.** The run is the first execution of `replay.py` over the 24 files that exits 0. An earlier crash gives no result, is logged with its traceback, and its fix touches only the failing step. After the run, any change is reported beside the original result.
7. **H0 gate.** If H0 fails, `replay.py` exits non-zero and prints no other Part 2 count.
8. **Simpler.** Simpler means fewer SQL statements and no key to choose, which is `snapshot`. Both outcomes of H1 therefore recommend `snapshot`; H1 decides whether `sync` is also reported as valid.
9. **Versions.** `kev-versions.txt` is the frozen list and prevails over any later reading of the version rule. Files load in its order. H0 and H1 are judged on every scored load, H2 on the last scored load.

### Read before registration

Only the commit dates, file sizes, licence, README and JSON schema of `cisagov/kev-data` were read. The catalog itself was not opened for this study. `replay.py` and `fetch.py` were tested on invented rows.

### Order of steps

1. Version 0.1.0 archives this protocol, the code, the Part 1 results and `kev-versions.txt`.
2. `fetch.py` downloads the 24 files and records the retrieval time of each one.
3. `replay.py` runs. Version 1.0.0 archives the data, the results and `findings.md`.

## Limits

- Two registries do not represent all registries.
- The dates of the OPC versions were chosen by web crawlers. The last pair spans 304 days.
- The KEV history was already public, and its general behavior may have been known to the author or the tools used. Registration proves the order of the steps, not that nobody had seen the data.
- H1 depends only on whether a file repeats a `cveID`. It is a property of the data, not a discovery about SQL.
- `snapshot` matches the source by construction. It would also copy a truncated file. H0 therefore checks storage and scoring, not parsing.
- The sources give no reason for a removal, so a delisted entry is only one that is no longer listed.
