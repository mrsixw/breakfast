@e2e @live
Feature: Caching across separate processes
  The cache is written by one process and read by the next, which is precisely
  what an in-process test cannot exercise.

  Scenario: A warm cache serves an offline run identically
    Given the cache directory is empty
    When I run `breakfast -o mrsixw:breakfast-fixtures --include-archived --cache --format json --no-colour`
    Then the exit code is 0
    And the cache directory holds a "v2/prs_*.json" file
    And the cache directory holds a "v2/graphql_*.json" file
    And the cache directory holds a "v2/repos_*.json" file
    And a second offline run prints byte-identical output
    And an offline run with another GitHub token finds no cached data

  Scenario: Debug summary reports real API activity
    Given the cache directory is empty
    When I run `breakfast -o mrsixw:breakfast-fixtures --include-archived --api-stats --no-colour`
    Then the exit code is 0
    And stderr contains "Debug summary"
    And stderr reports at least 6 processed pull requests

  # Issue #382: every state shared one cache entry, so a cached run of one
  # state answered the next run of any other.
  Scenario Outline: A cached run of one PR state does not answer another
    Given the cache directory is empty
    And I have run `breakfast -o mrsixw:breakfast-fixtures --include-archived --cache --fetch-state <cached> --format json --no-colour`
    When I run `breakfast -o mrsixw:breakfast-fixtures --include-archived --cache --fetch-state <state> --format json --no-colour`
    Then the exit code is 0
    And stdout is valid JSON
    And the JSON payload has <count> entries
    And stdout contains "<shows>"

    Examples:
      | cached | state  | count | shows                  |
      | all    | open   | 6     | Open PR with no labels |
      | open   | closed | 1     | Closed without merging |
      | open   | merged | 1     | Merged fixture PR      |
      | open   | all    | 8     | Merged fixture PR      |
