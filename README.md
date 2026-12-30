<div align="center">

# Idempotent Import Exhibit

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25695150.svg)](https://doi.org/10.5281/zenodo.25695150)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![Result](https://img.shields.io/badge/result-only_sync_and_snapshot_match-009E73)](results/findings.md)
[![Data](https://img.shields.io/badge/data-33_versions_of_2_registries-orange)](data/manifest.json)

</div>

After an import that raises no error, does the database match the source? This repository replays past versions of two public registries through four import strategies. After each load, it counts the rows that are missing, stale or no longer listed (delisted). **Outcome: not with every strategy. After the last version of both registries, only the two strategies that also delete absent rows, `sync` and `snapshot`, match the source.** After nine versions of a Quebec permit list, `ignore` has no exact match for 3,043 of the 10,152 source rows, including 2,326 that it holds in an outdated form, and it keeps 2,574 rows that are no longer listed. `upsert` misses 717 and keeps the same 2,574. After 24 versions of the CISA Known Exploited Vulnerabilities catalog (KEV), `ignore` holds 227 stale rows and `upsert` holds 1 delisted row.

## Status

**Complete.** Part 1, on the permit list, is exploratory: its files were analysed before the protocol was written. Part 2, on KEV, is confirmatory: the [protocol](METHODOLOGY.md) was public on Zenodo before any KEV file was downloaded. All three hypotheses hold. The timeline and the decisions are in [results/findings.md](results/findings.md).

## Pipeline

<p align="center">
  <img alt="Flow diagram: each version of a registry is loaded by four strategies, ignore, upsert, sync and snapshot, each into its own database. Each database is then compared with the file, the missing, stale and delisted rows are counted, and the next version is loaded." src="docs/diagrams/pipeline.svg" width="560">
</p>

*How `replay.py` scores the strategies: 9 OPC versions, then 24 KEV versions, with a separate database for each strategy and registry. Source: `docs/diagrams/pipeline.mmd`.*

## Strategies and counts

| Strategy | What it does | OPC key | KEV key |
|---|---|---|---|
| `ignore` | keeps the existing row | permit number | `cveID` |
| `upsert` | overwrites the existing row | permit number | `cveID` |
| `sync` | upserts, then deletes the rows whose key is absent from the source | four columns | `cveID` |
| `snapshot` | deletes all rows, then inserts the file | none | none |

- **Missing** rows are in the source and not in the database. This includes a row that changed upstream and was not updated.
- **Stale** rows are in the database and not in the source, but their permit or CVE is still listed.
- **Delisted** rows belong to a permit or CVE that is no longer listed.

A changed row counts once as missing, for its current version, and once as stale, for the version still stored. Do not add the two.

## Data

*Table 1: Datasets (`data/manifest.json`).*

| Part | Registry | Versions | Rows, first to last | Source | Licence |
|---|---|---|---|---|---|
| 1 | Permits and exemptions in force, Office de la protection du consommateur (OPC) | 9, from 2024-02-14 to 2026-12-27 | 9,643 to 10,152 | [Données Québec](https://www.donneesquebec.ca/recherche/dataset/liste-des-permis-actifs) and the Internet Archive | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| 2 | Known Exploited Vulnerabilities catalog (KEV), CISA | 24, from 2025-01-29 to 2026-12-23 | 1,253 to 1,867 | [cisagov/kev-data](https://github.com/cisagov/kev-data) | [CC0](https://creativecommons.org/publicdomain/zero/1.0/) |

<details>
<summary>The 33 files: version date, rows and checksum</summary>

The hash covers the decompressed file. Full hashes and download addresses are in [data/manifest.json](data/manifest.json).

**OPC**

| Version | Rows | SHA-256 (first 12) |
|---|---|---|
| 2024-02-14 | 9,643 | `94d6193280c5` |
| 2024-08-22 | 9,740 | `5529141bc7dc` |
| 2025-06-10 | 9,800 | `bfe3e0cff7d2` |
| 2025-08-16 | 9,821 | `b15e74557058` |
| 2025-10-03 | 9,851 | `2d383a42eedb` |
| 2026-02-05 | 9,870 | `2aa3fa1e92f6` |
| 2026-02-22 | 9,902 | `3d688e77b4e2` |
| 2026-02-26 | 9,901 | `7e426ae56a4e` |
| 2026-12-27 | 10,152 | `18e6cd18d916` |

**KEV**

| Version | Rows | SHA-256 (first 12) |
|---|---|---|
| 2025-01-29 | 1,253 | `53e9105629f3` |
| 2025-02-26 | 1,280 | `c194fa5a95df` |
| 2025-03-31 | 1,312 | `35823149b421` |
| 2025-04-29 | 1,327 | `2012b9eae5f2` |
| 2025-05-22 | 1,352 | `66bc82c042e2` |
| 2025-06-25 | 1,370 | `570c9b176ccf` |
| 2025-07-28 | 1,391 | `467f84daa862` |
| 2025-08-29 | 1,406 | `28ab634c67f3` |
| 2025-09-30 | 1,422 | `2fa00268f68b` |
| 2025-10-30 | 1,453 | `c1254dce3630` |
| 2025-11-28 | 1,464 | `f3e44458ed99` |
| 2025-12-29 | 1,484 | `cb74580fe07f` |
| 2026-01-29 | 1,501 | `845ee3c02085` |
| 2026-02-26 | 1,529 | `be904edf101f` |
| 2026-03-30 | 1,555 | `5989428bdf7b` |
| 2026-04-30 | 1,586 | `a14714249e21` |
| 2026-05-29 | 1,607 | `446509ce6463` |
| 2026-06-29 | 1,630 | `2bf7b45aac1d` |
| 2026-07-27 | 1,655 | `e9a3a5412b0d` |
| 2026-08-31 | 1,687 | `23082829fa63` |
| 2026-09-30 | 1,730 | `475ecb11cffd` |
| 2026-10-30 | 1,766 | `9fdbdf9f7a95` |
| 2026-11-28 | 1,808 | `eff1a8fc77fc` |
| 2026-12-23 | 1,867 | `281918204dbb` |

</details>

## Results

*Table 2: Part 1, OPC. Missing / stale / delisted rows after the last load (`results/analysis.json`).*

| Strategy | One file | Last pair | Nine versions |
|---|---|---|---|
| `ignore` | 717 / 0 / 0 | 1,412 / 695 / 824 | 3,043 / 2,326 / 2,574 |
| `upsert` | 717 / 0 / 0 | 717 / 0 / 824 | 717 / 0 / 2,574 |
| `sync` | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| `snapshot` | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |

One permit can cover several establishments, so the permit number is not a unique key. That alone explains the 717 rows missing after one file. `sync` has 1 missing row after the 2024-02-14 load, because that file holds one exact duplicate row, and 0 after every later load.

*Table 3: Part 2, KEV. Counts after the last of 24 loads, against a source of 1,867 rows (`results/analysis.json`).*

| Strategy | Rows held | Missing | Stale | Delisted |
|---|---|---|---|---|
| `ignore` | 1,868 | 227 | 227 | 1 |
| `upsert` | 1,868 | 0 | 0 | 1 |
| `sync` | 1,867 | 0 | 0 | 0 |
| `snapshot` | 1,867 | 0 | 0 | 0 |

For 100 CVEs still listed, `ignore` holds an outdated `knownRansomwareCampaignUse`, a field that can inform patching priority.

*Table 4: Registered hypotheses, verdicts and decisions (`results/findings.md`).*

| Hypothesis | Verdict | Decision |
|---|---|---|
| H0: `snapshot` scores 0 / 0 / 0 after each load | holds | H1 and H2 can be read |
| H1: `sync` scores 0 / 0 / 0 after each load | holds | `snapshot`, the simpler of the two, is recommended; `sync` is also valid for KEV |
| H2: `ignore` holds at least one stale row after the last load | holds | the claim about stale rows covers OPC and KEV |

`sync` needs a key that is unique in the source. `snapshot` needs no key.

## Figures

![Line chart of missing rows after nine OPC versions, from February 2024 to December 2026. ignore climbs at every version, from 707 to 3,043. upsert stays flat, between 707 and 726. sync and snapshot lie on the zero line.](figures/fig1-opc-missing.png)

*Figure 1: Rows missing after each of the nine OPC versions. `sync` has 1 missing row after the first load, too few to see at this scale. Source: `results/analysis.json`.*

![Bar chart of the rows held after the last pair of OPC versions, with a line at the source count of 10,152. ignore holds 10,259 rows: 8,740 also in the source, 695 stale and 824 delisted. upsert holds 10,259 rows: 9,435 also in the source and 824 delisted. sync and snapshot hold exactly the 10,152 source rows.](figures/fig2-opc-composition.png)

*Figure 2: What each database holds after the 2026-02-26 and 2026-12-27 versions. A check on the row count alone sees 10,259 rows against 10,152 and misses most of the difference. Source: `results/analysis.json`.*

![Two line charts over 24 KEV versions, from January 2025 to December 2026. Top: stale rows under ignore climb from 0 to 227, while the other three strategies stay at 0. Bottom: ignore and upsert hold 1 delisted row from June 2025 onward, while sync and snapshot stay at 0.](figures/fig3-kev-drift.png)

*Figure 3: Rows stale and delisted after each of the 24 KEV versions. Source: `results/analysis.json`.*

## Limits

- Two registries do not represent all registries.
- Web crawlers chose the dates of the OPC versions. The last pair spans 304 days.
- The KEV history was already public. The registration proves the order of the steps, not that nobody had seen the data.
- H1 depends only on whether a file repeats a `cveID`. It is a property of the data, not a discovery about SQL.
- `snapshot` matches the source by construction. It would also copy a truncated file.
- A stale row differs in at least one column, so the count includes edits of wording, not only of facts.
- The sources give no reason for a removal.

## Repository layout

- [METHODOLOGY.md](METHODOLOGY.md): protocol, hypotheses and decision rules
- [DATA_DICTIONARY.md](DATA_DICTIONARY.md): format of the data and result files
- [results/findings.md](results/findings.md): results, timeline, deviations and limits
- `results/analysis.json`: every count, for every load
- `data/`: source files, KEV commit list, and a manifest with the origin and hash of each file
- `figures/`: one script and one PNG per figure
- `docs/diagrams/`: Mermaid source and rendered SVG of the pipeline diagram
- `replay.py`: the four strategies and the scoring
- `fetch.py`: downloads the KEV files, the only script that uses the network
- `test_replay.py`: tests on invented rows
- `validate_schema.py`: checks hashes, row counts and formats

## Reproduction

Install [uv](https://docs.astral.sh/uv/) and Python 3.12 or later, clone the repository, then run:

```bash
uv run python replay.py
uv run python validate_schema.py
uv run python -m unittest
```

`replay.py` works offline, takes a few seconds, and rebuilds `results/analysis.json` byte for byte. CI fails if the rebuilt file differs.

The figures need matplotlib, which uv installs from the `figures` group:

```bash
uv run --group figures python figures/fig1-opc-missing.py
uv run --group figures python figures/fig2-opc-composition.py
uv run --group figures python figures/fig3-kev-drift.py
```

## Licences

- Code, documentation and figures: [Apache-2.0](LICENSE).
- OPC data: Office de la protection du consommateur, via [Données Québec](https://www.donneesquebec.ca/recherche/dataset/liste-des-permis-actifs), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The files are unmodified apart from compression.
- KEV catalog: [cisagov/kev-data](https://github.com/cisagov/kev-data), [CC0](https://creativecommons.org/publicdomain/zero/1.0/). This study is independent of CISA and is not endorsed by it.

## Citation

Clouâtre, H. (2026). *Idempotent Import Exhibit: only imports that also delete absent rows still match a registry after it changes* (Version 1.0.0) [Data set]. Zenodo. <https://doi.org/10.5281/zenodo.25695150>

This DOI covers all versions. [CITATION.cff](CITATION.cff) has the same reference in a machine-readable format. The work is written up at [Data Import Validation: Row Count Off by 1, 100 Flags Stale](https://clouatre.ca/posts/data-import-validation-row-counts/).
