# Contributing

## Prerequisites

- Install `git`, [`gh`](https://cli.github.com/), [`uv`](https://docs.astral.sh/uv/), and GPG commit signing, with an SSH key registered on GitHub.
- Verify authentication: `ssh -T git@github.com && gh auth status`.

## Commits

Follow [Conventional Commits](https://www.conventionalcommits.org/) (`feat`, `fix`, `docs`, `refactor`, `ci`, `chore`, `test`), GPG-signed with a [DCO](https://developercertificate.org/) sign-off:

```bash
git commit -S --signoff -m "fix(replay): describe the change"
```

## Branches & Pull Requests

- Branch from `origin/main` with one logical change per PR:

```bash
git fetch -p
git checkout -b feat/short-description origin/main
```

- Run `uv run python -m unittest`, `uv run python replay.py` and `uv run python validate_schema.py` before opening a PR. The protocol in `METHODOLOGY.md` is frozen at `v0.1.0`; report any later change as a deviation.
- Open a PR against `main`, complete the PR template, and address feedback with follow-up commits.
- Required checks on `main`: `DCO` (org) and `CI Result` (aggregates `lint-commits`, golden `security-lint`, and `verify`).
- PRs squash-merge only; source branches are deleted automatically after merge.

## Policies

[AI_POLICY.md](AI_POLICY.md) · [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) · [SECURITY.md](SECURITY.md) · [METHODOLOGY.md](METHODOLOGY.md) · [docs/REPO-STANDARDS.md](docs/REPO-STANDARDS.md)

## Issue and PR templates

GitHub fills in the template when you open an issue or pull request in the browser. From the command line, run `gh repo view --json issueTemplates,pullRequestTemplates` first, because `--body` and `--body-file` apply no template. Templates are inherited from [clouatre-labs/.github](https://github.com/clouatre-labs/.github), so this repo has no copies.
