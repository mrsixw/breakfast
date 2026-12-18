"""A fake GitHub for driving breakfast through its CLI.

Tests use this instead of stubbing breakfast's own functions (see
``docs/design/testing.md``). It sits behind ``requests-mock``, so every request
breakfast sends goes through the real ``api`` module: URL building, headers,
retries, rate-limit handling and response parsing all run. The fake keeps a
small model of GitHub (repositories and their PRs) and answers each endpoint
from that model, the way GitHub would, rather than replaying canned bodies.

Only what breakfast calls is modelled. Add to it when a test needs more, and
keep each answer faithful to GitHub's documented shape.
"""

import re
from dataclasses import dataclass, field
from http import HTTPStatus
from urllib.parse import urlparse

import requests

from breakfast import api

__all__ = [
    "FAIL_CONNECTION",
    "FAIL_RATE_LIMIT",
    "FAIL_RESOURCE_LIMITS",
    "FAIL_SECONDARY_RATE_LIMIT",
    "GRAPHQL",
    "FAIL_SERVER_ERROR",
    "STATE_CLOSED",
    "STATE_MERGED",
    "STATE_OPEN",
    "TOKEN",
    "FakeGitHub",
    "FakePullRequest",
]

# The token every harness run authenticates with. A placeholder, never real.
TOKEN = "fake-token-123"

# The login /user answers with unless a test sets another.
DEFAULT_LOGIN = "alice"
DEFAULT_OWNER = "org"
DEFAULT_REPO = "repo"
DEFAULT_SHA = "abc123"
DEFAULT_CREATED_AT = "2026-01-10T00:00:00Z"
DEFAULT_BRANCH = "main"
# GitHub ids are unique across repos; offsetting from the number keeps them so.
PR_ID_OFFSET = 1000

# A rate-limit reset time far enough ahead that no test outlives it.
RATE_LIMIT_RESET_EPOCH = "1783941577"
# A secondary limit leaves the primary budget untouched; this is what is left.
SECONDARY_LIMIT_BUDGET_LEFT = "4000"
# How long a secondary limit asks breakfast to wait, as GitHub's header says.
SECONDARY_LIMIT_RETRY_AFTER_SECONDS = "60"
SECONDARY_LIMIT_MESSAGE = (
    "You have exceeded a secondary rate limit. Please wait a few minutes before"
    " you try again."
)

# The ways FakeGitHub.fail can make GitHub fail.
FAIL_RATE_LIMIT = "rate-limit"  # the primary budget is spent
FAIL_SECONDARY_RATE_LIMIT = "secondary-rate-limit"  # GitHub asks for a pause
FAIL_CONNECTION = "connection"  # the host cannot be reached
FAIL_SERVER_ERROR = "server-error"  # a 502
FAIL_RESOURCE_LIMITS = "resource-limits"  # GraphQL's RESOURCE_LIMITS_EXCEEDED
_FAILURE_KINDS = (
    FAIL_RATE_LIMIT,
    FAIL_SECONDARY_RATE_LIMIT,
    FAIL_CONNECTION,
    FAIL_SERVER_ERROR,
    FAIL_RESOURCE_LIMITS,
)

# Pass as FakeGitHub.fail's path to fail GraphQL requests only.
GRAPHQL = "graphql"

STATE_OPEN = "open"
STATE_CLOSED = "closed"
STATE_MERGED = "merged"
PR_STATES = (STATE_OPEN, STATE_CLOSED, STATE_MERGED)

# Search qualifiers GitHub understands that breakfast sends, by PR state.
_STATE_QUALIFIERS = {
    "is:open": {STATE_OPEN},
    "is:closed": {STATE_CLOSED, STATE_MERGED},
    "is:unmerged": {STATE_OPEN, STATE_CLOSED},
    "is:merged": {STATE_MERGED},
}

# GraphQL's ``search`` and ``repositoryOwner`` fields, as breakfast asks for them.
_SEARCH_FIELD = re.compile(r"\bsearch\(")
_REPOSITORY_NAMES_FIELD = re.compile(r"\brepositories\(")
_RATE_LIMIT_FIELD = re.compile(r"\brateLimit\b")
_REVIEW_BATCH_ALIAS = re.compile(r"\b(pr\d+): repository\(")

_PULL_PATH = re.compile(r"^/repos/([^/]+)/([^/]+)/pulls/(\d+)$")
_REVIEWS_PATH = re.compile(r"^/repos/([^/]+)/([^/]+)/pulls/(\d+)/reviews$")
_CHECK_RUNS_PATH = re.compile(r"^/repos/([^/]+)/([^/]+)/commits/([^/]+)/check-runs$")
_STATUS_PATH = re.compile(r"^/repos/([^/]+)/([^/]+)/commits/([^/]+)/status$")
_PROTECTION_PATH = re.compile(
    r"^/repos/([^/]+)/([^/]+)/branches/([^/]+)/protection/required_pull_request_reviews$"
)


@dataclass
class FakePullRequest:
    """One PR in the fake, with the fields breakfast reads."""

    owner: str
    repo: str
    number: int
    state: str = STATE_OPEN
    title: str = ""
    author: str = DEFAULT_LOGIN
    sha: str = DEFAULT_SHA
    created_at: str = DEFAULT_CREATED_AT
    base_branch: str = DEFAULT_BRANCH
    extra: dict = field(default_factory=dict)
    reviews: list = field(default_factory=list)
    review_decision: str | None = None
    check_runs: list = field(default_factory=list)
    statuses: list = field(default_factory=list)

    @property
    def html_url(self):
        return f"https://github.com/{self.owner}/{self.repo}/pull/{self.number}"

    def rest_detail(self):
        """The PR as ``GET /repos/{owner}/{repo}/pulls/{number}`` returns it."""
        detail = {
            "base": {
                "repo": {"name": self.repo, "owner": {"login": self.owner}},
                "ref": self.base_branch,
            },
            "head": {"sha": self.sha},
            "mergeable": True,
            "mergeable_state": "clean",
            "additions": 5,
            "deletions": 2,
            "title": self.title or f"PR number {self.number}",
            "user": {"login": self.author},
            # REST reports a merged PR as closed, with ``merged`` set.
            "state": STATE_OPEN if self.state == STATE_OPEN else STATE_CLOSED,
            "merged": self.state == STATE_MERGED,
            "changed_files": 1,
            "commits": 1,
            "review_comments": 0,
            "comments": 0,
            "created_at": self.created_at,
            "updated_at": self.created_at,
            "html_url": self.html_url,
            "number": self.number,
            "id": PR_ID_OFFSET + self.number,
            "draft": False,
            "labels": [],
        }
        detail.update(self.extra)
        return detail


class FakeGitHub:
    """GitHub's REST and GraphQL APIs, answered from an in-memory model.

    Attributes:
        searches: Every search string GitHub received, in order.
        rest_paths: Every REST path GitHub received, in order.
        review_batches: How many batched review queries GitHub received.
    """

    def __init__(self, requests_mock, use_token):
        """
        Args:
            requests_mock: The ``requests_mock`` fixture to answer through.
            use_token: Called with a token to make breakfast send it, the way
                setting ``GITHUB_TOKEN`` before a run would.
        """
        self._mock = requests_mock
        self._use_token = use_token
        self._logins = {TOKEN: DEFAULT_LOGIN}
        self.searches = []
        self.rest_paths = []
        self.review_batches = 0
        self._prs = []
        self._repos = {}  # (owner, name) -> archived
        self._failures = []
        requests_mock.post(api.GITHUB_GRAPHQL_URL, json=self._graphql)
        requests_mock.get(
            re.compile(re.escape(api.GITHUB_API_URL) + r"/.*"), json=self._rest
        )

    # -- the model ---------------------------------------------------------

    def add_repo(self, name, *, owner=DEFAULT_OWNER, archived=False):
        """Add a repository, which also makes its owner exist."""
        self._repos[(owner, name)] = archived

    def add_pr(self, number, *, owner=DEFAULT_OWNER, repo=DEFAULT_REPO, **fields):
        """Add a PR, and its repository if new, and return it to adjust later."""
        if fields.get("state", STATE_OPEN) not in PR_STATES:
            raise ValueError(f"unknown PR state {fields['state']!r}")
        self._repos.setdefault((owner, repo), False)
        pr = FakePullRequest(owner=owner, repo=repo, number=number, **fields)
        self._prs.append(pr)
        return pr

    def archive(self, repo, *, owner=DEFAULT_OWNER):
        """Mark a repository archived, so ``archived:false`` hides its PRs."""
        self.add_repo(repo, owner=owner, archived=True)

    # -- accounts ----------------------------------------------------------

    def add_account(self, token, login):
        """Let *token* authenticate, as the GitHub user *login*."""
        self._logins[token] = login

    def sign_in(self, token):
        """Make breakfast's next run authenticate with *token*."""
        if token not in self._logins:
            raise ValueError(f"add_account({token!r}, ...) first")
        self._use_token(token)

    # -- failures ----------------------------------------------------------

    def fail(self, kind, *, path=None, owner=None):
        """Make GitHub fail from now on: every request, or only some.

        Args:
            kind: :data:`FAIL_RATE_LIMIT`, :data:`FAIL_SECONDARY_RATE_LIMIT`,
                :data:`FAIL_CONNECTION` or :data:`FAIL_SERVER_ERROR`.
                :data:`FAIL_RESOURCE_LIMITS` (GraphQL only).
            path: A REST path such as ``"/user"``, or :data:`GRAPHQL` for
                GraphQL requests only; ``None`` fails both.
            owner: Fail only GraphQL requests about this owner.
        """
        if kind not in _FAILURE_KINDS:
            raise ValueError(f"unknown failure {kind!r}")
        if owner is not None:
            path = GRAPHQL
        self._failures.append((kind, path, owner))

    def recover(self):
        """Clear every failure set with :meth:`fail`."""
        self._failures.clear()

    # -- request accounting ------------------------------------------------

    @property
    def request_count(self):
        return self._mock.call_count

    def authorisations(self):
        """The ``Authorization`` header of every request, in order."""
        return [r.headers.get("Authorization") for r in self._mock.request_history]

    def requests_since(self, count):
        """How many requests GitHub received after it had received *count*."""
        return self.request_count - count

    # -- dispatch ----------------------------------------------------------

    @staticmethod
    def _token_of(request):
        scheme_and_token = request.headers.get("Authorization", "").split()
        return scheme_and_token[-1] if scheme_and_token else None

    def _refuse_unknown_token(self, request, context):
        """Answer 401 as GitHub does for a token it does not know."""
        if self._token_of(request) in self._logins:
            return None
        context.status_code = HTTPStatus.UNAUTHORIZED
        return {"message": "Bad credentials"}

    def _failure_for(self, path, owner=None):
        for kind, failing_path, failing_owner in self._failures:
            if failing_path not in (None, path):
                continue
            if failing_owner not in (None, owner):
                continue
            return kind
        return None

    def _apply_failure(self, kind, context, *, graphql):
        if kind == FAIL_CONNECTION:
            raise requests.exceptions.ConnectionError("Could not resolve host")
        if kind == FAIL_SERVER_ERROR:
            context.status_code = HTTPStatus.BAD_GATEWAY
            return {"message": "Server Error"}
        if kind == FAIL_RESOURCE_LIMITS:
            return {
                "data": None,
                "errors": [
                    {
                        "type": "RESOURCE_LIMITS_EXCEEDED",
                        "message": "Resource limits for this query exceeded.",
                    }
                ],
            }
        if kind == FAIL_SECONDARY_RATE_LIMIT:
            context.status_code = HTTPStatus.FORBIDDEN
            context.headers["X-RateLimit-Remaining"] = SECONDARY_LIMIT_BUDGET_LEFT
            context.headers["Retry-After"] = SECONDARY_LIMIT_RETRY_AFTER_SECONDS
            return {"message": SECONDARY_LIMIT_MESSAGE}
        context.headers["X-RateLimit-Remaining"] = "0"
        context.headers["X-RateLimit-Reset"] = RATE_LIMIT_RESET_EPOCH
        if graphql:
            return {
                "data": None,
                "errors": [{"type": "RATE_LIMITED", "message": "rate limit"}],
            }
        context.status_code = HTTPStatus.FORBIDDEN
        return {"message": "API rate limit exceeded"}

    def _graphql(self, request, context):
        if (refusal := self._refuse_unknown_token(request, context)) is not None:
            return refusal
        body = request.json()
        query, variables = body["query"], body.get("variables") or {}
        failure = self._failure_for(GRAPHQL, variables.get("owner"))
        if failure:
            return self._apply_failure(failure, context, graphql=True)
        if _SEARCH_FIELD.search(query):
            return self._answer_search(variables)
        if _REPOSITORY_NAMES_FIELD.search(query):
            return self._answer_repository_names(variables)
        if _REVIEW_BATCH_ALIAS.search(query):
            return self._answer_review_batch(query, variables)
        if _RATE_LIMIT_FIELD.search(query):
            return {"data": {"rateLimit": None}}
        raise AssertionError(f"FakeGitHub does not model this query:\n{query}")

    def _rest(self, request, context):
        path = urlparse(request.url).path
        self.rest_paths.append(path)
        if (refusal := self._refuse_unknown_token(request, context)) is not None:
            return refusal
        failure = self._failure_for(path)
        if failure:
            return self._apply_failure(failure, context, graphql=False)
        if path == "/user":
            return {"login": self._logins[self._token_of(request)]}
        if match := _PULL_PATH.match(path):
            return self._pr_or_404(match, context, FakePullRequest.rest_detail)
        if match := _REVIEWS_PATH.match(path):
            return self._pr_or_404(
                match,
                context,
                lambda pr: [
                    {"user": {"login": login}, "state": state}
                    for login, state in pr.reviews
                ],
            )
        if match := _CHECK_RUNS_PATH.match(path):
            prs = self._prs_with_sha(*match.groups())
            runs = [run for pr in prs for run in pr.check_runs]
            return {"total_count": len(runs), "check_runs": runs}
        if match := _STATUS_PATH.match(path):
            prs = self._prs_with_sha(*match.groups())
            return {"statuses": [s for pr in prs for s in pr.statuses]}
        if _PROTECTION_PATH.match(path):
            context.status_code = HTTPStatus.NOT_FOUND
            return {"message": "Branch not protected"}
        raise AssertionError(f"FakeGitHub does not model GET {path}")

    # -- answers -----------------------------------------------------------

    def _find_pr(self, owner, repo, number):
        for pr in self._prs:
            if (pr.owner, pr.repo, pr.number) == (owner, repo, int(number)):
                return pr
        return None

    def _pr_or_404(self, match, context, render):
        pr = self._find_pr(*match.groups())
        if pr is None:
            context.status_code = HTTPStatus.NOT_FOUND
            return {"message": "Not Found"}
        return render(pr)

    def _is_archived(self, pr):
        return self._repos[(pr.owner, pr.repo)]

    def _prs_with_sha(self, owner, repo, sha):
        return [
            pr for pr in self._prs if (pr.owner, pr.repo, pr.sha) == (owner, repo, sha)
        ]

    def _matches_search(self, pr, terms):
        scopes = [t for t in terms if t.startswith(("org:", "user:", "repo:"))]
        in_scope = not scopes or any(
            (t.startswith("repo:") and t[len("repo:") :] == f"{pr.owner}/{pr.repo}")
            or (not t.startswith("repo:") and t.split(":", 1)[1] == pr.owner)
            for t in scopes
        )
        states = [_STATE_QUALIFIERS[t] for t in terms if t in _STATE_QUALIFIERS]
        archived = self._is_archived(pr)
        return (
            in_scope
            and all(pr.state in allowed for allowed in states)
            and not ("archived:false" in terms and archived)
        )

    def _answer_search(self, variables):
        search = variables["searchQuery"]
        self.searches.append(search)
        terms = search.split()
        hits = [pr for pr in self._prs if self._matches_search(pr, terms)]
        owner = variables.get("owner")
        known = any(repo_owner == owner for repo_owner, _name in self._repos)
        return {
            "data": {
                # GitHub answers null for a login that does not exist.
                "owner": {"login": owner} if known else None,
                "search": {
                    "issueCount": len(hits),
                    "nodes": [
                        {"url": pr.html_url, "repository": {"name": pr.repo}}
                        for pr in hits
                    ],
                    "pageInfo": {"endCursor": None, "hasNextPage": False},
                },
            }
        }

    def _answer_repository_names(self, variables):
        owner = variables["owner"]
        archived = variables.get("archived")
        names = sorted(
            name
            for (repo_owner, name), is_archived in self._repos.items()
            if repo_owner == owner and (archived is None or is_archived == archived)
        )
        return {
            "data": {
                "repositoryOwner": {
                    "repositories": {
                        "nodes": [{"name": name} for name in names],
                        "pageInfo": {"endCursor": None, "hasNextPage": False},
                    }
                }
            }
        }

    def _answer_review_batch(self, query, variables):
        self.review_batches += 1
        data = {}
        for alias in _REVIEW_BATCH_ALIAS.findall(query):
            i = alias[len("pr") :]
            key = (variables[f"o{i}"], variables[f"r{i}"], variables[f"n{i}"])
            pr = self._find_pr(*key)
            data[alias] = (
                None
                if pr is None
                else {
                    "pullRequest": {
                        "reviewDecision": pr.review_decision,
                        "reviews": {
                            "totalCount": len(pr.reviews),
                            "nodes": [
                                {"author": {"login": login}, "state": state}
                                for login, state in pr.reviews
                            ],
                        },
                    }
                }
            )
        return {"data": data}
