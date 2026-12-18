"""The general step definitions: running the binary, inspecting its streams.

Nothing here knows what a pull request is. Steps that do belong in
``fixture_repo``.
"""

import json
import re
import shlex
from pathlib import Path

from pytest_bdd import given, parsers, then, when

REPO_ROOT = Path(__file__).resolve().parents[3]

# "Fetching mrsixw PRs...", "Processing breakfast PRs...", "Fetching
# approvals...". Matching the shape rather than each known label means a new
# phase is covered the day it is added.
_PHASE_LABEL = re.compile(r"^(?:Fetching|Processing) .*?\.\.\.")


@given("no GitHub token is set")
def _no_token(cli_env):
    cli_env.pop("GH_TOKEN", None)
    cli_env.pop("GITHUB_TOKEN", None)


@given(parsers.parse('the GitHub token is "{value}"'))
def _bogus_token(cli_env, value):
    cli_env["GH_TOKEN"] = value


@given(parsers.parse('the config file contains "{line}"'))
def _config_line(sandbox, line):
    """Append one line to the sandbox config, creating it on first use.

    Repeat the step to build up a multi-line file. Use TOML's single-quoted
    literal strings for values, so the Gherkin double quotes stay unambiguous.
    """
    path = sandbox["config"] / "breakfast" / "config.toml"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(line + "\n")


@given(parsers.parse("I have run `breakfast {args}`"))
def _ran_before(run_breakfast, args):
    """An earlier run whose effects, such as the cache, the next run meets."""
    earlier = run_breakfast(shlex.split(args))
    assert earlier.returncode == 0, f"stderr was:\n{earlier.stderr}"


@when(parsers.parse("I run `breakfast {args}`"), target_fixture="result")
def _run_with_args(run_breakfast, args):
    return run_breakfast(shlex.split(args))


@then(parsers.parse("the exit code is {code:d}"))
def _exit_code(result, code):
    assert result.returncode == code, f"stderr was:\n{result.stderr}"


@then("stdout is empty")
def _stdout_empty(result):
    assert result.stdout.strip() == "", f"stdout was:\n{result.stdout}"


@then(parsers.parse('stdout contains "{text}"'))
def _stdout_contains(result, text):
    assert text in result.stdout, f"stdout was:\n{result.stdout}"


@then(parsers.parse('stdout does not contain "{text}"'))
def _stdout_lacks(result, text):
    assert (
        text not in result.stdout
    ), f"{text!r} leaked onto stdout, which the shell evaluates:\n{result.stdout}"


@then(parsers.parse('stderr contains "{text}"'))
def _stderr_contains(result, text):
    assert text in result.stderr, f"stderr was:\n{result.stderr}"


@then("every progress phase on stderr is closed")
def _progress_phases_closed(result):
    """Each phase writes its label with no newline and closes it with "...Done".

    A label left without its terminator is a phase that, to the user, never
    finished — issue #496, where the approvals label stole the PR detail
    line's "...Done". The glyphs between the two are random breakfast emoji,
    so only the shape of the line can be asserted, and only the real binary
    writes these to a stderr that is genuinely separate from stdout.
    """
    unclosed = [
        line
        for line in result.stderr.splitlines()
        if _PHASE_LABEL.match(line) and not line.endswith("...Done")
    ]
    assert not unclosed, f"progress phases left open: {unclosed!r}"


@then("stdout is valid JSON", target_fixture="payload")
def _stdout_json(result):
    return json.loads(result.stdout)


@then("stdout reports the version from the VERSION file")
def _version_matches(result):
    expected = (REPO_ROOT / "VERSION").read_text().strip()
    assert result.stdout.strip().endswith(
        expected
    ), f"expected version {expected!r}, stdout was:\n{result.stdout}"


@then("the config file exists in the sandbox")
def _config_written(sandbox):
    path = sandbox["config"] / "breakfast" / "config.toml"
    assert path.is_file(), f"{path} was not created — is XDG_CONFIG_HOME honoured?"


@then(parsers.parse('the generated config documents "{key}"'))
def _config_documents(sandbox, key):
    """The generated template is how options are discovered, and it also drives
    KNOWN_KEYS, so a key missing here is both undiscoverable and unrecognised."""
    path = sandbox["config"] / "breakfast" / "config.toml"
    content = path.read_text(encoding="utf-8")
    assert f"# {key} = " in content, f"{key!r} not documented in:\n{content}"


@then("running it again reports that the config already exists")
def _config_idempotent(run_breakfast):
    second = run_breakfast(["--init-config"])
    assert second.returncode == 0
    assert "already exists" in second.stdout, second.stdout


# ── Cache directory ────────────────────────────────────────────────────────


@given("the cache directory is empty")
def _cache_dir_empty(sandbox):
    """Prove the cache is cold before a scenario claims a run warmed it.

    Without this, "the cache directory holds a prs_*.json file" passes whether
    or not the run under test wrote anything — a stale file, or a sandbox
    fixture that stopped isolating, would both go unnoticed.
    """
    cache_dir = sandbox["cache"] / "breakfast"
    leftovers = (
        sorted(str(p.relative_to(cache_dir)) for p in cache_dir.rglob("*.json"))
        if cache_dir.is_dir()
        else []
    )
    assert not leftovers, f"cache was not cold, {cache_dir} already held: {leftovers}"


@given(parsers.parse('the cache directory holds a pre-token "{name}" file'))
def _legacy_cache_file(sandbox, name):
    """Seed a file in the unscoped layout used before the cache was per token."""
    cache_dir = sandbox["cache"] / "breakfast"
    cache_dir.mkdir(parents=True, exist_ok=True)
    (cache_dir / name).write_text("{}", encoding="utf-8")


@then(parsers.parse('the cache directory no longer holds "{name}"'))
def _cache_file_removed(sandbox, name):
    path = sandbox["cache"] / "breakfast" / name
    assert not path.exists(), f"{path} survived the migration"


@then(parsers.parse('the cache directory holds a "{pattern}" file'))
def _cache_file_written(sandbox, pattern):
    cache_dir = sandbox["cache"] / "breakfast"
    matches = list(cache_dir.glob(pattern))
    assert matches, f"no {pattern} in {cache_dir}: {list(cache_dir.iterdir())}"
