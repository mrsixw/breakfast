# 0004. End-to-end tests drive the built binary

Status: Accepted. Reconstructed from [issue 99](https://github.com/mrsixw/breakfast/issues/99),
[PR #279](https://github.com/mrsixw/breakfast/pull/279),
[`63d19f2`](https://github.com/mrsixw/breakfast/commit/63d19f2) and
[`docs/design/testing.md`](../design/testing.md).

## Prior state

31 "integration" tests ran the CLI in-process with the API monkeypatched. They
duplicated the unit tests, and two did not check what their names claimed.

## Decision

Delete them. A pytest-bdd suite in `tests/e2e/` runs the built `./breakfast`
zipapp as a subprocess with an allowlisted environment. Live scenarios assert
exact counts against `mrsixw/breakfast-fixtures`, a frozen, archived repository.
The CI `e2e` job tests the artifact the `build` job produced and gates
`release`. The rule that separates layers: anything that fakes part of the
system under test is a unit test.

## Alternatives

- Keep and extend in-process tests: rejected as duplicating units while proving
  nothing about the shipped binary.
- Assert invariants instead of exact counts: rejected; a fixture repository
  makes counts deterministic.
- Rebuild inside the `e2e` job: rejected, so that the bits under test are the
  bits shipped.

## Consequences

Live scenarios depend on an external repository and a token. The fixture repo
must be unarchived to change, and assertions must never be loosened to match
drift. The `pytest<10` pin is load-bearing, because pytest-bdd breaks on
pytest 10 and that would block releases
([PR #455](https://github.com/mrsixw/breakfast/pull/455)).
