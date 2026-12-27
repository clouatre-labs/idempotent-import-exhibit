<div align="center">

# Idempotent Import Exhibit

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25695151.svg)](https://doi.org/10.5281/zenodo.25695151)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)

</div>

After an import that raises no error, does the database match the source? This repository replays past versions of two public registries through four import strategies. After each load, it counts the rows that are missing, stale or no longer listed.

## Status

**Part 2 is registered and has not been run.** Part 1 is complete and exploratory, because its files were analysed before the protocol was written. The protocol is in [METHODOLOGY.md](METHODOLOGY.md).

## Part 1 results

Each cell gives missing / stale / delisted rows after the last load. The source file, dated 2026-12-27, has 10,152 rows.

| Strategy | What it does | One file | Last pair | Nine versions |
|---|---|---|---|---|
| `ignore` | keeps the existing row | 717 / 0 / 0 | 1,412 / 695 / 824 | 3,043 / 2,326 / 2,574 |
| `upsert` | overwrites the existing row | 717 / 0 / 0 | 717 / 0 / 824 | 717 / 0 / 2,574 |
| `sync` | upserts, then deletes absent keys | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| `snapshot` | deletes all, inserts all | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |

- **Missing** rows are in the source and not in the database. A row that changed upstream and was not updated is one of them.
- **Stale** rows are in the database and not in the source, but their permit is still listed.
- **Delisted** rows belong to a permit that is no longer listed.

`ignore` and `upsert` use the permit number as key, and one permit can cover several establishments. That alone explains the 717 missing rows. `sync` uses a four-column key. It has 1 missing row after the 2024-02-14 load, because that file holds one exact duplicate row, and 0 after every later load.

Every count, for every load, is in [results/analysis.json](results/analysis.json).

## Datasets

| Part | Registry | Versions | Source | Licence |
|---|---|---|---|---|
| 1 | Permits and exemptions in force, Office de la protection du consommateur (OPC) | 9, from 2024-02-14 to 2026-12-27 | [Données Québec](https://www.donneesquebec.ca/recherche/dataset/liste-des-permis-actifs) and the Internet Archive | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| 2 | Known Exploited Vulnerabilities catalog (KEV), CISA | 24, from January 2025 to December 2026 | [cisagov/kev-data](https://github.com/cisagov/kev-data) | [CC0](https://creativecommons.org/publicdomain/zero/1.0/) |

The KEV files are not included in this version. [data/kev-versions.txt](data/kev-versions.txt) lists the 24 commits to download.

## Repository layout

- [METHODOLOGY.md](METHODOLOGY.md): protocol, hypotheses, decision rules and limits
- [DATA_DICTIONARY.md](DATA_DICTIONARY.md): format of the data and result files
- `data/`: source files, KEV commit list, and a manifest with the origin and hash of each file
- `replay.py`: the four strategies and the scoring
- `fetch.py`: downloads the KEV files for Part 2, the only script that uses the network
- `test_replay.py`: tests on invented rows
- `validate_schema.py`: checks hashes, row counts and formats
- `results/analysis.json`: all counts

## Reproduction

Install [uv](https://docs.astral.sh/uv/) and Python 3.12 or later, clone the repository, then run:

```bash
uv run python replay.py
uv run python validate_schema.py
uv run python -m unittest
```

`replay.py` works offline, takes a few seconds, and rebuilds `results/analysis.json` byte for byte. CI fails if the rebuilt file differs.

## Licences

- Code and documentation: [Apache-2.0](LICENSE).
- OPC data: Office de la protection du consommateur, via Données Québec, CC BY 4.0. The files are unmodified apart from compression.
- KEV catalog: CC0. This study is independent of CISA and is not endorsed by it.

## Citation

Clouâtre, H. (2026). *Idempotent Import Exhibit: does the database match the source after an import that raises no error?* (Version 0.1.0) [Data set]. Zenodo. <https://doi.org/10.5281/zenodo.25695151>

[CITATION.cff](CITATION.cff) has the same reference in a machine-readable format.
