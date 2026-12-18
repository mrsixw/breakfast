# 0005. Make the CLI a Click group with subcommands

Status: Accepted. Reconstructed from [issue 412](https://github.com/mrsixw/breakfast/issues/412),
[issue 416](https://github.com/mrsixw/breakfast/issues/416),
[PR #418](https://github.com/mrsixw/breakfast/pull/418),
[`a1ecabd`](https://github.com/mrsixw/breakfast/commit/a1ecabd) and
[PR #486](https://github.com/mrsixw/breakfast/pull/486).

## Prior state

`breakfast` was one `@click.command` with about 60 options. Shell completions
came from a `--completion` flag.

## Decision

Make the entry point `@click.group(invoke_without_command=True)` with every
option on the group callback, and add `completions` and `update` as
subcommands. The callback returns early when a subcommand is invoked, so that
`breakfast completions bash` does not fetch PRs. Deprecate `--completion` for
one release, with the notice on stderr because its stdout is `eval`'d, then
remove it as a breaking change.

## Alternatives

- Keep the `--completion` flag: rejected, to match the sibling CLIs (`jeeves`,
  `five-clis`), and because a global flag is parsed on every invocation.

## Consequences

The group callback is the program, so every new subcommand relies on the
early-return guard in `cli.py`. No option may use `required=True` or `prompt=`,
because either would fire before a subcommand runs. Scripts that used
`--completion` broke at the removal.
