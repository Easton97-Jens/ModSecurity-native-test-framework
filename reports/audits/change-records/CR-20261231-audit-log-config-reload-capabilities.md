# Change Record: CR-20261231-audit-log-config-reload-capabilities

**Language:** English | [Deutsch](CR-20261231-audit-log-config-reload-capabilities.de.md)

## Identity

| Field | Value |
| --- | --- |
| Change ID | CR-20261231-audit-log-config-reload-capabilities |
| UTC date | 2026-12-31 |
| Framework base revision | `54b8b284833bef310a2f72bd9243bd0b9df5385d` |
| Issue or pull request | None at record creation |

## Motivation and problem statement

The connectors write audit logs and accept reloads, but the capability manifest
has no names for either. The connector TODO lists ask for both.

## Affected components and security boundaries

Manifest schema, no-CRS catalog and its check, capability collector, generated
contract catalog, and one new runner. No security boundary changes.

## Acceptance criteria

- The check accepts `audit_log` and `config_reload`.
- Each has one catalog case.
- A connector that does not declare them yet still passes and executes neither
  case.
- Unknown names are still rejected.

## Alternatives considered

Requiring both names at once was rejected. The submodule update in the Parent
would fail, because the Parent declares the names only afterwards.

## Implementation decision

Both names are transitional: a missing declaration counts as
`not_implemented`, so it can never select a case. All other names stay
mandatory. The reload runner drives requests, runs a given reload command, and
fails on any failed request or when the changed rule does not become active.
NGINX is outside the reload case, because its closed executor contract has no
reload operation.

## Changed files and tests

Changed: `no_crs_baseline.py`, `connector_capabilities.py`, manifest schema,
`catalog.json`, generated contract catalog, regenerated inventory bindings and test archive, and
two count assertions. New:
`audit_log_contains_rule_id.yaml`, `config_reload_under_traffic.py`, and
`test_audit_log_config_reload_capabilities.py` with positive, missing, unknown,
and failure cases.

## Commands and results

| Command | Exit code | Concise result | Run ID or approved evidence path |
| --- | --- | --- | --- |
| `make check-no-crs-catalog` | 0 | PASS, 171 cases | None |
| `python ci/tools/generate-framework-contract-catalog.py --check` | 0 | generated catalog is current | None |
| `connector_capabilities.py check`, Parent without and with the declarations | 0 | 4 connectors, 62 capabilities, both times | None |
| `pytest tests/contract_api tests/no_crs/test_audit_log_config_reload_capabilities.py` | 0 | 40 passed | None |
| `pytest tests/no_crs` | 1 | 555 passed, 85 failed; the base revision has the same 85 failures in this environment | None |
| `pytest tests/security_regression`, file by file | 1 | no failure that the base revision does not have | None |
| Four documentation checks and the coverage-summary check of `make check-documentation` | 0 | passed | None |
| `ruff check` on the changed Python files | 0 | passed | None |

## Security impact

No security remediation was performed.

## Documentation and runtime evidence

This paired record. Local live tests on 2026-12-31 with libModSecurity 3.0.18, one host at a time on
loopback. They are not canonical evidence and have no run ID.

| Host | Audit entry with rule ID 1100001 after a `403` | One reload with 4 workers | Repeated reloads |
| --- | --- | --- | --- |
| Apache 2.4.72, rules at server level | present | 0 failed requests, 3 of 3 runs | 60 reloads, 0 of 75819 requests failed |
| NGINX 1.31.11 | present | 0 failed requests | 20 reloads, 0 of 166828 requests failed |
| HAProxy 3.2.28 | present | 0 failed requests | 20 reloads, 0 of 29308 requests failed |
| lighttpd 1.4.85 with the connector patches | present | 0 failed requests | 20 reloads, 0 of 56853 requests failed |

## Checks not run

No canonical no-CRS run and no CRS run: no capability is promoted. `make lint` stops locally in
`test-live-matrix-contract` with two failures. The base revision has the same
two in this environment.

## Limitations and residual risk

The Apache result covers rules loaded at server level only. No statement is made about other configuration scopes.
The reload case has no canonical executor. The transitional rule can be removed
once the Parent declares both names.

## Final diff and review status

The author reviewed the final diff, whitespace, and absence of secrets.
Independent review and CI are open.
