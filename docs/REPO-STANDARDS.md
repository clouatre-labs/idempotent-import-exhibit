# Repository Standards

Shared org policy (runner policy, branch protection, golden workflows, common decisions) lives in the [clouatre-labs/.github baseline](https://github.com/clouatre-labs/.github/blob/main/docs/REPO-STANDARDS.md). This file lists only the artifacts, decisions, and checks of this repo.

## Artifacts

| Artifact | Purpose | Source |
|---|---|---|
| `.github/workflows/ci.yml` | Required check `CI Result`; calls golden `lint-commits`, golden `security-lint` (`reuse: false`), and `verify` (tests, schema and hashes, `CITATION.cff`, rebuild of `analysis.json`) | golden callers + repo |
| `.github/actionlint.yaml` | Declares `oci-arm` to `actionlint` | repo |
| `.github/CODEOWNERS` | `@clouatre-labs/maintainers` on all paths; `@clouatre-labs/security-reviewers` on `.github/workflows/` | org standard |
| `.github/instructions/pr-review.md` | PR review instructions for AI reviewers | repo |
| `.github/renovate.json` | Renovate config extending the org preset `local>clouatre-labs/.github//default` (no root `renovate.json`) | org preset |
| `.github/zizmor.yml` | Targeted zizmor suppressions in `ci.yml`: `ref-version-mismatch` and `stale-action-refs` | repo |
| `.commitlintrc.yml`, `.markdownlint.jsonc` | Commitlint and markdownlint rules read by golden workflows | repo |
| `replay.py`, `fetch.py`, `test_replay.py`, `validate_schema.py` | Replay, KEV download, tests, and format checks | repo |
| `METHODOLOGY.md`, `DATA_DICTIONARY.md` | Frozen protocol and data formats | repo |
| `.gitattributes` | LF line endings, so the rebuilt `analysis.json` is identical everywhere | repo |

## Decisions

- **Golden workflows over per-repo copies.** Golden workflows are called, never copied; drift is checked weekly by `golden-drift-audit.yml` in `clouatre-labs/.github`.
- **Non-SARIF `security-lint.yml` inside `ci.yml`.** Works on public and private repos without Code Security setup and keeps the ruleset to one check name (`CI Result`).
- **One `verify` job, no path filter.** The job is short, and a filter could skip checks on `METHODOLOGY.md` or `CITATION.cff`.

## Local checks

```bash
uv run --locked python -m unittest && uv run --locked python validate_schema.py
uv run --locked --offline python replay.py && git diff --exit-code -- results/analysis.json
uvx cffconvert@2.0.0 --validate
actionlint && zizmor --min-severity medium .github/workflows && bunx markdownlint-cli2 '**/*.md'
```
