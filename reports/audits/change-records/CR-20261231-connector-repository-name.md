# Change Record: CR-20261231-connector-repository-name

**Language:** English | [Deutsch](CR-20261231-connector-repository-name.de.md)

## Identity

| Field | Value |
| --- | --- |
| Change ID | CR-20261231-connector-repository-name |
| UTC date | 2026-12-31 |
| Framework base revision | `ce24c043` with the test repair from pull request 9 |
| Issue or pull request | None at record creation |

## Motivation and problem statement

The Connector lives in `Easton97-Jens/ModSecurity-native-c-cpp`. Two protected
workflows still required the former name `Easton97-Jens/ModSecurity-conector`, so
their jobs never started. Two nightly workflows tested the current Framework against
the former Connector repository.

## Affected components and security boundaries

The protected NGINX exact-head workflow with its dispatcher, launcher, and result
collector, the trusted lighttpd namespace workflow, and the two on-demand workflows.
The repository name is part of the trust check of the protected workflows.

## Acceptance criteria

- Guards, API addresses, checkouts, and evidence checks use the same current name.
- The guards stay exact. No second repository name is accepted.
- The lighttpd workflow fetches the Framework revision from the current Framework
  repository.

## Alternatives considered

Accepting both names was rejected because it widens the trust boundary.
`${{ github.repository }}` was rejected because a guard must not trust its own caller.

## Implementation decision

The name is replaced in these components and in their tests. The two reviewed source
hashes are amended. The former name stays where it is a fact about the past or an
immutable reference:

- The protected NGINX root broker calls a workflow at commit `8ae707d7` of the former
  repository. That commit does not exist in the current repository, and its content
  requires the former name. A new name in the caller would only move the failure.
- SonarQube, the CodeQL boundary tests, and the header fuzz test use fixed revisions
  that exist only in the former repository. These jobs work.
- Local directory names, archived reports, and links to former pull requests.

## Changed files and tests

Four workflows, three broker scripts, the hash of the Connector git policy in
`.codex/inheritance-manifest.toml`, `connector_action_pins.py`, five test modules,
and the regenerated inventory bindings and test archive.

## Commands and results

| Command | Exit code | Concise result | Run ID or approved evidence path |
| --- | --- | --- | --- |
| 16 connector modules for the exact-head, broker, and lighttpd dispatch workflows | 0 | passed | None |
| `unittest discover` for `tests/ci_security` | 0 | 471 passed | None |
| `check-workflow-action-pins.py`, `check-github-actions-workflows.py` | 0 | passed | None |
| `make check-documentation`, inventory binding and test archive tools with `--check` | 0 | passed | None |

## Security impact

The protected jobs can start again after a manual start by the owner on the protected
`master`. Their other conditions are unchanged.

## Documentation and runtime evidence

Paired record and index updated. No runtime evidence is claimed.

## Checks not run

No protected workflow was started. The exact-head job needs a dedicated self-hosted
runner.

## Limitations and residual risk

The protected NGINX root broker still does not start. It needs a new reviewed broker
revision in the current repository. The change reaches the Connector with the next
submodule update.

## Final diff and review status

The author reviewed the final diff, whitespace, and the absence of secrets.
Independent review and CI are pending.
