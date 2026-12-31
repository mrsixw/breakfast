# Testing Strategy

How breakfast is tested, and — more usefully — which layer a new test belongs in.

## The layers

| Layer | Location | Runs the binary? | Network? | Command |
| --- | --- | --- | --- | --- |
| Unit | `tests/test_*.py` | no | no | `make test` |
| CLI | `tests/test_cli.py` | no (in-process `CliRunner`) | no (faked) | `make test` |
| Shell | `tests/bats/` | n/a — it tests the *scripts* | no (stubbed) | `make bats` |
| End-to-end | `tests/e2e/` | **yes**, the built zipapp as a subprocess | **yes**, real GitHub | `make e2e` |

### The rule

**If it fakes any part of the system under test, it is a unit test.** It belongs
in `tests/`, not `tests/e2e/`.

Faking means `monkeypatch`, but equally `requests-mock`, `freezegun` or
`CliRunner` — each replaces something this layer exists to exercise for real:
the network, the clock, the process boundary.

The distinction was lost once already, which is why it is written down rather
than assumed. See [#99](https://github.com/mrsixw/breakfast/issues/99).

### Inside the unit layer: fake what lies beyond breakfast, nothing in it

Unit and CLI tests still mimic real life as closely as an offline test can.
Drive breakfast through its boundary — `CliRunner` for the command, or a
module's public functions — and fake only what lies beyond it:

| Beyond breakfast | Faked with |
| --- | --- |
| GitHub's REST and GraphQL APIs | `requests-mock`, through the `fake_github` fixture |
| The clock | `freezegun` |
| The disk | the per-test cache directory `tests/conftest.py` already sets up, or `tmp_path` |

Never stub breakfast's own functions (`cli.get_github_prs`,
`api.make_github_api_request`, the cache's read and write helpers) to fake
GitHub or the cache, and never write a cache file with a hand-built key to put
the cache into a state. Run the command instead: a `--cache` run fills the
cache exactly as a user's would, `freezegun` ages it, and
`fake_github.fail(...)` makes the next run hit a rate limit or a lost
connection. Assert on stdout, stderr, the exit code and what GitHub received
(`fake_github.searches`, `fake_github.rest_paths`).

A test built that way fails only when something a user could see changes. A
test that stubs breakfast's own code fails whenever its internals move, and
passes when the wiring between modules is broken — the wiring is what it
replaced. Changing the cache key for
[#382](https://github.com/mrsixw/breakfast/issues/382) failed 30 such tests
while nothing visible had changed; that is why this is written down
([#547](https://github.com/mrsixw/breakfast/issues/547)).

The harness, in `tests/conftest.py` and `tests/fake_github.py`:

- **`fake_github`** — a small model of GitHub: `add_repo(...)`, `add_pr(...)`
  and `archive(...)` describe what exists, and every endpoint breakfast calls
  is answered from that model, as GitHub would answer it. The search honours
  the state, scope and `archived:false` qualifiers it is sent, and an owner
  with no repositories does not exist. A request without the harness token
  gets a 401, as GitHub would give it. `add_account(token, login)` and
  `sign_in(token)` switch the account a run authenticates as; `/user` answers
  with that token's login. `fail(...)` makes GitHub fail from then on — a
  spent rate limit, a secondary rate limit, GraphQL's resource limit, a lost
  connection or a 502 — for every request, one REST path, GraphQL only, or
  one owner's searches. A PR returned by `add_pr` can be changed between
  runs (`pr.state`, `pr.title`), as it would change on GitHub.
- **`run_breakfast(*args)`** — runs the command against `fake_github`, with
  the update check off so the only requests are the ones under test.
- **`fake_clock`** — freezes the clock and makes `time.sleep` move it, so a
  retry or a secondary-limit pause happens without being waited out.
  `fake_clock.tick(seconds)` lets time pass between runs, e.g. to age the
  cache.
- **`cache_dir`** — the per-test cache folder, for tests about the files
  themselves: one damaged on disk, one an older build left behind, or
  checking that nothing was written.

The cache tests in `tests/test_cli.py` show the pattern: one run fills the
cache, then GitHub changes, the clock moves or GitHub starts failing, and the
run under test shows whether breakfast answered from the cache.

Two exceptions, both because the test layer may not change `src/`:

- values read once at import time — the token and the progress emoji — are
  pinned by the harness, not by each test;
- `tests/test_cache.py` writes cache files directly: the cache module's
  functions are its own public boundary. Elsewhere, write one only to
  simulate files an older build left on disk.

### What end-to-end buys that the other layers cannot

- Real process exit codes, not `Result.exit_code`.
- The real file descriptors for stdout and stderr, including what never passes
  through `CliRunner`: the preamble's output, a handler bound to the real
  stderr before the run, and the traceback of an uncaught exception, which
  `CliRunner` turns into `result.exception`.
- The **shiv zipapp itself** — packaging, the `utils/preamble.py` Python-version
  guard, the console entry point.
- Real files on disk: the cache, and `--init-config` output.
- Cross-process behaviour: one run writes the cache, the next reads it.
- Real HTTP: auth headers, pagination, retries, rate-limit handling — all of
  `api.py` that the mocked layer replaces wholesale.

## Running them

```bash
make test      # unit + CLI. Offline, fast. e2e is excluded by default.
make bats      # the shell scripts. Offline, fast.
make e2e       # builds the zipapp, then runs everything in tests/e2e
make e2e-ci    # CI variant: uses an already-built binary, fails instead of skipping

uv run pytest -v -m "e2e and not live" tests/e2e   # offline e2e subset
```

`make test` stays offline because `addopts = "-m 'not e2e'"` in
`pyproject.toml`. A bare `uv run pytest` inherits that. `make e2e` passes
`-m e2e` on the command line, which overrides it.

### Skips versus failures

Locally, a missing zipapp or token **skips** with an actionable message. In CI,
`BREAKFAST_E2E_REQUIRE` and `BREAKFAST_E2E_REQUIRE_LIVE` turn both into hard
failures, so the suite cannot quietly rot to green.

| Variable | Effect |
| --- | --- |
| `BREAKFAST_E2E_BINARY` | Path to the zipapp under test (default: `./breakfast`) |
| `BREAKFAST_E2E_REQUIRE` | Fail rather than skip when the zipapp is missing |
| `BREAKFAST_E2E_REQUIRE_LIVE` | Fail rather than skip when no token is set |
| `BREAKFAST_E2E_TIMEOUT` | Per-invocation subprocess timeout in seconds (default 90) |

## The shell layer

Python is not the only thing this repository ships. `install.sh` is the
published `curl | bash` install path, and `utils/` holds the scripts that cut
releases and provision the end-to-end fixtures. They went untested for as long
as they did because `tests/` is a pytest suite and has no way to harness a shell
script — see [#466](https://github.com/mrsixw/breakfast/issues/466).

[bats](https://github.com/bats-core/bats-core) fills that gap, and
[shellcheck](https://www.shellcheck.net) covers the static half. bats arrives
through `npx`, exactly as `markdownlint-cli2` does, so there is nothing to
install by hand. shellcheck comes through `uvx` from `shellcheck-py`, which
packages the real binary as a wheel: that way the version is pinned in the
`Makefile`, as `typos` already was, and CI and a laptop run the same one.

```bash
make bats        # the shell test suite
make shellcheck  # static analysis (also part of `make lint`)
```

### How the scripts are driven

Each test runs the **real script as a subprocess** with its collaborators — `gh`,
`git`, `curl`, `tar`, `install` — replaced by stubs on `PATH`, and with `HOME`
redirected into the test's temporary directory. Nothing reaches the network, and
an installer test cannot scribble on the machine running it.

`tests/bats/helpers/common.bash` provides the machinery: `stub` writes an
executable that records its arguments before running a body, so a test can
assert *what the script asked for* rather than only what it printed.

Two helpers are worth knowing about:

- **`helpers/fake_gh`** is a stateful fake rather than a stub. The fixture
  provisioner reads its own writes — it reconciles a pull request, then counts
  the inventory to check the result — so a fake that logged mutations without
  applying them would let a broken reconcile loop still pass verification.
- **`helpers/run_pty.py`** runs a script on a real pseudo-terminal. Anything
  that gates on `[[ -t 0 ]]` and prompts with `read` cannot be tested through a
  pipe, and `script(1)` takes incompatible arguments on macOS and Linux.
  Python's `pty` module behaves the same on both.

### By the project's own rule, this is a unit layer

It fakes part of the system under test, so it belongs in `tests/`, not
`tests/e2e/`. The scripts it covers mostly *cannot* be exercised for real
without cutting a release or writing to the frozen fixture repository, which is
precisely why the stubs earn their place here.

## Why the tests are written in Gherkin

`tests/e2e/` uses [pytest-bdd](https://pytest-bdd.readthedocs.io/). The
`.feature` files describe behaviour in terms of what a user runs and what they
see, which suits a layer whose entire subject is observable CLI behaviour. It
also makes the boundary unmistakable: nothing in `tests/e2e/` looks like the
mocked suites, so the two are hard to confuse again.

The layout:

```text
tests/e2e/
  conftest.py          fixtures and the collection hook, nothing else
  steps/
    steps.py           running the binary, and its streams
    fixture_repo.py    assertions about the frozen fixture repo
  features/            the .feature files
  test_e2e.py          scenarios("features") — binds all of them
```

`scenarios()` walks directories, so **one** binding module covers every feature
file; there is no reason for one per feature.

`conftest.py` is the odd name in that tree, and it is not one we picked —
pytest hardcodes it. It is the only filename pytest loads fixtures and hooks
from without a registered plugin, and what it defines applies to every test in
its directory and below. That is why `pytest_collection_modifyitems` lives
there specifically: hooks come from `conftest.py` and plugins, nowhere else.
Everything that *could* move out already has, which is what the `steps/`
package is.

`conftest.py` ends with `from .steps.… import *`, and those star imports are
load-bearing. `@given`/`@when`/`@then` register a step by injecting a pytest
fixture into the *defining* module's namespace under a generated name
(`pytestbdd_stepdef_*`). pytest only scans conftest and test modules for
fixtures, so a step in a plain module stays invisible until that namespace is
pulled in. Rewrite them as named imports and every scenario loses its steps.

A feature-level tag such as `@e2e` becomes a pytest marker on every scenario in
that file. As a backstop, a `pytest_collection_modifyitems` hook stamps `e2e` on
everything in the directory, so an untagged feature file can never leak into
`make test`.

> **Note on `AGENTS.md`'s "documented APIs, not internals" rule:** pytest-bdd
> reaches into `_pytest` privates. Our own code touches only its public
> `scenario`, `scenarios`, `given`, `when`, `then` and `parsers`.

### Why `pytest` is pinned below 10

pytest-bdd 8.1.0 — the latest release — calls
`FixtureManager._register_fixture` and `FixtureDef(baseid=...)`, both of which
pytest 9 already flags as `PytestRemovedIn10Warning`. On pytest 10 the suite
would stop collecting entirely, and because `release` is gated on the `e2e` job
that blocks releases rather than merely failing a test.

Nothing else pins pytest, so `uv` would be free to resolve 10 on any `uv sync`
and the first sign would be a red job on an unrelated pull request. The pin in
the `test` and `dev` extras makes the constraint deliberate instead.

### How everything else is pinned

That pin was the first, and for a while the only one, which made it look
arbitrary. Every dependency now carries a floor and a ceiling:

- **Floor** — the version currently in `uv.lock`, the one actually tested. A
  lock refresh cannot silently resolve backwards to something never exercised.
- **Ceiling** — the next breaking bump. The next major, or the next *minor* for
  0.x projects like `ruff`, `wcwidth`, `tabulate` and `click-man`, where minors
  are where breakage lives.

`uv.lock` already pins exact versions, and CI runs `uv sync`, so installs are
reproducible with or without these ranges. The ranges do a different job: they
bound what `uv lock` may resolve *to* when it is next regenerated. `pytest<10`
is the case that motivated them — a major bump landing on an unrelated pull
request and reading as that change's fault.

The `pytest` ceiling is the one exception to the rule above: it is not "the next
major after the tested version" by coincidence but by necessity, for the
pytest-bdd reason given above.

The trade: ceilings on the four runtime dependencies constrain anyone installing
`breakfast` as a library. For a CLI that ships as a zipapp, bounding what the
released artifact can be built against is worth more than that flexibility.

**Remove the pin** once pytest-bdd ships a release that no longer uses those
APIs. Tracked in [#454](https://github.com/mrsixw/breakfast/issues/454).

The warnings are deliberately **not** filtered. They are the signal that the
upstream fix has landed: when they stop appearing, the pin can go.

## When to add a scenario

Ask what a unit test **structurally cannot see**. If the answer is "nothing",
the test belongs in `tests/test_cli.py`.

Worth a scenario:

- A new or changed **exit code**, or a new user-facing error path.
- Anything about **stdout versus stderr** that bypasses `click.echo`.
  `CliRunner` keeps the two streams apart, so `result.stdout` and
  `result.stderr` prove ordinary routing in the unit layer, but it sees only
  what is written through `sys.stdout` and `sys.stderr` during the call.
- A new **subcommand**, or a change to how the artifact is packaged or invoked.
- Anything touching **disk** — cache layers, config generation, state files.
- **Ordering** properties, such as a guard firing before any network call.
- A new **output format**, or a change to an existing one's shape.

Not worth one: filter permutations, formatting details, branch coverage. Those
belong in the unit layer, where fixtures are free and no API calls are spent.

Every live scenario costs real GitHub requests, so the suite stays deliberately
small. A scenario that merely repeats what `tests/test_cli.py` already proves is
worse than no scenario — it costs quota and implies coverage it does not add.

If a scenario needs pull-request data the fixture repo does not have, the
**inventory changes** — never the assertion. Adjusting an expected count to
match drifted fixtures destroys the guarantee the whole layer rests on.

## Environment isolation

The subprocess environment is an **allowlist**, not a blocklist: it starts empty
and copies only `PATH` (the zipapp shebang is `#!/usr/bin/env python3`) and
`TMPDIR`. Starting from nothing is what makes the "no token is set" scenarios
trustworthy.

Four traps this closes, each found the hard way:

- **`XDG_*` must be absolute.** `xdg._xdg_override` silently ignores relative
  paths and falls back to `Path.home()` — which would write into your real cache.
- **`COLUMNS` must be pinned.** `renderers` calls `shutil.get_terminal_size()`,
  which honours `COLUMNS`; unset in a pipe it falls back to 80 and the table
  starts *dropping columns*.
- **cwd must be a temp directory.** `xdg.get_config_paths()[0]` is
  `Path.cwd() / ".breakfast.toml"`, so a stray file in the repo root would
  change results.
- **`SHIV_ROOT` is session-scoped.** Otherwise each scenario re-extracts the
  1.3 MB zipapp into a fresh `HOME`.

Also set: `BREAKFAST_NO_UPDATE_CHECK=1` (or every run hits the releases API),
`TZ=UTC` and `LC_ALL=C.UTF-8`.

Assert on stderr with `in`, never equality — `cli.py` emits seasonal easter eggs
on certain dates. They are gated on colour, so `--no-colour` suppresses them.

## The fixture repository

Live scenarios query **`mrsixw/breakfast-fixtures`**, a frozen repository whose
pull requests never change. That is what lets scenarios assert exact counts
rather than vague invariants.

> **Never modify it.** Every count below is asserted in
> `tests/e2e/features/pr_listing.feature`.

| # | Title | State | Draft | Labels |
| --- | --- | --- | --- | --- |
| 1 | Open PR with no labels | open | no | — |
| 2 | Open PR labelled bug | open | no | `bug` |
| 3 | Open PR labelled enhancement | open | no | `enhancement` |
| 4 | Open PR with two labels | open | no | `bug`, `wip` |
| 5 | Draft PR awaiting work | open | yes | — |
| 6 | Second draft PR | open | yes | `enhancement` |
| 7 | Closed without merging | closed | no | — |
| 8 | Merged fixture PR | merged | no | — |

Derived expectations: default (open) **6** · `--no-drafts` **4** ·
`--drafts-only` **2** · `--label bug` **2** · `--exclude-label bug` **4** ·
`--fetch-state all` **8** · `--filter-author mrsixw` **6** ·
`--filter-author octocat` **0** · `--ignore-author mrsixw` **0**.

A **canary scenario** asserts the whole inventory in one place, so drift
produces one obvious failure rather than eight confusing ones.

### Why scoped `-o mrsixw:breakfast-fixtures`

With repo filters, `api.get_github_prs` lists the owner's repository names
(100 per page), matches the filters locally, and searches only the matching
repos. `mrsixw` has a few dozen repos, so each live scenario costs one listing
page and one search page.

The fixture repo is archived, and archived repos are skipped by default
([#473](https://github.com/mrsixw/breakfast/issues/473)), so every live scenario
passes `--include-archived`. One scenario runs without it and asserts zero PRs,
which proves the default through the real binary.

The filter is a substring/glob match, and `breakfast` does not contain
`breakfast-fixtures`, so only the fixture repo matches.

### What a single author cannot cover

All fixture PRs are authored by `mrsixw`, so these cannot be *discriminated*
end-to-end: `--filter-reviewer` (you cannot request review from yourself),
`--needs-my-review`, `--filter-approval approved` (you cannot approve your own
PR), and multi-bucket `--summarise-user-prs`.

The suite proves the *wiring* instead, via positive/negative pairs —
`--filter-author mrsixw` → 6 versus `--filter-author octocat` → 0 demonstrates
that the option reaches the filter and the filter reaches the renderer, which is
what end-to-end owes you. Multi-author combinatorics stay in `tests/test_cli.py`,
where fixtures are free.

Adding a `breakfast-fixture-bot` machine account would unlock the rest. It costs
a second credential to manage and is tracked in
[#452](https://github.com/mrsixw/breakfast/issues/452).

### Recreating it from scratch

The inventory is built by [`utils/setup_fixture_org.sh`](../../utils/setup_fixture_org.sh),
not by copy-pasting a recipe out of this document. The script is the executable
form of the table above: it creates the repository, the three labels, the eight
branches and their pull requests, applies the labels, closes fixture 7, merges
fixture 8, and then **verifies** the result really is six open / eight total /
two drafts before it will let you freeze anything.

```bash
# See what it would do, touching nothing.
./utils/setup_fixture_org.sh <org> --dry-run

# Provision for real.
./utils/setup_fixture_org.sh <org>

# Only once `make e2e` is green against the new fixtures:
./utils/setup_fixture_org.sh <org> --archive
```

Three things the script does that a fenced code block could not:

- It **refuses** to seed `mrsixw/breakfast-fixtures`. That repo is frozen and
  asserted by exact count, so the guard is case-insensitive and the only way
  past it is `--update`, which repairs rather than seeds — see below.
- It reads each pull request number back from `gh` instead of assuming they are
  numbered 1 through 8. One stray pull request would otherwise shift every later
  `gh pr edit` onto the wrong target — silently, since the labels would still
  apply cleanly to whatever they hit.
- It refuses to seed a repository that already holds pull requests, so a second
  run cannot quietly double the inventory — and refuses one holding orphaned
  `fixture-*` branches from a half-finished run, because re-pushing those would
  need a force push.

GitHub has no API for creating an organisation, so the organisation itself must
exist before you start — see [organizations/plan](https://github.com/organizations/plan).
The script checks for it and says so rather than failing eight steps later.

Archive **last**, after verifying with `make e2e` — an archived repo is
read-only, so a mistake in the inventory would need unarchiving to fix. That is
why `--archive` is opt-in rather than the default. Settings changes are also
rejected once archived, which is why the flag turns off Dependabot alerts,
issues and the wiki *before* it archives. Archiving makes those largely
redundant anyway (no bot can open a pull request on a read-only repo), but they
cost nothing and document the intent.

Archiving hides the pull requests from a default run, which skips archived
repos. The suite opts back in with `--include-archived`.

### Repairing the frozen fixtures

Freezing the repository is not the same as never touching it again. If the
inventory ever drifts — a label removed, a draft readied, a fixture deleted —
the same script repairs it in place:

```bash
# See what it would change, touching nothing.
./utils/setup_fixture_org.sh mrsixw --repo breakfast-fixtures --update --dry-run

# Repair for real. Asks you to type UNFREEZE before it unarchives anything.
./utils/setup_fixture_org.sh mrsixw --repo breakfast-fixtures --update
```

`--update` reconciles rather than seeds: for each of the eight fixtures it looks
the pull request up **by title**, creates it if it is missing, and otherwise
corrects its labels, its draft flag and its state until they match the table
above. Nothing already correct is touched, so a run against undrifted fixtures
is a read-only no-op.

The unfreezing is deliberately noisy, because an unfrozen fixture repository is
a live hazard to CI:

- It **asserts the repository is archived** before it starts. Finding it thawed
  means an earlier run never refroze it, and the inventory may have drifted
  while it was writable — so the script stops and tells a human to look.
- It **surveys the live inventory while the repository is still read-only**, and
  refuses to thaw one holding duplicate or undocumented pull requests. Neither
  can be deleted through the API, so discovering them halfway through a repair
  would be the worst of both worlds.
- It prints the exact `gh repo unarchive` command it is about to run, and will
  not run it until you type `UNFREEZE` at an interactive prompt. There is no
  non-interactive escape hatch: with no terminal, it refuses.
- The refreeze hangs off an `EXIT` trap, so it fires on success, on any failure,
  and on Ctrl-C alike. The trap is armed *before* the unarchive request is sent,
  not after it succeeds: a transport failure can still have applied the change
  server-side.
- The trap does not trust `gh repo archive`'s exit status — archiving an already
  archived repository is an error too. It asks the repository what state it is
  actually in, and if that is anything but archived it shouts, prints the manual
  `gh repo archive` command, and **exits 75 even when the repair itself
  succeeded**. A green exit is how a tired human decides it is safe to walk
  away, so an unconfirmed refreeze must never produce one.
- It leaves `main` alone. Update mode only reconciles pull requests; it will not
  rewrite the README of a repository it just unfroze.

One drift it cannot repair: a fixture that has been **merged** when the
inventory says it should be open or closed. A merge cannot be undone through the
API, so the script dies and says the repository must be rebuilt elsewhere.

## Cost and flakiness

Roughly 80 API requests per full live run: each scenario costs one GraphQL
listing page and one search page, plus one REST call per pull request. Against 5000/hour that is
comfortable, but note CI triggers on both `push` and `pull_request`, so a branch
push runs it twice.

`--checks` and `--approvals` are deliberately **not** exercised live: checks
cost two REST calls per PR, and approvals add a batched GraphQL request plus a
branch-protection lookup per base branch, for little return over the unit
tests.

`api.py` already retries `{502, 503, 504}` up to `MAX_RETRIES`, which absorbs
most transient failures; a 90-second subprocess timeout sits on top.
`pytest-rerunfailures` is deliberately **not** used — it converts real breakage
into intermittent noise. A failure should be read, not retried.

## CI

The `e2e` job runs `needs: [build]` and `release` is gated behind it, which is
issue #99's "post-build but before release". It downloads the artifact the
`build` job produced rather than rebuilding, so the bits under test are the bits
that ship.

Two details that will otherwise cost an afternoon:

- Artifacts travel as zips and **do not preserve the executable bit**, hence the
  `chmod +x` step.
- The job uses the built-in `secrets.GITHUB_TOKEN`, which is provided read-only
  to pull requests from forks and can read public repositories. Verified
  sufficient for the live scenarios in CI, so there is **no fork guard** and
  forks run the full suite. If a scenario ever needs `secrets.GH_TOKEN`, a guard
  skipping fork pull requests must come back — `secrets.*` is not exposed to
  them, and the job would fail rather than skip.
