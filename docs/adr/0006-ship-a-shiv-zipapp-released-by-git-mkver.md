# 0006. Ship a shiv zipapp, released on every merge by git-mkver

Status: Accepted. Reconstructed from [PR #4](https://github.com/mrsixw/breakfast/pull/4),
[PR #323](https://github.com/mrsixw/breakfast/pull/323),
[PR #517](https://github.com/mrsixw/breakfast/pull/517) and the maintainer's
account of why.

The packaging half of this decision is challenged by
[ADR 0007](0007-reconsider-shipping-on-the-users-python.md). The versioning
and release half is not.

## Prior state

A Python project with `setup.py` and the version in `pyproject.toml`, with no
release process.

## Decision

- **Packaging.** `make build` runs shiv to produce `breakfast`, a single-file
  zipapp that runs on the user's own `python3` (3.11 or later).
- **Versioning.** git-mkver works out the next version from Conventional Commit
  messages. When no commit names a bump, it releases a patch
  (`whenNoValidCommitMessages: IncrementPatch` in `mkver.conf`).
- **Release.** Every merge to `main` is released by CI once the `build`, `e2e`,
  `man` and `completions` jobs pass. The version lives in the static `VERSION`
  file, which setuptools reads, and CI commits the bump.

## Why

- **shiv:** the maintainer already knew it. Nothing else was evaluated; in
  particular, PyInstaller was not known at the time. This is familiarity, not a
  weighed trade-off. If a compelling reason to switch appears, raise an issue.
- **git-mkver:** it is set up once and then versions every release predictably
  from the commit log, with no one deciding version numbers by hand.
- **`VERSION` file:** keeping the version out of `pyproject.toml` stops
  `uv.lock` drifting on every bump ([PR #323](https://github.com/mrsixw/breakfast/pull/323)).

## Alternatives

None were evaluated for shiv or git-mkver. Plausible ones, recorded for whoever
revisits this:

- PyInstaller bundles its own interpreter, so it would not need Python on the
  user's machine. It would need a build per platform and produce a larger
  artefact.
- Publishing to PyPI for `pipx` or `uv tool` would add a registry and a release
  credential.
- Releasing by hand, or with a tool such as python-semantic-release, would make
  each release a decision rather than a side effect of merging.

## Consequences

- Users need `python3` 3.11 or later on `PATH`.
- Release quality depends on commit message discipline, which is why
  `CONTRIBUTING.md` and the PR title rules exist. A mislabelled commit ships the
  wrong version bump.
- CI must push the version bump past branch protection, so the release job uses
  the admin PAT, not `GITHUB_TOKEN`.
- The installer downloads `releases/latest/download/breakfast`. Changing the
  packaging means changing the installer and the `update` subcommand too.
