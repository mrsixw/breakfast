# Options Reference

## Required options

### `--owner`, `-o`

The GitHub owner (organization or personal account) to query for pull requests.
Repeat the flag to query multiple owners at once — their PRs are combined and deduplicated.

You can optionally append a **scoped repo filter** to any owner using a colon separator:

| Flag form | Behaviour |
| --- | --- |
| `-o my-org` | Use the global `-r` filter (or all repos if no `-r`) |
| `-o my-org:api` | Override: only repos matching `api` for this owner |
| `-o my-org:` | Override: all repos for this owner, ignoring any global `-r` |

```bash
breakfast -o my-org -r my-app                           # global filter
breakfast -o my-org -o another-org                      # two owners, no filter
breakfast -o my-org -o another-org -r platform          # global filter for both owners
breakfast -o my-org:api -o another-org:platform         # per-owner filters
breakfast -o my-org:api -o another-org -r platform      # scoped for my-org, global for another-org
breakfast -o my-org: -o another-org -r platform         # all repos for my-org; filtered for another-org
```

Config key supports both a single string and a list, with optional scoped filters:

```toml
# Single owner
owner = "my-org"

# Multiple owners
owner = ["my-org", "another-org"]

# Per-owner scoped filters
owner = ["my-org:api", "another-org:platform"]

# Mixed: scoped for one, global -r for the other
owner = ["my-org:api", "another-org"]
```

> **Deprecated aliases:** `--org` and `--organization` still work but print a deprecation
> warning to stderr. The config key `organization` is also accepted but deprecated —
> rename it to `owner`. Both deprecated forms will be removed in a future release.

### `--repo-filter`, `-r`

Filter repositories by name. Repeat the flag to include multiple repos — a PR is included
if its repo matches **any** of the supplied filters (OR logic).

Each filter supports both substring matching and glob patterns:

- **Plain string** (no glob characters): substring match — `platform` matches `"platform-api"`, `"my-platform"`, `"happyplatform"`.
- **Glob pattern** (contains `*`, `?`, or `[`): uses shell-style glob matching via `fnmatch`.

```bash
breakfast -o my-org -r platform              # substring: matches "platform-api", "my-platform"
breakfast -o my-org -r "platform-*"          # glob: matches "platform-api", "platform-web"
breakfast -o my-org -r api -r platform       # two filters: matches either
breakfast -o my-org -r api -r "service-?"   # mix of substring and glob
```

Config key supports both a single string and a list:

```toml
# Single filter
repo-filter = "platform"

# Multiple filters
repo-filter = ["api", "platform", "service-*"]
```

Glob matching is case-sensitive and uses Python's `fnmatch` semantics. To match all repos, omit `-r` entirely.

### `--exclude-repo`

Exclude repositories matching a pattern from the results. Supports the same glob syntax as `--repo-filter`. Repeat the flag to exclude multiple patterns (OR logic).

```bash
breakfast -o my-org --exclude-repo "old-*"                      # exclude repos starting with "old-"
breakfast -o my-org --exclude-repo "infra-*" --exclude-repo "archived-*"
breakfast -o my-org -r "platform" --exclude-repo "platform-legacy"
```

Can also be set persistently in the config file:

```toml
exclude-repos = ["old-*", "infra-*"]
```

When used with `--repo-filter`, the include filter is applied first, then exclusions are removed from the resulting set.

## Filtering options

### `--ignore-author`

Exclude PRs by author login (case-insensitive). Can be repeated for multiple authors.

```bash
breakfast -o my-org -r my-app \
  --ignore-author dependabot[bot] \
  --ignore-author renovate[bot]
```

Without `--ignore-author`, bot PRs appear in the output:

```text
+---------+----------------+-------------------------------+------------------+---------+-------+---------+-------------+----------+--------------+--------+
|         | Repo           | PR Title                      | Author           | State   | Files | Commits |    +/-      | Comments | Mergeable?   | Link   |
+---------+----------------+-------------------------------+------------------+---------+-------+---------+-------------+----------+--------------+--------+
|       0 | platform-api   | Add user search               | alice            | open    |   3   |    1    |  +42/-10    |    0     | ✅ (clean)   | PR-142 |
|       1 | platform-api   | Bump lodash from 4.17 to 4.18 | dependabot[bot]  | open    |   1   |    1    |  +3/-3      |    0     | ✅ (clean)   | PR-141 |
|       2 | platform-api   | Fix login bug                 | bob              | open    |   1   |    1    |  +5/-2      |    3     | ✅ (clean)   | PR-138 |
+---------+----------------+-------------------------------+------------------+---------+-------+---------+-------------+----------+--------------+--------+
```

With `--ignore-author dependabot[bot]`, the bot PR is excluded:

```text
+---------+----------------+-----------------+--------+---------+-------+---------+------------+----------+--------------+--------+
|         | Repo           | PR Title        | Author | State   | Files | Commits |    +/-     | Comments | Mergeable?   | Link   |
+---------+----------------+-----------------+--------+---------+-------+---------+------------+----------+--------------+--------+
|       0 | platform-api   | Add user search | alice  | open    |   3   |    1    |  +42/-10   |    0     | ✅ (clean)   | PR-142 |
|       1 | platform-api   | Fix login bug   | bob    | open    |   1   |    1    |  +5/-2     |    3     | ✅ (clean)   | PR-138 |
+---------+----------------+-----------------+--------+---------+-------+---------+------------+----------+--------------+--------+
```

### `--filter-author`

Show only PRs raised by a specific author login (case-insensitive) — the sunny-side-up counterpart to `--ignore-author`. Repeat the flag to include any of the given authors (OR logic).

```bash
breakfast -o my-org --filter-author alice                          # only alice's PRs
breakfast -o my-org --filter-author alice --filter-author bob      # alice OR bob
breakfast -o my-org --filter-author 'dependabot[bot]' --no-drafts  # bot PRs, no drafts
```

Can also be set persistently in the config file:

```toml
filter-author = ["alice", "bob"]
```

Passing `--filter-author` on the command line **replaces** the config list for that run, the same way `--repo-filter` does — so a single flag narrows the run without fighting your config file.

If the same login appears in both `--filter-author` and `--ignore-author`, **exclusion wins** and the PR is hidden. Composable with `--mine-only`, which intersects rather than unions (the result is empty unless you name yourself, but breakfast won't error).

### `--fetch-state`

Control which PR states are **fetched** from GitHub. By default only open PRs are
retrieved. Each value fetches only the PRs in that state, so only `all` mixes
open PRs with the others.

| Value | Fetches |
| --- | --- |
| `open` (default) | PRs that are still open |
| `closed` | PRs closed **without** being merged |
| `merged` | PRs that were merged |
| `all` | every state, open included |

Want everything that is no longer open? Use `all`: `closed` leaves out merged
PRs.

```bash
breakfast -o my-org -r platform --fetch-state closed    # closed PRs only
breakfast -o my-org -r platform --fetch-state merged    # merged PRs only
breakfast -o my-org -r platform --fetch-state all       # every state
```

> **Note:** Fetching closed or merged PRs can be significantly slower since
> there are usually many more of them. Combine with `--limit` to keep output
> manageable.

Config key: `fetch-state = "open"`

### `--include-archived`

Include PRs in **archived** repositories. By default they are skipped: an
archived repo is read-only, so nobody can review, merge or close its PRs.

```bash
breakfast -o my-org                       # archived repos skipped
breakfast -o my-org --include-archived    # archived repos included
```

Runs with and without this flag are cached separately.

Config key: `include-archived = false`

### `--filter-state`

Only show PRs with a specific state. Accepted values: `open`, `closed`, `draft`. Repeat the flag to match multiple states.

`open` matches PRs that are open and ready for review, excluding drafts. `closed`
matches all closed PRs, including PRs closed while still drafts. `draft` matches
PRs where `draft=true`. Values use OR logic, so combine `open` and `draft` when
you want all open work:

```bash
breakfast -o my-org -r my-app --filter-state open                       # ready, open PRs only
breakfast -o my-org -r my-app --filter-state draft                      # only draft PRs
breakfast -o my-org -r my-app --filter-state open --filter-state draft  # ready and draft PRs
breakfast -o my-org -r my-app --filter-state closed                     # all closed PRs
```

### `--filter-check`

Only show PRs whose CI check result matches the given value. Accepted values: `pass`, `fail`, `pending`, `none`. Repeat the flag to match multiple results. Automatically enables the `--checks` column.

```bash
breakfast -o my-org -r my-app --filter-check fail                        # failing checks only
breakfast -o my-org -r my-app --filter-check fail --filter-check pending  # failing or in-progress
```

### `--filter-approval`

Only show PRs with a specific review approval status. Accepted values: `approved`, `pending`, `changes`. Repeat the flag to match multiple statuses.

```bash
breakfast -o my-org -r my-app --filter-approval approved                           # fully approved PRs
breakfast -o my-org -r my-app --filter-approval changes                            # PRs with changes requested
breakfast -o my-org -r my-app --filter-approval pending --filter-approval changes  # needs attention
```

> **Note:** Review and check statuses are cached alongside PR details, so repeated runs with these flags skip redundant API calls.

### `--filter-mergeable`

Only show PRs with a specific mergeable status. Accepted values: `clean` (no conflicts), `conflict` (needs a rebase), `unknown` (GitHub is still computing mergeability). Repeat the flag to match multiple statuses (OR logic).

```bash
breakfast -o my-org --filter-mergeable conflict                                           # needs a rebase
breakfast -o my-org --filter-mergeable clean --filter-approval approved                   # ready to merge
breakfast -o my-org --filter-mergeable conflict --filter-mergeable unknown                # needs attention
```

> **Note:** GitHub computes mergeability lazily — a PR may briefly appear as `unknown` immediately after a push while GitHub catches up. See [Troubleshooting](troubleshooting.md#mergeable-status-shows-unknown-unexpectedly) for details.

### `--filter-reviewer`

Only show PRs that have a specific user listed as a requested reviewer. Matching is **case-insensitive**. Repeat the flag to include any of the given reviewers (OR logic).

```bash
breakfast -o my-org --filter-reviewer alice              # PRs requesting review from alice
breakfast -o my-org --filter-reviewer alice --filter-reviewer bob
```

### `--label`

Only show PRs that have a specific label. Matching is **case-insensitive** and supports
**glob patterns** (`*`, `?`, `[`), using the same syntax as `--repo-filter`. Repeat the flag
to match any of the given labels (OR logic — see `--label-match` to require all of them).

```bash
breakfast -o my-org --label bug                          # only PRs labelled "bug"
breakfast -o my-org --label bug --label enhancement      # PRs with "bug" OR "enhancement"
breakfast -o my-org --label 'area/*'                     # every area/… label
```

Enable in config:

```toml
label = ["bug", "area/*"]
```

Passing `--label` on the command line **replaces** the config list for that run, so a one-off
filter does not have to fight your saved defaults.

> A label whose name literally contains `*`, `?` or `[` cannot be matched exactly, as those
> characters are interpreted as glob metacharacters.

### `--label-match`

Control whether `--label` requires **any** of the given labels (the default) or **all** of
them. Choices: `any`, `all`.

```bash
# PRs that are both a bug AND high priority
breakfast -o my-org --label bug --label priority-high --label-match all
```

Enable in config:

```toml
label-match = "all"
```

### `--exclude-label`

Exclude PRs that have a specific label. Matching is **case-insensitive** and glob-aware, the
same as `--label`. Repeat to exclude any of the given labels. A PR is hidden if it carries
**any** excluded label, whatever `--label-match` is set to.

```bash
breakfast -o my-org --exclude-label wip                  # hide WIP PRs
breakfast -o my-org --exclude-label wip --exclude-label blocked
breakfast -o my-org --exclude-label 'wip*'               # wip, wip-backend, wip/ui…
```

Enable in config:

```toml
exclude-label = ["wip", "do-not-merge"]
```

Unlike `--label`, passing `--exclude-label` on the command line **adds to** the config list
rather than replacing it — exclusions are additive, so your saved "never show me this" rules
keep applying.

### `--filter-stale`

Only show PRs that have been open for more than N days (based on creation date). Pairs naturally with `--age` to see the age column. N must be `0` or greater.

```bash
breakfast -o my-org --filter-stale 14         # PRs open for more than 14 days
breakfast -o my-org --filter-stale 30 --age   # stale PRs with age column visible
```

### `--filter-inactive`

Only show PRs that have not been updated in the last N days. Useful for surfacing PRs that need a nudge. N must be `0` or greater.

```bash
breakfast -o my-org --filter-inactive 7       # not updated in the last 7 days
breakfast -o my-org --filter-stale 14 --filter-inactive 3
```

### `--search`, `-s`

Filter PRs by title. Accepts a plain string or a regular expression pattern; matching is always **case-insensitive**.

```bash
breakfast -o my-org -r platform --search hotfix         # plain string
breakfast -o my-org -r platform -s "^feat"              # regex: titles starting with "feat"
breakfast -o my-org -r platform -s "fix|chore"          # regex: either word
```

If no PRs match the pattern, a friendly message is shown:

```text
🔍 No PRs matched 'hotfix'
```

If the pattern is not valid regex, breakfast exits immediately with an error:

```text
Error: --search pattern is not valid regex: unterminated character set at position 0
```

### `--mine-only`

Show only PRs authored by the currently authenticated GitHub user (determined from `GH_TOKEN`, or `GITHUB_TOKEN` as a fallback).

```text
$ breakfast -o my-org -r platform --mine-only
Fetching my-org PRs...🥐...Done
Processing platform PRs...🍳...Done
+---------+----------------+-----------------+--------+---------+-------+---------+------------+----------+--------------+--------+
|         | Repo           | PR Title        | Author | State   | Files | Commits |    +/-     | Comments | Mergeable?   | Link   |
+---------+----------------+-----------------+--------+---------+-------+---------+------------+----------+--------------+--------+
|       0 | platform-api   | Add user search | alice  | open    |   3   |    1    |  +42/-10   |    0     | ✅ (clean)   | PR-142 |
+---------+----------------+-----------------+--------+---------+-------+---------+------------+----------+--------------+--------+
```

### `--needs-my-review`

Show only PRs where the authenticated GitHub user (determined from `GH_TOKEN`, or `GITHUB_TOKEN` as a fallback) is a requested reviewer. Ideal for the morning triage: skip everything that isn't waiting on you.

```bash
breakfast -o my-org --needs-my-review
breakfast -o my-org --needs-my-review --checks --age --sort age --reverse
```

Can also be set in the config file:

```toml
needs-my-review = true
```

Composable with all other filters, including `--mine-only` (the intersection of PRs you authored and PRs awaiting your review is usually empty, but breakfast won't error).

Config key: `needs-my-review = false`

### `--no-drafts`

Exclude draft PRs from results. Useful when you only want to review PRs that are ready for review.

```bash
breakfast -o my-org -r platform --no-drafts
```

Can also be set in the config file:

```toml
no-drafts = true
```

### `--drafts-only`

Show only draft PRs. Useful for checking what's still in progress across your org.

```bash
breakfast -o my-org -r platform --drafts-only
```

`--no-drafts` and `--drafts-only` are mutually exclusive — using both together is an error.

## Display options

### `--age`

Add an "Age" column showing the number of days since each PR was created. Displayed between "Comments" and "Mergeable?" columns.

```text
$ breakfast -o my-org -r platform --age
Fetching my-org PRs...🥐...Done
Processing platform PRs...🍩🧇...Done
+---------+----------------+-----------------+--------+---------+-------+---------+------------+----------+------+--------------+--------+
|         | Repo           | PR Title        | Author | State   | Files | Commits |    +/-     | Comments | Age  | Mergeable?   | Link   |
+---------+----------------+-----------------+--------+---------+-------+---------+------------+----------+------+--------------+--------+
|       0 | platform-api   | Add user search | alice  | open    |   3   |    1    |  +42/-10   |    0     |   2  | ✅ (clean)   | PR-142 |
|       1 | platform-api   | Fix login bug   | bob    | open    |   1   |    1    |  +5/-2     |    3     |  14  | ✅ (clean)   | PR-138 |
|       2 | platform-ui    | Update nav bar  | carol  | open    |  12   |    4    |  +280/-95  |    1     |  31  | ❌ (dirty)   | PR-87  |
+---------+----------------+-----------------+--------+---------+-------+---------+------------+----------+------+--------------+--------+
```

### `--format`

Choose the output format. Accepted values: `table` (default), `json`, `markdown`, `csv`, `template`.

```text
breakfast -o my-org -r platform --format markdown
breakfast -o my-org -r platform --format json
breakfast -o my-org -r platform --format csv
breakfast -o my-org -r platform --format template --template "{repo}: {title}"
```

You can also set a persistent default in your config file:

```toml
format = "csv"
```

See [Output Formats](output-formats.md) for full details on each format.

### `--template`

A Python format string used to print custom per-PR output. One line is printed per PR with the template fields substituted.

> [!NOTE]
> Specifying `--template <value>` automatically implies `--format template` unless an explicit overriding `--format` (or `--json`/`--markdown`) is also specified.

Available fields:

| Field                    | Description                          |
|--------------------------|--------------------------------------|
| `{repo}`                 | Repository name                      |
| `{title}`                | PR title                             |
| `{author}`               | Author GitHub login                  |
| `{url}`                  | PR URL                               |
| `{state}`                | PR state (`open`, `closed`)          |
| `{number}`               | PR number                            |
| `{created_at}`           | ISO 8601 creation timestamp          |
| `{updated_at}`           | ISO 8601 last-updated timestamp      |
| `{additions}`            | Lines added                          |
| `{deletions}`            | Lines deleted                        |
| `{changed_files}`        | Files changed                        |
| `{commits}`              | Commit count                         |
| `{review_comments}`      | Review comment count                 |
| `{labels}`               | Pipe-separated label names           |
| `{requested_reviewers}`  | Pipe-separated reviewer logins       |

```bash
breakfast -o my-org --format template --template "{repo}: {title} by {author} — {url}"
breakfast -o my-org --format template --template "{number}\t{title}\t{url}"
```

Standard Python format specs are supported, so `{title:>30}` and `{additions:05d}` work as you would expect.

Templates are validated **before any row is printed**, so a broken template never leaves partial output on stdout for a script to misread. breakfast exits with code 1 and a message on stderr for:

- unknown fields — `{nope}`
- unbalanced or stray braces — `{title`, `title}` (use `{{` and `}}` for literal braces)
- positional fields — `{0}`; only the named fields above are supported
- format specs that do not apply to the field's type — `{title:d}`
- field widths above 10,000 — `{title:>99999999999}`. Padding is capped because a large enough width builds a multi-gigabyte string before anything can report an error.

The same validation applies whether the template comes from `--template` or the `template` config key.

Config keys: `format = "template"` and `template = "{repo}: {title} ({url})"`

### `--markdown`

Alias for `--format markdown`. Renders a GitHub-flavoured Markdown table. Progress messages are sent to stderr so Markdown output can be redirected cleanly.

```text
breakfast -o my-org -r platform --markdown 2>/dev/null > prs.md
```

### `--json`

Alias for `--format json`. Output results as JSON instead of a terminal table. Progress messages are sent to stderr so JSON output can be piped cleanly.

```text
$ breakfast -o my-org -r platform --json 2>/dev/null
[
  {
    "repo": "platform-api",
    "pr_number": 142,
    "title": "Add user search",
    "author": "alice",
    "url": "https://github.com/my-org/platform-api/pull/142",
    "state": "open",
    "draft": false,
    "created_at": "2026-03-05T10:30:00Z",
    "updated_at": "2026-03-06T14:00:00Z",
    "additions": 42,
    "deletions": 10,
    "changed_files": 3,
    "commits": 1,
    "review_comments": 0,
    "labels": [],
    "requested_reviewers": ["bob"]
  },
  {
    "repo": "platform-api",
    "pr_number": 138,
    "title": "Fix login bug",
    "author": "bob",
    "url": "https://github.com/my-org/platform-api/pull/138",
    "state": "open",
    "draft": false,
    "created_at": "2026-02-21T09:15:00Z",
    "updated_at": "2026-03-04T16:30:00Z",
    "additions": 5,
    "deletions": 2,
    "changed_files": 1,
    "commits": 1,
    "review_comments": 3,
    "labels": ["bug"],
    "requested_reviewers": []
  }
]
```

See [Output Formats](output-formats.md) for full schema details and scripting examples.

### `--checks`

Show CI/check status for each PR. This is opt-in because it requires an additional API call per PR.

```text
$ breakfast -o my-org -r platform --checks
Fetching my-org PRs...🥐...Done
Processing platform PRs...🍩🧇...Done
+---------+----------------+-----------------+--------+---------+-------+---------+------------+----------+----------+--------------+--------+
|         | Repo           | PR Title        | Author | State   | Files | Commits |    +/-     | Comments | Checks   | Mergeable?   | Link   |
+---------+----------------+-----------------+--------+---------+-------+---------+------------+----------+----------+--------------+--------+
|       0 | platform-api   | Add user search | alice  | open    |   3   |    1    |  +42/-10   |    0     | ✅ pass  | ✅ (clean)   | PR-142 |
|       1 | platform-api   | Fix login bug   | bob    | open    |   1   |    1    |  +5/-2     |    3     | ❌ fail  | ✅ (clean)   | PR-138 |
|       2 | platform-ui    | Update nav bar  | carol  | open    |  12   |    4    |  +280/-95  |    1     | ⚠️ pending | ❌ (dirty)   | PR-87  |
+---------+----------------+-----------------+--------+---------+-------+---------+------------+----------+----------+--------------+--------+
```

Check status values:

- **pass** (green) - All check runs succeeded or were skipped
- **fail** (red) - One or more check runs failed, were cancelled, or timed out
- **pending** (yellow) - One or more check runs are still queued or in progress
- **none** (white) - No check runs configured for this PR

With `--json --checks`, a `"checks"` field is included in each PR object:

```json
{
  "repo": "platform-api",
  "title": "Add user search",
  "checks": "pass",
  ...
}
```

### `--approvals`

Show review approval status for each PR. This is opt-in because it costs extra API calls: review data for up to 50 PRs is fetched in one GraphQL request, plus one branch-protection lookup per base branch (to know how many approvals are required). A PR with more than 100 reviews falls back to its own lookups.

```text
$ breakfast -o my-org -r platform --approvals
Fetching my-org PRs...🥐...Done
Processing platform PRs...🍩🧇...Done
+---------+----------------+-----------------+--------+---------+-------+---------+------------+----------+--------------+--------------+--------+
|         | Repo           | PR Title        | Author | State   | Files | Commits |    +/-     | Comments | Approved     | Mergeable?   | Link   |
+---------+----------------+-----------------+--------+---------+-------+---------+------------+----------+--------------+--------------+--------+
|       0 | platform-api   | Add user search | alice  | open    |   3   |    1    |  +42/-10   |    0     | ✅ 2/2 approvals | ✅ (clean)   | PR-142 |
|       1 | platform-api   | Fix login bug   | bob    | open    |   1   |    1    |  +5/-2     |    3     | ❌ changes   | ✅ (clean)   | PR-138 |
|       2 | platform-ui    | Update nav bar  | carol  | open    |  12   |    4    |  +280/-95  |    1     | ✅ 1/2 approvals | ❌ (dirty)   | PR-87  |
+---------+----------------+-----------------+--------+---------+-------+---------+------------+----------+--------------+--------------+--------+
```

Approval values:

- **✅ approved** (green) — GitHub reports the PR as approved for merge when no multi-review count is available
- **✅ 1/2 approvals** (green) — the PR has some effective approvals, but still needs more to satisfy a multi-review branch rule
- **❌ changes** (red) — at least one reviewer has requested changes
- **⏳ pending** (yellow) — no effective approvals yet

GitHub's review decision is used when available so repos that require multiple
approvals do not show a misleading final `approved` state after only one review.
When branch protection exposes a required approval count, breakfast also shows
the current/required approval total.

Can also be set in the config file:

```toml
approvals = true
```

With `--json --approvals`, an `"approval"` field is included in each PR object.
When approval counts are available, `"approval_current"` and
`"approval_required"` are included as well:

```json
{
  "repo": "platform-api",
  "title": "Add user search",
  "approval": "approved",
  "approval_current": 2,
  "approval_required": 2,
  ...
}
```

### `--head-branch`

Add a "Head Branch" column showing the source branch the PR was raised from. Rendered as a clickable hyperlink to the branch on GitHub. Off by default.

```text
$ breakfast -o my-org -r platform --head-branch
Fetching my-org PRs...🥐...Done
Processing platform PRs...🍩🧇...Done
+---------+----------------+-----------------+--------+---------+-------+---------+------------+----------+-----------------------+--------------+--------+
|         | Repo           | PR Title        | Author | State   | Files | Commits |    +/-     | Comments | Head Branch           | Mergeable?   | Link   |
+---------+----------------+-----------------+--------+---------+-------+---------+------------+----------+-----------------------+--------------+--------+
|       0 | platform-api   | Add user search | alice  | open    |   3   |    1    |  +42/-10   |    0     | feature/user-search   | ✅ (clean)   | PR-142 |
|       1 | platform-api   | Fix login bug   | bob    | open    |   1   |    1    |  +5/-2     |    3     | fix/login-bug         | ✅ (clean)   | PR-138 |
|       2 | platform-ui    | Update nav bar  | carol  | open    |  12   |    4    |  +280/-95  |    1     | feat/nav-redesign     | ❌ (dirty)   | PR-87  |
+---------+----------------+-----------------+--------+---------+-------+---------+------------+----------+-----------------------+--------------+--------+
```

Enable in config:

```toml
head-branch = true
```

### `--base-branch`

Add a "Base Branch" column showing the target branch the PR merges into. Rendered as a clickable hyperlink to the branch on GitHub. Off by default. Particularly useful when working with stacked PRs.

```text
$ breakfast -o my-org -r platform --base-branch
Fetching my-org PRs...🥐...Done
Processing platform PRs...🍩🧇...Done
+---------+----------------+-----------------+--------+---------+-------+---------+------------+----------+-------------+--------------+--------+
|         | Repo           | PR Title        | Author | State   | Files | Commits |    +/-     | Comments | Base Branch | Mergeable?   | Link   |
+---------+----------------+-----------------+--------+---------+-------+---------+------------+----------+-------------+--------------+--------+
|       0 | platform-api   | Add user search | alice  | open    |   3   |    1    |  +42/-10   |    0     | main        | ✅ (clean)   | PR-142 |
|       1 | platform-api   | Fix login bug   | bob    | open    |   1   |    1    |  +5/-2     |    3     | main        | ✅ (clean)   | PR-138 |
|       2 | platform-ui    | Update nav bar  | carol  | open    |  12   |    4    |  +280/-95  |    1     | develop     | ❌ (dirty)   | PR-87  |
+---------+----------------+-----------------+--------+---------+-------+---------+------------+----------+-------------+--------------+--------+
```

Enable in config:

```toml
base-branch = true
```

Both flags can be combined to show the full branch path at a glance:

```bash
breakfast -o my-org -r platform --head-branch --base-branch
```

### `--reviewers`

Add a "Reviewers" column showing the requested reviewers for each PR. Shows up to 2 logins, then `+N` overflow (e.g. `alice, bob +1`). Off by default.

```text
$ breakfast -o my-org -r platform --reviewers
Fetching my-org PRs...🥐...Done
Processing platform PRs...🍩🧇...Done
+---------+----------------+-----------------+--------+---------+-------+---------+------------+----------+--------------------+--------------+--------+
|         | Repo           | PR Title        | Author | State   | Files | Commits |    +/-     | Comments | Reviewers          | Mergeable?   | Link   |
+---------+----------------+-----------------+--------+---------+-------+---------+------------+----------+--------------------+--------------+--------+
|       0 | platform-api   | Add user search | alice  | open    |   3   |    1    |  +42/-10   |    0     | dave, ellen        | ✅ (clean)   | PR-142 |
|       1 | platform-api   | Fix login bug   | bob    | open    |   1   |    1    |  +5/-2     |    3     | frank, grace +1    | ✅ (clean)   | PR-138 |
|       2 | platform-ui    | Update nav bar  | carol  | open    |  12   |    4    |  +280/-95  |    1     | -                  | ❌ (dirty)   | PR-87  |
+---------+----------------+-----------------+--------+---------+-------+---------+------------+----------+--------------------+--------------+--------+
```

Enable in config:

```toml
reviewers = true
```

### `--show-labels`

Add a "Labels" column showing the labels applied to each PR. Shows up to 2 labels, then `+N` overflow (e.g. `bug, enhancement +1`). Off by default.

Each label name is a **hyperlink** to that repository's filtered pull request search — clicking `bug` opens `https://github.com/<owner>/<repo>/pulls?q=is:pr+is:open+label:"bug"`, i.e. every open PR in that repo carrying the label. In `--format markdown` the labels are emitted as `[name](url)` links. CSV, JSON and `--template` output keep plain label names, since those formats are meant for machines.

```text
$ breakfast -o my-org -r platform --show-labels
Fetching my-org PRs...🥐...Done
Processing platform PRs...🍩🧇...Done
+---------+----------------+-----------------+--------+---------+-------+---------+------------+----------+--------------------+--------------+--------+
|         | Repo           | PR Title        | Author | State   | Files | Commits |    +/-     | Comments | Labels             | Mergeable?   | Link   |
+---------+----------------+-----------------+--------+---------+-------+---------+------------+----------+--------------------+--------------+--------+
|       0 | platform-api   | Add user search | alice  | open    |   3   |    1    |  +42/-10   |    0     | bug, urgent        | ✅ (clean)   | PR-142 |
|       1 | platform-api   | Fix login bug   | bob    | open    |   1   |    1    |  +5/-2     |    3     | feat               | ✅ (clean)   | PR-138 |
|       2 | platform-ui    | Update nav bar  | carol  | open    |  12   |    4    |  +280/-95  |    1     | docs, chore +3     | ❌ (dirty)   | PR-87  |
+---------+----------------+-----------------+--------+---------+-------+---------+------------+----------+--------------------+--------------+--------+
```

Enable in config:

```toml
show-labels = true
```

### `--header-style`

Choose how table column headers are rendered. A column is never narrower than its own header,
so shorter headers reclaim real width — `Comments` (8 characters) forces a 12-column slot to
show a single digit.

| Value | Headers |
| --- | --- |
| `full` | **Default.** `Files`, `Commits`, `Comments`, `Approved`, `Mergeable?` |
| `short` | `Fls`, `Cmt`, `Cnv`, `Apr`, `Mrg` |
| `emoji` | 📄, 🔨, 💬, 👍, 🔀 — every column, including 📦 Repo, 📝 Title, 👤 Author, 🔗 Link |
| `short_emoji` | Emoji plus abbreviation, e.g. `📄 Fls`, `💬 Cnv` |

```bash
breakfast -o my-org --header-style short
breakfast -o my-org --header-style emoji --show-labels
```

Enable in config:

```toml
header-style = "emoji"
```

The reclaimed width is fed into the auto-fitter, so a narrow terminal keeps **more** columns.
Against the demo repo at 72 columns, `emoji` retains seven columns where `full` retains six.

> `short_emoji` is *wider* than `full` for columns whose real name is already short — `📦 Repo`
> is six cells against `Repo`'s four. It trades width for legibility; use `short` or `emoji`
> when space is the priority.

A per-column `header` in a custom `columns` list always wins over the preset:

```toml
header-style = "short"
columns = [{name = "repo"}, {name = "comments", header = "CHAT"}]
```

### `--status-style`

Choose how the `Checks`, `Approved`, and `Mergeable?` columns are rendered in table output.

```bash
breakfast -o my-org -r platform --checks --status-style ascii
```

Supported values:

- `emoji` - default whimsical output, such as `✅ pass`, `✅ 1/2 approvals`, and `❌ (dirty)`
- `ascii` - terminal-safe fallback, such as `pass`, `1/2 approvals`, and `no (dirty)`

This is also available in config:

```toml
status-style = "ascii"
```

### `--legendary`

Mark legendary PRs with a ⚔️ appended to their **State** column. A PR earns legendary status if it meets **both** of these criteria:

- **100 or more total comments** (PR-level comments + inline review comments combined)
- **Open for 30 or more days**

Off by default. Enable with `--legendary`:

```bash
breakfast -o my-org -r platform --legendary
```

Example output with a legendary PR:

```text
+---------+----------------+---------------------------+--------+-----------+-------+---------+----------+----------+--------------+--------+
|         | Repo           | PR Title                  | Author | State     | Files | Commits |   +/-    | Comments | Mergeable?   | Link   |
+---------+----------------+---------------------------+--------+-----------+-------+---------+----------+----------+--------------+--------+
|       0 | platform-api   | Add user search           | alice  | open      |   3   |    1    | +42/-10  |    0     | ✅ (clean)   | PR-142 |
|       1 | platform-api   | The PR that time forgot   | bob    | open ⚔️   |  28   |   17    | +980/-40 |   134    | ✅ (clean)   | PR-41  |
+---------+----------------+---------------------------+--------+-----------+-------+---------+----------+----------+--------------+--------+
```

Can also be set in the config file to always highlight legends:

```toml
legendary = true
```

### `--legendary-only`

Show **only** legendary PRs — those with 100+ comments **and** open 30+ days. Non-legendary PRs are filtered out entirely. Implies `--legendary` (the ⚔️ marker is always shown when this filter is active).

```bash
breakfast -o my-org -r platform --legendary-only
```

Can also be set in the config file:

```toml
legendary-only = true
```

### Auto-fit to terminal width

When writing to an interactive terminal, breakfast automatically fits the table to the available width. No flags required — it just works.

The table is compressed progressively, in order of least impact:

1. **PR Title** is truncated first (or respects `--max-title-length` if set)
2. **Repo** name is trimmed
3. **Author** name is trimmed
4. **Mergeable?** reason is dropped (`"✅ (clean)"` → `"✅"`)
4b. **Mergeable?** header is shortened to `"Mrg"`
5. **Checks** label is dropped (`"✅ pass"` → `"✅"`)
5b. **Approved** label is shortened (`"✅ approved"` → `"✅"`, `"✅ 1/2 approvals"` → `"✅ 1/2"`)
6. **Comments** header is shortened to `"Cmt"`
6b. **Approved** header is shortened to `"Apr"`
7. Low-priority columns are dropped entirely: State, Commits, Files, +/-, Cmt, Age, Checks, Approved/Apr

> **Narrow terminals now shorten the PR title before sacrificing a column.** The title
> truncation used to give up entirely when it could not reach its target, keeping the title at
> full width while more useful columns such as Labels were dropped instead. It now shrinks to
> its floor first.

Auto-fit is a no-op when output is piped or redirected (not a TTY), so `--json` and scripting workflows are unaffected.

### `--limit`

Cap the number of PRs displayed. Results are limited after all filtering is applied. Must be `1` or greater; zero and negative values are rejected with a usage error. There is no config file equivalent — this is intentionally a CLI-only flag.

```bash
breakfast -o my-org -r my-app --limit 10
```

### `--max-title-length`

Truncate PR titles to a maximum number of characters. Titles longer than the limit are cut and suffixed with `…`. When unset, titles are displayed in full. Must be `1` or greater, whether set on the CLI or in the config file.

```bash
breakfast -o my-org -r my-app --max-title-length 72
```

Example — without `--max-title-length`:

```text
| Fix: #4362 - Redirect resolved even though allow_redirects is set to False causing exception for unsupported connection adapter | ...
```

With `--max-title-length 60`:

```text
| Fix: #4362 - Redirect resolved even though allow_redir… | ...
```

Can also be set in the config file to apply to all runs:

```toml
max-title-length = 72
```

### `columns` (config only)

Control which columns appear in the table, their order, custom headers, and per-column alignment. Set this in your config file (`~/.config/breakfast/config.toml` or `.breakfast.toml` in the current directory).

When `columns` is **not set**, breakfast uses its built-in default layout:

```text
Repo | PR Title | Author | State | Files | Commits | +/- | Comments | Mergeable? | Link
```

plus any optional columns you've enabled via their individual flags (`--age`, `--checks`, etc.).

When `columns` **is set**, only the columns you list are shown, in the order you list them. You are in full control.

#### Entry format

Each entry in the list is an inline TOML table with a required `name` key and two optional keys:

| Key | Type | Description |
| --- | --- | --- |
| `name` | string (required) | Internal column identifier. See the reference table below. |
| `header` | string (optional) | Override the column header text shown in the table. |
| `align` | string (optional) | Cell alignment: `left`, `center`, or `right`. Defaults to `left`. |

#### Column reference

| Name | Default header | Always shown | Description |
| --- | --- | --- | --- |
| `org` | `Org` | Only with multiple `-o` flags | GitHub organisation name, hyperlinked. |
| `repo` | `Repo` | Yes | Repository name, hyperlinked to the repo on GitHub. |
| `title` | `PR Title` | Yes | PR title, hyperlinked. Seasonal colours apply. |
| `author` | `Author` | Yes | PR author login, hyperlinked to their GitHub profile. |
| `state` | `State` | Yes | `open`, `draft`, or `closed`. Colour-coded green/grey/red. |
| `files` | `Files` | Yes | Number of changed files. Colour-graded by magnitude. |
| `commits` | `Commits` | Yes | Number of commits. Colour-graded by magnitude. |
| `diff` | `+/-` | Yes | Additions and deletions, e.g. `+42/-10`. |
| `comments` | `Comments` | Yes | Number of review comments. Colour-graded by magnitude. |
| `age` | `Age` | **Optional** (off by default) | Days since the PR was opened. Colour-graded: green < 10d, yellow < 20d, orange < 50d, red 50d+. |
| `checks` | `Checks` | **Optional** (off by default) | CI check result: ✅ pass, ❌ fail, ⚠️ pending, ➖ none. Requires an extra API call per PR. |
| `approvals` | `Approved` | **Optional** (off by default) | Review approval status: ✅ approved, ❌ changes, ⏳ pending. Costs one batched request per 50 PRs. |
| `head-branch` | `Head Branch` | **Optional** (off by default) | Source branch the PR was raised from, hyperlinked. |
| `base-branch` | `Base Branch` | **Optional** (off by default) | Target branch the PR merges into, hyperlinked. |
| `reviewers` | `Reviewers` | **Optional** (off by default) | Requested reviewers for the PR, up to 2 logins, then `+N` overflow. |
| `labels` | `Labels` | **Optional** (off by default) | Labels applied to the PR, up to 2 labels, then `+N` overflow. |
| `mergeable` | `Mergeable?` | Yes | GitHub's mergeability status: ✅ (clean), ❌ (dirty), ⚠️ (behind), ⏳ computing. |
| `link` | `Link` | Yes | Clickable `PR-N` hyperlink to the PR on GitHub. |

#### Auto-enabling optional columns

Optional columns (`age`, `checks`, `approvals`, `head-branch`, `base-branch`, `reviewers`, `labels`) are **automatically enabled** when they appear in your `columns` list. You do not need to also set `age = true` or pass `--age` on every run.

#### Worked examples

**Minimal morning view** — just what you need at a glance:

```toml
columns = [
  {name = "repo"},
  {name = "title"},
  {name = "author"},
  {name = "age",   align = "right"},
  {name = "link"},
]
```

**Review-focused view** — hide noise, surface approval and CI state:

```toml
columns = [
  {name = "repo"},
  {name = "title",     header = "Pull Request"},
  {name = "author"},
  {name = "checks"},
  {name = "approvals", header = "Reviews"},
  {name = "link"},
]
```

**Compact view** — useful on narrower terminals:

```toml
columns = [
  {name = "repo"},
  {name = "title", header = "PR"},
  {name = "link"},
]
```

**Stacked-PR view** — see where each PR targets:

```toml
columns = [
  {name = "repo"},
  {name = "title"},
  {name = "head-branch", header = "From"},
  {name = "base-branch", header = "Into"},
  {name = "mergeable"},
  {name = "link"},
]
```

**Full custom view** — everything with numeric columns right-aligned:

```toml
columns = [
  {name = "repo"},
  {name = "title",       header = "Pull Request"},
  {name = "author"},
  {name = "state"},
  {name = "age",         align = "right"},
  {name = "checks",      header = "CI"},
  {name = "approvals",   header = "Reviews"},
  {name = "diff",        align = "right"},
  {name = "comments",    align = "right"},
  {name = "mergeable",   header = "Merge?"},
  {name = "link"},
]
```

#### Interaction with CLI flags

When `columns` is set in config, it controls the table layout for all runs. CLI flags still override individual behaviours:

- `--no-age` will suppress age data even if `age` is in `columns` (the column will be absent).
- If an optional column flag is passed on the CLI (e.g. `--age`, `--reviewers`, `--show-labels`, `--head-branch`, `--base-branch`), but that column is **not** in your custom `columns` list, it will be automatically appended to the end of the displayed columns. This allows easily toggling optional columns for a one-off run without modifying your configuration file.

> **Note:** The `org` column is only shown when multiple organisations are queried (`-o org1 -o org2`). Listing it in `columns` while querying a single org is a no-op.

### `--workers`

Number of parallel workers used to fetch PR details, check statuses, and approval statuses. Defaults to `64`. Lower values reduce API concurrency (useful if you're hitting rate limits); higher values may speed things up on very large organisations.

Must be a whole number of `1` or greater. Anything else — `0`, a negative, or a fractional value like `3.5` — is rejected up front with a clear error, whether it comes from the CLI flag or the `workers` config key.

```bash
breakfast -o my-org -r my-app --workers 16
```

Can also be set in the config file:

```toml
workers = 16
```

## Caching options

The disk cache is **off by default**. Enable it with `--cache` or `cache = true` in config. Once enabled, results are stored in `~/.cache/breakfast/` (or `$XDG_CACHE_HOME/breakfast/`) and reused until the TTL expires. With `--mine-only` or `--needs-my-review`, even a complete cache hit asks GitHub for the current token's login (one `GET /user` request), so the filter always matches the account you are using. The login is saved per token and used when GitHub can't be asked: with `--offline`, on a lost connection, or on a rate limit.

The cache is kept separately for each GitHub token. Different tokens can see different PRs (a fine-grained token, a work and a personal account), so a run only ever reads what its own token wrote, including with `--offline` and when falling back. Switching or rotating a token starts that token with an empty cache.

### `--cache` / `--no-cache`

Enable or disable the disk cache. Off by default. Use `--cache` to turn it on for a single run, or set `cache = true` in config to make it permanent. `--no-cache` overrides `cache = true` in config for that run.

```bash
breakfast -o my-org -r my-app --cache       # enable cache for this run
breakfast -o my-org -r my-app --no-cache    # disable cache even if set in config
```

Can also be set in the config file:

```toml
cache = true
```

### `--cache-ttl`

How long cached PR results are considered fresh. Accepts a bare number of seconds or a human-friendly suffix: `30s`, `5m`, `2h`. Defaults to `300` (5 minutes). Only relevant when caching is enabled.

```bash
breakfast -o my-org -r my-app --cache --cache-ttl 10m   # cache for 10 minutes
breakfast -o my-org -r my-app --cache --cache-ttl 3600   # cache for 1 hour
```

Can also be set in the config file:

```toml
cache-ttl = "5m"
```

### `--refresh`

Fetch fresh data and write it to the cache, ignoring whatever is already cached. Requires `--cache` (or `cache = true` in config) — exits with an error if the cache is not enabled. Subsequent runs within the TTL will be served from the freshly updated cache.

If GitHub exhausts a REST or GraphQL rate limit during the refresh, breakfast displays the latest coherent full cache instead and prints a warning that the requested refresh could not be completed. The degraded run exits successfully because cached output was produced, but the cache timestamp is not updated.

```bash
breakfast -o my-org -r my-app --cache --refresh
```

### `--refresh-prs`

Re-fetch PR details (comments, CI status, merge state) using the cached repo list, then write the fresh results back to the cache. Requires `--cache` (or `cache = true` in config) — exits with an error if the cache is not enabled. Faster than `--refresh` when you know the set of open PRs hasn't changed.

Like `--refresh`, a rate-limited `--refresh-prs` run falls back to the latest full cache with a clear warning and does not overwrite it with partial results.

```bash
breakfast -o my-org -r my-app --cache --refresh-prs
```

### `--offline`

Force offline mode using the most recent cached data (even if it has expired beyond the configured TTL).

If internet connectivity is absent or weak, or GitHub exhausts a REST or GraphQL rate limit, breakfast will automatically fall back to the most recent full disk cache (even if older than the TTL) and display a clear `stderr` banner. A rate-limit banner names the exhausted API, reports the cache age, and includes the reset time when GitHub provides one.

When offline mode is active (either forced via `--offline` or via automatic fallback):

- It reads from the cache regardless of the TTL expiration.
- It bypasses all update checks, check status fetches, and approval fetches.
- Successful online identity lookups are cached by a SHA-256-derived, token-specific key; the token itself is never written to disk.
- `--mine-only` and `--needs-my-review` use that cached login. If no login has been cached for the active token, a warning is printed to `stderr` stating that the identity-dependent filter was not applied and all cached PRs are shown.

If `--offline` is enabled but no cached data is found on disk, the application exits with an error.

```bash
breakfast -o my-org -r my-app --offline
```

Can also be set in the config file:

```toml
offline = true
```

breakfast caches in four layers: the owner's **repo names** (used to narrow
PR searches when repo filters are given, kept for 24 hours), the **URL list**
returned by the GraphQL search, a **per-repo** bundle of PR details, and the
**full** result for the whole run.

| Flag | Cache active? | Repo names (24h) | URL list | Per-repo PR cache | Full PR cache |
| --- | --- | --- | --- | --- | --- |
| *(none)* | no | skip | skip | skip | skip |
| `--cache` | yes | read | read | read | read |
| `--cache --refresh-prs` | yes | not reached | read | skip, write fresh | skip, write fresh |
| `--cache --refresh` | yes | skip, write fresh | skip, write fresh | skip, write fresh | skip, write fresh |
| `--no-cache` | no (override) | skip | skip | skip | skip |
| `--offline` | yes | not reached | not reached | not reached | read (ignore TTL, no write) |

The repo-name list ignores `--cache-ttl`: repos change far less often than
PRs. A repo created since the list was cached appears after 24 hours, or on the
next `--refresh`.

The URL list and the full PR cache are kept separately for each
`--fetch-state`, so a run for one state never shows PRs cached by another.
Per-repo bundles are shared between states, which is safe because they are
reconciled against that run's URL list, as described next.

A per-repo cache hit is always reconciled against the URL list for that run:
cached PRs whose URL is no longer listed are dropped, and listed URLs the cache
does not cover are fetched. So a PR closed since the cache was written stops
appearing, and one opened since shows up, without waiting for the TTL.

When a live cache-enabled run is rate limited, the full PR detail cache is read with TTL expiry ignored. If no matching full cache is available, breakfast exits non-zero, leaves `stdout` empty, and reports both the missing cache and reset time on `stderr`.

## Update notifications

breakfast automatically checks for new versions once per day (cached for 24 hours in `~/.cache/breakfast/`). If a newer version is available, you'll see a message after the main output:

```text
🍳 A fresh breakfast is ready! v0.10.0 → v0.11.0 — update at https://github.com/mrsixw/breakfast/releases/latest
```

The check is non-blocking and non-fatal — network failures are silently ignored. The notification is sent to stderr so it won't interfere with `--json` output piping.

### `--update-summary`

Appends a short summary of what's new (pulled from the GitHub release notes) below the update banner:

```text
🍳 A fresh breakfast is ready! v0.10.0 → v0.11.0 — update at ...
  📋 - Add --sort option for custom PR ordering
      - Fix --checks with per-repo cache hits
      - New --exclude-label filter
```

```bash
breakfast -o my-org -r my-app --update-summary
```

Or enable it permanently in `~/.config/breakfast/config.toml`:

```toml
update-summary = true
```

To disable the update check:

```bash
# Via CLI flag
breakfast -o my-org -r my-app --no-update-check

# Via environment variable (useful in CI or scripts)
export BREAKFAST_NO_UPDATE_CHECK=1
```

Or permanently, in `~/.config/breakfast/config.toml`:

```toml
no-update-check = true
```

Any one of the three switching it off is enough; there is no way for a later one to switch it back on.

Like `NO_COLOR`, `BREAKFAST_NO_UPDATE_CHECK` is resolved by presence: any non-empty value disables the update check, and only unset or empty leaves it enabled.

## Colour control

### `--no-colour` / `--no-color`

Disable all ANSI colour codes and formatting in output. Useful when piping output to a file, logging system, or tool that does not interpret escape codes.

```bash
breakfast -o my-org -r my-app --no-colour
breakfast -o my-org -r my-app --no-color    # US spelling alias
```

The `NO_COLOR` environment variable is also honoured (see [no-color.org](https://no-color.org/)):

```bash
NO_COLOR=1 breakfast -o my-org -r my-app
```

Following the spec, `NO_COLOR` is resolved by **presence, not value**: any non-empty value disables colour, whatever it says. `NO_COLOR=0`, `NO_COLOR=false` and `NO_COLOR=nonsense` all disable colour just as `NO_COLOR=1` does — the variable's content is deliberately ignored. Only leaving it unset, or setting it to the empty string, keeps colour on:

```bash
NO_COLOR= breakfast -o my-org -r my-app     # empty: colour stays enabled
unset NO_COLOR                              # unset: colour stays enabled
```

Can also be set persistently in config:

```toml
no-colour = true
```

### `seasonal-calendar` (config only)

Choose which cultural holiday calendar drives the seasonal colour effects in the PR table. Set in config — there is no CLI flag.

| Value | Description |
| --- | --- |
| `"east-asian"` | East/Southeast Asian: Lunar New Year 🧧 (red), Mid-Autumn Festival 🎑 (yellow), Songkran 💦 (blue), Hanami 🌸 (pink) |
| `"hindu"` | Diwali 🪔 (gold), Holi 🎨 (rainbow) |
| `"islamic"` | Eid al-Fitr 🌙 (green), Eid al-Adha 🐑 (green) |
| `"jewish"` | Hanukkah 🕎 (blue), Rosh Hashanah 🍎 (gold), Passover 🪬 (spring green), Sukkot 🌿 (orange) |
| `"rainbow"` | Permanent Pride 🌈 cycle, every day of the year — no holiday detection |
| `"sikh"` | Vaisakhi 🌾 (spring green), Bandi Chhor Divas 🪔 (gold) |
| `"western"` | Gregorian calendar: Christmas 🎄, Easter 🐣, Pride Month 🌈, Halloween 🎃, Valentine's Day 💕, Lunar New Year 🧧 (default) |
| `"custom"` | Your own days, declared in a `[calendar]` table — see below |
| `"off"` | Disable seasonal colours entirely |

```toml
seasonal-calendar = "east-asian"
```

Note: `seasonal-colours = false` is a backward-compatible alias for `seasonal-calendar = "off"`.

Note: every other calendar defers to purple in January; `"rainbow"` is the one exception and keeps cycling through the Pride colours all year, including January.

### `[calendar]` — your own seasonal days (config only)

Set `seasonal-calendar = "custom"` and declare your own days in a `[calendar]` table. Each `[[calendar.event]]` pairs a date rule with a colour: a birthday, a launch, a hack week, Pizza Friday 🍕.

```toml
seasonal-calendar = "custom"

[calendar]
extends = "western"          # optional: what to use on days no event matches

[[calendar.event]]
name   = "My birthday"
date   = "03-14"             # MM-DD, every year
colour = "pink"

[[calendar.event]]
name    = "Pizza Friday"
weekday = "friday"
colour  = "orange"

[[calendar.event]]
name   = "Hack week"
start  = "2026-10-05"        # one-off range, inclusive
end    = "2026-10-09"
colour = ["red", "orange", "yellow"]   # a list cycles by PR number

[[calendar.event]]
name   = "Conference"
dates  = ["2027-03-28", "2028-04-16"]  # for days with no yearly rule
days   = 2                   # window length, default 1
colour = "#ff69b4"
```

Keep `[calendar]` **last** in the file. In TOML every key after a table header belongs to that table, so options written below it would become calendar settings rather than breakfast settings.

#### Event fields

| Field | Required | Meaning |
| --- | --- | --- |
| `name` | yes | Names the event in any warning about it |
| `date` | one date rule | `MM-DD`, every year |
| `start` + `end` | one date rule | `YYYY-MM-DD`, inclusive, one-off |
| `dates` | one date rule | List of `YYYY-MM-DD` |
| `weekday` | one date rule | `monday` … `sunday`, every week |
| `month` | one date rule | `1`–`12`, the whole month |
| `days` | no | Window length for `date` and `dates`, 1 to 366 (default `1`) |
| `colour` | yes | See below |

Each event needs **exactly one** date rule. An event with none, or with two, is skipped with a warning.

A leap-day event (`date = "02-29"`) is served on 28 February in common years, so it never skips three years in four. A window that runs past 31 December carries on into January.

#### Colours

| Form | Example |
| --- | --- |
| Palette name | `"pink"`, `"gold"`, `"blue"`, `"purple"`, `"yellow"`, `"orange"`, `"green"`, `"red"`, `"spring_green"`, `"lny"`, `"red_white"` |
| Named rainbow | `"pride"`, `"holi"` |
| 256-colour number | `208` |
| Truecolour hex | `"#ff69b4"` |
| A list of any of those | `["red", 208, "#ffd700"]` — cycles by PR number. `"pride"` or `"holi"` in a list spreads its colours into the cycle |

#### Which colour wins

1. `seasonal-colours = false`, `--no-colour` or `NO_COLOR` — no colour at all.
2. The first event that matches today, in the order written.
3. Otherwise the `extends` calendar, or nothing if `extends` is unset.

A matching event overrides January's birthday purple, because you picked that date deliberately. On days where no event matches, January purple applies as usual.

#### When something is wrong

A malformed event prints a warning to stderr naming the event, and is skipped — the rest of your calendar still works, and your PRs still appear. `seasonal-calendar = "custom"` with no `[calendar]` table warns and leaves the output unthemed.

The `gift` and `message` fields are accepted and ignored for now. They are reserved for a later release.

### `--colour-diagnostics` / `--color-diagnostics`

Print a colour swatch page showing every colour and gradient used in the breakfast UI, then exit. No GitHub token or organisation is required.

```bash
breakfast --colour-diagnostics
breakfast --color-diagnostics    # US spelling alias
```

The swatch page covers:

- **Seasonal palettes** — all five (January purple, Easter yellow, October orange, December red/green) with all four shades each
- **PR state** — open (green), draft (grey), closed (red)
- **Check status** — pass, fail, pending, none
- **Approval status** — approved, changes requested, pending
- **Mergeable status** — yes / no
- **Number gradient** — the colour scale used for files, commits, comments, and age columns
- **Summary bar gradient** — the bar colours used in `--summarise-*-prs` views
- **UI / system colours** — cyan (update notifications), yellow (warnings), red (errors), green (success)
- **+/- column** — additions (green) and deletions (red)

Each row shows filled blocks rendered in the actual colour alongside the ANSI code or name, so you can see exactly what each one looks like in your terminal.

## Diagnostics

### `--api-stats`

Print API diagnostics to stderr after the normal output. Useful for understanding slow runs or diagnosing rate-limit issues. Call counts represent attempted HTTP requests, including retries and rate-limited responses. The summary uses metadata captured from those responses and never makes its own diagnostics request.

```bash
breakfast -o my-org -r my-app --api-stats
```

Output is written to **stderr** so it does not interfere with `--json` piping. Example:

```text
🐛 Debug summary
  Total elapsed:    3.41s
  PRs processed:    42
  API calls:        87 (85 REST + 2 GraphQL)
  REST rate limit:  4913 requests remaining
  REST rate resets: 10:30:00 UTC
  GQL rate limit:   4998 points remaining
  GQL rate resets:  10:30:00 UTC
  Data source:      live GitHub API
```

When a limit causes cached fallback, the exhausted resource and cache source are explicit:

```text
🐛 Debug summary
  API calls:        1 (1 REST + 0 GraphQL)
  REST rate limit:   exhausted (0 requests remaining)
  REST rate resets:  11:19:37 UTC
  GQL rate limit:    not reported this run
  Data source:      local cache (12 minutes ago)
```

`not reported this run` means that resource returned no rate-limit headers; it does not mean the resource is exhausted. A secondary rate limit, which GitHub applies to bursts of requests while budget remains, is shown as `throttled (<N> requests remaining)` instead of `exhausted`.

Can also be enabled persistently via config:

```toml
api-stats = true
```

## Commands

Alongside the options above, breakfast has two subcommands. Both run before any
GitHub token or `--owner` validation, so they work with no configuration at all.

### `completions SHELL`

Print the tab-completion script for `SHELL` to stdout and exit. `SHELL` must be one of `bash`, `zsh`, or `fish`.

```bash
breakfast completions zsh   # print zsh completion script
breakfast completions bash  # print bash completion script
breakfast completions fish  # print fish completion script
```

See [Installation → Shell completions](installation.md#shell-completions) for setup instructions.

The older `--completion SHELL` flag has been removed. If you have
`eval "$(breakfast --completion bash)"` in a shell profile, change it to
`eval "$(breakfast completions bash)"` — the old spelling now fails with
`No such option`.

### `update`

Download the latest release and replace the running executable with it.

```bash
breakfast update
```

The replacement is atomic, so an interrupted download leaves the working binary
in place. Nothing is written unless a newer release actually exists.

The man page is not refreshed — re-run `install.sh` for that. Completion scripts
need no refresh: they call back into the binary, so they follow it automatically.

Not to be confused with `--update-config`, which merges new keys into your config
file, or `--no-update-check`, which silences the passive "a new version exists"
notice.

## Summary views

### `--summarise-user-prs` / `--summarize-user-prs`

Instead of the PR table, print a compact summary grouped by **author**. Each
row shows the author's name, a bar chart proportional to their PR count, the
number of open PRs, the age of their oldest PR, and total review comments.

```text
$ breakfast -o my-org --summarise-user-prs
👤 PR Summary by Author

  alice    ████████████████████  8 PRs    oldest: 42d    comments: 14
  bob      █████████████        5 PRs    oldest: 7d     comments: 3
  carol    █████                2 PRs    oldest: 1d     comments: 0
```

The bar and author name are colour-coded:

- Bar colour follows the age-based gradient (green → yellow → orange → red)
  based on the oldest open PR for that author.
- Author names cycle through the current seasonal colour palette
  when seasonal colours are enabled.

Config key: `summarise-user-prs = true`

### `--summarise-repo-prs` / `--summarize-repo-prs`

Same as `--summarise-user-prs` but grouped by **repository** instead of author.

```text
$ breakfast -o my-org --summarise-repo-prs
📦 PR Summary by Repo

  payments-service    ████████████████████  10 PRs   oldest: 60d    comments: 22
  api-gateway         ████████             4 PRs    oldest: 12d    comments: 5
  frontend            ██                   1 PR     oldest: 3d     comments: 0
```

Config key: `summarise-repo-prs = true`

> **Note:** `--summarise-user-prs` and `--summarise-repo-prs` are mutually
> exclusive. All standard filter flags (`--ignore-author`, `--filter-author`, `--repo-filter`,
> `--filter-state`, etc.) apply before the summary is computed.

## Sorting

### `--sort`

Sort the PR list by a named field. By default PRs are grouped by repository
(`repo`). Available choices:

| Value      | Sorts by                                      |
|------------|-----------------------------------------------|
| `repo`     | Repository name (default)                     |
| `age`      | Days since the PR was opened (oldest first)   |
| `updated`  | Last-updated timestamp (most-recently first)  |
| `author`   | PR author login (alphabetical)                |
| `comments` | Total comment count (issue + review comments) |
| `reviews`  | Review comment count only                     |
| `size`     | Total lines changed (additions + deletions)   |
| `files`    | Number of files modified                      |

```bash
breakfast -o my-org --sort age          # oldest PRs first
breakfast -o my-org --sort comments     # most commented first
breakfast -o my-org --sort size         # smallest diffs first
breakfast -o my-org --sort size --reverse  # chonkers first
```

Config key: `sort = "repo"`

### `--reverse`

Reverse the sort order imposed by `--sort`.

```bash
breakfast -o my-org --sort age --reverse    # newest PRs first
breakfast -o my-org --sort author --reverse # Z→A author order
```

Config key: `sort-reverse = false`

## Other options

### `--config`

Read settings from a specific config file instead of searching the default
locations.

```bash
breakfast --config ~/work/breakfast.toml
```

A path you name here must exist. If it does not, breakfast stops with an error
on `stderr` and exit code 1 rather than carrying on with defaults:

```text
$ breakfast --config ~/typo.toml -o my-org
Error: config file not found: /home/you/typo.toml
```

That strictness applies only to `--config`. The default search paths are
optional by design, so an absent one is skipped without comment.

A file that exists but contains invalid TOML is a different case, and still
warns and continues with the settings it could read:

```text
Warning: Failed to parse config /home/you/breakfast.toml: ...
```

### `--version`

```text
$ breakfast --version
breakfast, version 0.10.0
```

### `--help`

```text
$ breakfast --help
Usage: breakfast [OPTIONS]

Options:
  --config TEXT                   Path to config file.
  --show-config                   Print the resolved config and exit.
  --init-config                   Generate a default config file and exit.
  -o, --owner TEXT                One or multiple owners (org or user) to report on
  -r, --repo-filter TEXT          Filter for specific repo(s)
  --ignore-author TEXT            Ignore PRs raised by one or more authors
                                  (case-insensitive). Repeat for multiple
                                  authors, e.g. --ignore-author
                                  dependabot[bot].
  --no-ignore-author              Clear config defaults for ignore-author.
  --filter-author TEXT            Show only PRs raised by one or more authors
                                  (case-insensitive). Repeat for multiple
                                  authors, e.g. --filter-author alice.
  --mine-only / --no-mine-only    Only include PRs authored by the currently
                                  authenticated GitHub user.
  --no-drafts                     Exclude draft PRs from results.
  --drafts-only                   Show only draft PRs.
  --age / --no-age                Include an age column showing PR age in days.
  --json / --no-json              Alias for --format json / --format table.
                                  Progress messages go to stderr.
  --markdown / --no-markdown      Alias for --format markdown / --format
                                  table.
  --format [table|json|markdown]  Output format. table renders a coloured
                                  terminal table (default), json outputs
                                  machine-readable JSON, markdown renders a
                                  GitHub-flavoured Markdown table.
  --checks / --no-checks          Include a checks column showing CI/check
                                  status for each PR.
  --approvals / --no-approvals    Include an approvals column showing review
                                  approval status for each PR.
  --status-style [emoji|ascii]    Render status cells with emoji (default) or
                                  ASCII labels.
  --limit INTEGER                 Cap the number of PRs shown. Unset means
                                  show all results.
  --max-title-length INTEGER      Truncate PR titles to this many characters.
                                  Unset means no truncation.
  --no-update-check               Disable the automatic update check.
  --offline                       Force offline mode using the most recent
                                  cached data (even if expired).
  --cache / --no-cache            Enable disk cache for PR results. Off by
                                  default; use --cache or set cache = true in
                                  config.
  --cache-ttl TEXT                How long to cache PR results (seconds, or
                                  suffix: 5m, 2h, 30s). Default: 300.
  --refresh                       Ignore the cache for this run but write
                                  fresh results back to it. Requires --cache
                                  or cache = true in config.
  --refresh-prs                   Re-fetch PR details using the cached repo
                                  list. Faster than --refresh when only PR
                                  state has changed. Requires --cache or
                                  cache = true in config.
  --legendary / --no-legendary    Append ⚔️ to the state of PRs with 100+
                                  comments or open 30+ days. Off by default.
  --legendary-only                Show only legendary PRs (100+ comments or
                                  open 30+ days). Implies --legendary.
  --version                       Show the version and exit.
  --help                          Show this message and exit.
```
