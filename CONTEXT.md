# breakfast domain context

The project's own words, each with a tight definition and where it lives in the
code. Vocabulary only: behaviour belongs in `docs/manual/`, intent in
`docs/design/`, and hard-to-reverse decisions in `docs/adr/`. Definitions
describe the code as built; where a design doc says otherwise, the code wins
and the doc is out of date.

## Querying GitHub

- **owner**: the GitHub account, organisation or user, whose pull requests are
  listed. `--owner`/`-o`, config key `owner`. Replaces *organization*, which
  survives as deprecated `--org`/`--organization` and as `org` in internal names
  (`_parse_org_spec`, `make_cache_key(org, ...)`).
- **owner spec**: an `owner:repo` value given to `-o`, which overrides the
  global repo filter for that owner; `owner:` means every repo. `cli._parse_org_spec`.
- **repo filter**: substring or glob patterns choosing which repositories are
  searched, ORed together. `--repo-filter`/`-r`; its inverse is `--exclude-repo`
  (config `exclude-repos`).
- **discovery**: the first fetch phase, which finds PR URLs with a GraphQL
  search rather than by listing repositories. See
  [ADR 0001](docs/adr/0001-discover-prs-with-sliced-graphql-search.md). `api.py`.
- **search slice**: one `created:` date range of a discovery search, used to
  stay under GitHub's 1,000-result cap. `constants.SEARCH_*`.
- **detail fetch**: the phase after discovery that fetches each PR's details,
  checks and approvals in parallel.
- **workers**: threads in the detail fetch (`--workers`, default 64). Discovery
  uses its own smaller pool, `constants.SEARCH_WORKERS`.
- **fetch state / filter state**: `--fetch-state` is which PR states GitHub is
  asked for (`open`, `closed`, `merged`, `all`); `--filter-state` is which
  fetched PRs are shown (`open`, `closed`, `draft`). In filter state `open`
  excludes drafts; in fetch state it includes them.

## Filtering and showing PRs

- **draft**: a PR GitHub marks as a draft. Hidden by `--no-drafts`, isolated by
  `--drafts-only` or `--filter-state draft`.
- **mine-only / needs-my-review**: identity filters on the token's own login, as
  author or as requested reviewer. `--filter-author` and `--filter-reviewer` are
  the explicit-login equivalents.
- **ignore-author / filter-author**: `--ignore-author` hides authors and adds to
  the config list; `--filter-author` shows only those authors and replaces it.
- **stale / inactive**: *stale* means created more than N days ago
  (`--filter-stale`); *inactive* means not updated for N days
  (`--filter-inactive`). Stale is about age, not activity.
- **check status**: a PR's CI result: `pass`, `fail`, `pending` or `none`.
  `--checks`, `--filter-check`; `ui.format_check_status`.
- **approval status**: a PR's review state, `approved`, `changes` or `pending`,
  with current and required counts. `--approvals`, `--filter-approval`; the
  column header is *Approved*.
- **mergeable**: GitHub's lazily computed mergeability, from two fields. The
  column shows `mergeable_state` as GitHub reports it (`clean`, `dirty`,
  `behind`, `blocked`, `unstable`, `unknown`), or `computing` while the
  `mergeable` flag is unset (`ui.format_mergeable_status`). The filter
  `--filter-mergeable` reads only the flag, as `clean` (true), `conflict`
  (false) or `unknown` (unset) (`config.filter_pr_details`). So the filter's
  `clean` currently includes PRs the column shows as behind, blocked or
  unstable, until the filter takes the column's values
  ([issue 539](https://github.com/mrsixw/breakfast/issues/539)).
- **comments**: as built, the Comments column counts inline review comments
  only (`review_comments`), while legendary PRs and the summary views count
  conversation plus review comments (`comments + review_comments`). JSON and
  template output keep GitHub's two fields separately. The column is due to
  show the total ([issue 539](https://github.com/mrsixw/breakfast/issues/539)).
- **legendary PR**: open 30+ days with 100+ comments, counting conversation and
  review comments together. Marked ⚔️ on the State cell.
  `renderers.is_legendary`, `constants.LEGENDARY_*`.
- **ghost**: GitHub's stand-in author for a deleted account.
  `constants.GHOST_AUTHOR`.

## Output

- **columns / optional columns**: the table layout. Optional columns (`age`,
  `checks`, `approvals`, `head-branch`, `base-branch`, `reviewers`, `labels`) are
  off until a flag or a `columns` config entry turns them on. A column's
  *identifier* is its config name; its *header* is the displayed text
  (`constants.COLUMN_DISPLAY_NAMES`).
- **auto-fit**: on a TTY, shrinking the table to the terminal width by dropping
  or abbreviating columns in a fixed order (`constants.DROPPABLE_COLUMNS`).
  *Table fitting* in older text.
- **header style / status style**: `--header-style` sets header text (`full`,
  `short`, `emoji`, `short_emoji`); `--status-style` sets how status cells render
  (`emoji`, `ascii`).
- **output format**: `--format` chooses `table`, `json`, `markdown`, `csv` or
  `template`. **Summary views** (`--summarise-user-prs`, `--summarise-repo-prs`)
  replace the table with counts.
- **stdout/stderr discipline**: data goes to stdout; progress, warnings and
  banners go to stderr, so every format pipes cleanly.
- **progress line**: the stderr line where each breakfast emoji is one unit of
  work done. `constants.BREAKFAST_ITEMS`, `RETRY_EMOJI`.

## Caching and degraded runs

- **cache**: the optional, off-by-default on-disk store of API results.
  `--cache/--no-cache`, config `cache`; `cache.py`.
- **cache layers**: the **full cache** (`prs_`, the complete result, written in
  one go), the GraphQL URL list (`graphql_`), the per-repo bundle (`pr_repo_`)
  and repo names (`repos_`). Code comments number them Layer 1, 2 and 2.5.
- **full cache**: the only layer that holds a coherent answer, and the only one
  used for fallback. `cache.read_pr_cache`; read as the *degraded cache* in
  `cli._read_degraded_cache`.
- **TTL**: how long a cached result counts as fresh (`--cache-ttl`, default 300s,
  `s/m/h` suffixes). Repo names have their own fixed TTL
  (`REPOSITORY_NAMES_CACHE_TTL`); offline mode and fallback ignore TTL.
- **token key**: the first 16 hex characters of the SHA-256 of the GitHub token.
  Every cache file and login entry is scoped by it; the token itself is never
  written. `cache._token_key`. See
  [ADR 0003](docs/adr/0003-scope-the-cache-to-the-token.md).
- **cache schema directory**: `v2/`, the versioned directory holding PR-data
  files; `cache.migrate_legacy_cache` deletes the old unscoped files once.
- **login cache**: `user.json`, mapping a token key to its GitHub login, read only
  when GitHub cannot be asked.
- **refresh / refresh-prs**: `--refresh` bypasses every layer and rewrites them;
  `--refresh-prs` refetches PR details but reuses discovery.
- **offline mode**: serving the full cache regardless of TTL without touching the
  network. Asked for with `--offline`, or entered automatically by fallback; the
  code's `offline_mode` is true in both cases.
- **rate-limit fallback**: on a spent rate limit, showing the full cache at any
  age with a stderr banner and exiting 0. See
  [ADR 0002](docs/adr/0002-treat-a-rate-limit-like-being-offline.md).
  `cli._handle_rate_limit`.
- **primary / secondary rate limit**: the hourly budget, per resource (`rest`,
  `graphql`), versus GitHub's abuse throttle, which pauses and retries.
  `api.GitHubRateLimitError`, `GitHubSecondaryRateLimitError`.
- **stop signal**: the shared record of the first rate limit hit, which makes
  every other worker stop sending. `api._rate_limit_stop`.

## Seasonal colour

- **seasonal colour**: holiday-driven colouring of PR titles and numbers.
  `ui.apply_seasonal_colour`, `constants.SEASONAL_PALETTES`.
- **seasonal calendar**: a named function from a date to the holidays that drive
  seasonal colour, chosen by config `seasonal-calendar`: `western`,
  `east-asian`, `hindu`, `islamic`, `jewish`, `sikh`, `rainbow` or `off`.
  `ui.CALENDARS` holds all but `off`, which `ui.py` checks for directly. *Calendar* here is cultural, nothing to do with dates in
  filters or caching.
- **January is purple**: January overrides every calendar except `rainbow`.
- **easter egg**: means two things: the hidden recipe flags (`--pizza`,
  `--cake`), and seasonal colour as a whole. Neither is the holiday Easter,
  which is a calendar entry.

## Testing and release

- **test layers**: unit, CLI, shell and end-to-end. Anything that fakes part of
  the system under test is a unit test. See `docs/design/testing.md` and
  [ADR 0004](docs/adr/0004-end-to-end-tests-drive-the-built-binary.md).
- **fixture repo**: `mrsixw/breakfast-fixtures`, the frozen, archived repository
  whose PR counts end-to-end tests assert exactly.
- **update check**: the background check for a newer release
  (`--no-update-check` disables it), distinct from the `update` subcommand that
  replaces the binary and from `--update-config`. `updater.py`.
