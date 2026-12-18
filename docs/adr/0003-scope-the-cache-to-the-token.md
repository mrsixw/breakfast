# 0003. Scope the cache to the token

Status: Accepted. Reconstructed from [issue 523](https://github.com/mrsixw/breakfast/issues/523),
[`3fec440`](https://github.com/mrsixw/breakfast/commit/3fec440),
[`fdf1cb0`](https://github.com/mrsixw/breakfast/commit/fdf1cb0) and
[`fd4b654`](https://github.com/mrsixw/breakfast/commit/fd4b654).

## Prior state

Cache files were keyed by owner and filter only, so one token's cache answered
for another. A token with narrow access could be shown PRs that only a broader
token could see, and [ADR 0002](0002-treat-a-rate-limit-like-being-offline.md)'s
any-age fallback made that window unbounded. A review of
[PR #393](https://github.com/mrsixw/breakfast/pull/393) found it.

## Decision

Name every PR-data cache file with the token key (a truncated SHA-256 of the
token) under a new `v2/` directory. Every cache function takes the token as a
required keyword argument. On the first run after upgrading, delete the old
unscoped files by exact name, with a notice on stderr. The login cache,
`user.json`, maps each token key to its login. The token itself is never
written to disk.

## Alternatives

- Leave the cache shared: rejected as a data leak.
- Separate identity files per token, read before asking GitHub for the login:
  built, then reverted to the single `user.json`.

## Consequences

The on-disk layout is versioned. Upgrading discards each user's cache once.
Supporting several tokens in one run would need further changes.
