# 0001. Discover PRs with one date-sliced GraphQL search

Status: Accepted. Reconstructed from [PR #474](https://github.com/mrsixw/breakfast/pull/474),
[issue 473](https://github.com/mrsixw/breakfast/issues/473) and
[`1d6cb20`](https://github.com/mrsixw/breakfast/commit/1d6cb20).

## Prior state

Discovery listed every repository of an owner, about one request per 25
repositories in sequence, then fetched PRs repository by repository. Large
owners took ten minutes or more.

## Decision

Find open PRs with a GraphQL `search`. When a result set is too large, split it
into `created:` date slices fetched in parallel, so that no slice reaches
GitHub's 1,000-result cap. Skip archived repositories by default;
`--include-archived` opts back in and is cached separately.

## Evidence

On an owner with 3,320 repositories, discovery fell from 236s to 30s
([`1d6cb20`](https://github.com/mrsixw/breakfast/commit/1d6cb20)).

## Alternatives

- Keep walking repositories: rejected on cost, which grew with repository count.
- One unsliced search: rejected because results past the 1,000th are silently
  missing.

## Consequences

Cost now scales with PR count, not repository count. Archived repositories
vanished from the default output, which was a visible behaviour change. The
slicing logic and its awareness of the search cap are permanent complexity, and
the cache keys depend on `--include-archived`.
