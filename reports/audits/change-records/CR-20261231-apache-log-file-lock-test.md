# Change Record: CR-20261231-apache-log-file-lock-test

**Language:** English | [Deutsch](CR-20261231-apache-log-file-lock-test.de.md)

## Identity

| Field | Value |
| --- | --- |
| Change ID | CR-20261231-apache-log-file-lock-test |
| UTC date | 2026-12-31 |
| Framework base revision | `075daef5b600d07217d1991964836240196bc90f` |
| Issue or pull request | None at record creation |

## Motivation and problem statement

The Apache connector locks the log file table of libModSecurity while rules sets
are merged or released and while the library can write a log. No automated test
checked that lock.

## Affected components and security boundaries

The native Apache rules-set harness, its runner, one lint target, and the static
contract test. No security boundary changes.

## Acceptance criteria

- The harness fails for a connector without the lock and for one that locks only
  merges, cleanup, and the audit log.
- It passes for the connector with the complete lock.
- Two requests can still use the library in parallel.
- The harness runs in every lint of the connector repository.

## Alternatives considered

A load test against a real server was rejected, because it is slow and finds the
fault only by chance. A new standard case was rejected, because the limit of 100
standard cases is reached.

## Implementation decision

Two threads meet inside the stubs of the native calls. The first waits there for
the second. A merge or cleanup must never meet any other call. Two requests must
meet. A missed meeting can only hide a fault, so a slow machine causes no false
failure. The runner also fails when a connector source calls the library without
the lock header. The lint target now runs the harness always instead of on demand
only. A host without Apache development files still reports it as blocked.

## Changed files and tests

Changed: `apache_rules_set_cleanup.c`, `check-apache-rules-set-cleanup.sh`,
`connector.mk`, `test_apache_rules_set_cleanup.py`, and the regenerated inventory
bindings and test archive.

## Commands and results

| Command | Exit code | Concise result | Run ID or approved evidence path |
| --- | --- | --- | --- |
| `check-apache-rules-set-cleanup.sh`, connector with the complete lock | 0 | passed | None |
| the same, connector `304789c` | 1 | 22 forbidden meetings reported | None |
| the same, connector `5d669fe` without any lock | 1 | 26 forbidden meetings reported | None |
| the same, three deliberately changed copies | 1, 1, 2 | each fault reported | None |
| `make check-apache-ruleset-cleanup-lint` without on-demand selection | 0 | harness executed and passed | None |
| `pytest test_apache_rules_set_cleanup.py` | 0 | 6 passed | None |
| `pytest tests/ci_security` | 0 | 466 passed | None |
| `pytest test_active_test_inventory.py` | 1 | 33 passed, 63 failed; the base revision has the same failures in this environment | None |
| inventory binding and test archive tools with `--check` | 0 | current | None |

## Security impact

No security remediation was performed in the Framework.

## Documentation and runtime evidence

Paired record and index updated. No runtime evidence is claimed.

## Checks not run

No canonical no-CRS or CRS run and no full `make lint`: no capability or runtime
path changes.

## Limitations and residual risk

The test needs a connector with the complete lock. The connector change must be
merged before the submodule update. The test covers the connector lock, not the
library itself.

## Final diff and review status

The author reviewed the final diff, whitespace, and absence of secrets.
Independent review and CI are open.
