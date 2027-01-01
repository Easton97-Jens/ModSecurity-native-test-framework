# Change Record: CR-20270101-version-updater-repository-name

**Language:** English | [Deutsch](CR-20270101-version-updater-repository-name.de.md)

## Identity

| Field | Value |
| --- | --- |
| Change ID | CR-20270101-version-updater-repository-name |
| UTC date | 2027-01-01 |
| Framework base revision | `bc440226dd3f50445ea0ca95ce5b41610f588fd4` |
| Issue or pull request | None at record creation |

## Motivation and problem statement

The publish jobs of `check-common-versions.yml` and `check-python-version.yml` still
required the former name `Easton97-Jens/ModSecurity-test-Framework`. In the current
repository they were skipped, so no update pull request could be opened.

## Affected components and security boundaries

The repository condition of both publish jobs and the contract checker that requires
it. The condition is part of the trust check of jobs that can write with an App token.

## Acceptance criteria

- Both conditions name `Easton97-Jens/ModSecurity-native-test-framework` exactly.
- The checker rejects the former name.

## Alternatives considered

Accepting both names was rejected because it widens the trust boundary.

## Implementation decision

Only the name changes. Triggers, branch condition, permissions, and steps stay the
same. The jobs push to a fixed maintenance branch and open or update a draft pull
request. They do not merge.

## Changed files and tests

Two workflows, `check-ci-security-contract.py`, `test_updater_readiness.py`, and the
regenerated inventory bindings and test archive.

## Commands and results

| Command | Exit code | Concise result | Run ID or approved evidence path |
| --- | --- | --- | --- |
| `unittest discover` for `tests/ci_security` | 0 | 473 passed | None |
| `check-ci-security-contract.py`, `check-github-actions-workflows.py`, `check-workflow-action-pins.py` | 0 | passed | None |
| `make check-documentation`, inventory binding and test archive tools with `--check` | 0 | passed | None |

## Security impact

The publish jobs can run again on the trusted `master`, on schedule or after a manual
start. Their other conditions are unchanged.

## Documentation and runtime evidence

Paired record and index updated. No runtime evidence is claimed.

## Checks not run

Neither workflow was started.

## Limitations and residual risk

The jobs need the GitHub App and its configuration
(`WORKFLOW_UPDATER_APP_CLIENT_ID`, `WORKFLOW_UPDATER_APP_PRIVATE_KEY`) in the current
repository. Whether they are set was not checked. If not, the publish job fails with a
clear message.

## Final diff and review status

The author reviewed the final diff, whitespace, and the absence of secrets.
Independent review and CI are pending.
