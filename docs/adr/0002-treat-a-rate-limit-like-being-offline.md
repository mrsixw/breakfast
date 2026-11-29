# 0002. Treat a rate limit like being offline

Status: Accepted. Reconstructed from [issue 392](https://github.com/mrsixw/breakfast/issues/392),
[PR #393](https://github.com/mrsixw/breakfast/pull/393) and
[`docs/design/rate-limit-fallback.md`](../design/rate-limit-fallback.md).

## Prior state

Hitting a rate limit ended the run with an error and no output.

## Decision

One handler around every fetch phase catches a rate limit. The first limit sets
a shared stop signal so that no worker sends another request. The run then
serves the full cache at any age, with a banner on stderr, and exits 0. It never
mixes that cache with fresh per-repo entries and never writes partial results
back. A 429, a `Retry-After`, a "rate limit exceeded" body and a GraphQL
`RATE_LIMITED` on a 200 all count as limits; an ordinary 403 does not.

## Alternatives

- A handler per phase, with per-pool stop events and a lock: built, then removed
  in review in favour of one handler and one signal.
- Mixing the stale full cache with fresh per-repo entries: rejected, because a
  PR could be shown with another PR's check status.
- Failing as before: rejected, because a user with a cache gets nothing.

## Consequences

Users can see very old data, so the banner is part of the contract. Exit status
is 0 on fallback and non-zero only when there is no cache or `--no-cache` is
set. Any new fetch phase must sit inside the single handler. Because fallback
serves data of any age, a cache shared between tokens became a lasting leak;
see [ADR 0003](0003-scope-the-cache-to-the-token.md).
