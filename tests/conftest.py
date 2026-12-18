import time

import pytest
from click.testing import CliRunner
from freezegun import freeze_time

from breakfast import api, cache, cli

from .fake_github import TOKEN, FakeGitHub

# The per-test cache directory, under each test's tmp_path.
CACHE_DIR_NAME = "breakfast_cache"

# Where the fake clock starts. Any fixed moment will do; this one, a Tuesday,
# is outside every dated seasonal palette, so output keeps plain colours.
FAKE_CLOCK_START = "2026-02-10T09:00:00Z"

# Every progress emoji the harness prints. One fixed item keeps stderr
# predictable; which breakfast item is drawn is not what any test is about.
HARNESS_PROGRESS_ITEM = "*"


@pytest.fixture(autouse=True)
def isolate_cache(tmp_path, monkeypatch):
    """Redirect the PR cache to a per-test temp dir so tests don't share cache state."""
    monkeypatch.setattr(cache, "_CACHE_DIR", tmp_path / CACHE_DIR_NAME)
    api.reset_api_stats()
    api.get_required_approving_review_count.cache_clear()
    # The shared GitHub slow-down pause must not leak between tests.
    monkeypatch.setattr(api, "_throttle_until", 0.0, raising=False)


@pytest.fixture(autouse=True)
def wrap_monkeypatch(monkeypatch):
    original_setattr = monkeypatch.setattr

    def custom_setattr(target, name, value, *args, **kwargs):
        if target is api.requests and name in ("get", "post"):
            original_value = value
            import inspect

            def wrapped(*w_args, **w_kwargs):
                if not callable(original_value):
                    return original_value
                try:
                    sig = inspect.signature(original_value)
                    has_kwargs = any(
                        p.kind == p.VAR_KEYWORD for p in sig.parameters.values()
                    )
                    has_timeout = "timeout" in sig.parameters
                    if not (has_kwargs or has_timeout):
                        w_kwargs.pop("timeout", None)
                except (ValueError, TypeError):
                    pass
                return original_value(*w_args, **w_kwargs)

            value = wrapped
        return original_setattr(target, name, value, *args, **kwargs)

    monkeypatch.setattr = custom_setattr


@pytest.fixture
def fake_github(requests_mock, monkeypatch):
    """GitHub, faked at the HTTP level, for driving breakfast through its CLI.

    The token is read once at import time and kept in two places: ``api``
    sends it in the ``Authorization`` header and ``cli`` scopes the cache
    with it. Both are pinned to the same placeholder, so a test sees exactly
    what one real token would produce.
    """

    def use_token(token):
        monkeypatch.setattr(api, "SECRET_GITHUB_TOKEN", token)
        monkeypatch.setattr(cli, "SECRET_GITHUB_TOKEN", token)

    use_token(TOKEN)
    monkeypatch.setattr(api, "BREAKFAST_ITEMS", [HARNESS_PROGRESS_ITEM])
    monkeypatch.setattr(cli, "BREAKFAST_ITEMS", [HARNESS_PROGRESS_ITEM])
    return FakeGitHub(requests_mock, use_token)


@pytest.fixture
def run_breakfast(fake_github):
    """Run the ``breakfast`` command against :func:`fake_github`.

    Returns a function taking the command-line arguments. It never checks for
    a new release, so the only requests sent are the ones under test.
    Click's runner keeps stdout and stderr apart, so a test can assert on
    each.
    """

    def run(*args, env=None):
        return CliRunner().invoke(cli.breakfast, ["--no-update-check", *args], env=env)

    return run


@pytest.fixture
def fake_clock(monkeypatch):
    """Freeze the clock, and make ``time.sleep`` move it instead of waiting.

    breakfast waits out retries and GitHub's secondary rate limits with
    ``time.sleep``. Here each sleep advances the frozen clock by exactly what
    was asked, so a test sees the wait happen without spending it. Call
    ``fake_clock.tick(seconds)`` to let time pass between two runs, e.g. to
    age the cache.
    """
    with freeze_time(FAKE_CLOCK_START) as frozen:
        monkeypatch.setattr(time, "sleep", frozen.tick)
        yield frozen


@pytest.fixture
def cache_dir(tmp_path):
    """The directory this test's cache lives in, as a user's would on disk.

    For tests about the files themselves: one damaged on disk, or one an
    older build left behind. Never use it to put the cache into a state a
    run could produce; run the command instead.
    """
    return tmp_path / CACHE_DIR_NAME
