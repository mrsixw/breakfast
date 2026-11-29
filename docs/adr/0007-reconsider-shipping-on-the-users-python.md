# 0007. Reconsider shipping on the user's Python

Status: Proposed. Challenges the packaging half of
[ADR 0006](0006-ship-a-shiv-zipapp-released-by-git-mkver.md). Raised
2026-11-26; no decision yet.

## Prior state

breakfast ships as a shiv zipapp that runs on whatever `python3` is first on
the user's `PATH` ([ADR 0006](0006-ship-a-shiv-zipapp-released-by-git-mkver.md)).
shiv was chosen because the maintainer already knew it, without comparing it
with anything else.

## New information

- **Stock macOS cannot run it.** `/usr/bin/python3` on current macOS is 3.9.6.
  The shiv preamble (`utils/preamble.py`) refuses anything older than 3.11, so
  on a fresh Mac breakfast exits with "breakfast requires Python 3.11 or later"
  until the user installs a newer Python.
- **The audience is wider than Python developers.** Requiring a modern Python
  on `PATH` is a reasonable ask for a Python developer and a barrier for anyone
  else.
- **Python versions are not ours to choose.** While breakfast runs on the
  user's interpreter, raising `requires-python` locks out users who have not
  upgraded. A bundled interpreter would let the project move to a new Python
  when it chooses, without staying backward compatible.

## Options

- **Keep shiv.** One small, platform-independent artefact, and the release
  pipeline stays as it is. The problems above remain.
- **PyInstaller or Nuitka.** Bundles the interpreter, so users need no Python
  and the project picks the version. Costs: a build per platform (macOS arm64,
  macOS x86_64, Linux) and so a CI matrix; files of tens of MB; slower startup
  in single-file mode, because it unpacks on every run; and possibly macOS
  signing and notarisation.
- **`uv tool install` with a uv-managed Python.** uv downloads a suitable
  interpreter itself, so there is no system-Python problem and no per-platform
  build. Costs: users must install uv first, and releases move to a package
  index or a git URL.

## To decide

An evaluation, tracked in [issue 544](https://github.com/mrsixw/breakfast/issues/544),
should measure for each option:

- startup time for a typical run;
- artefact size;
- CI build cost;
- the changes needed to `install.sh` and the `update` subcommand, which both
  download a single `releases/latest/download/breakfast` today;
- the first-run experience on a fresh Mac.

## Consequences

If an option other than shiv is chosen, this record becomes Accepted and
supersedes the packaging half of ADR 0006. If shiv is kept, this record is
rejected and links to the evaluation. Either way, `docs/manual/installation.md`
and the installer must change to match.
