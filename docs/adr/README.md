# Architecture decision records

Decisions that are hard to reverse, surprising without context, and a real
trade-off. Records marked *Reconstructed* were written after the fact from the
project history; their sources are linked.

An ADR records why a choice was made at the time, mainly for agents and future
maintainers; how a feature works now belongs in the living
[design docs](../design/README.md). ADRs are never rewritten with hindsight.
When new information challenges one, a new ADR with status Proposed says so,
and the original gains only a pointer to it.

| ADR | Decision |
| --- | --- |
| [0001](0001-discover-prs-with-sliced-graphql-search.md) | Discover PRs with one date-sliced GraphQL search |
| [0002](0002-treat-a-rate-limit-like-being-offline.md) | Treat a rate limit like being offline |
| [0003](0003-scope-the-cache-to-the-token.md) | Scope the cache to the token |
| [0004](0004-end-to-end-tests-drive-the-built-binary.md) | End-to-end tests drive the built binary |
| [0005](0005-make-the-cli-a-click-group.md) | Make the CLI a Click group with subcommands |
| [0006](0006-ship-a-shiv-zipapp-released-by-git-mkver.md) | Ship a shiv zipapp, released on every merge by git-mkver |
| [0007](0007-reconsider-shipping-on-the-users-python.md) | Proposed: reconsider shipping on the user's Python |
