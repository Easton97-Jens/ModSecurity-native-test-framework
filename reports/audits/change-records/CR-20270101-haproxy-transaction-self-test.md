# Change record: CR-20270101-haproxy-transaction-self-test

**Language:** English | [Deutsch](CR-20270101-haproxy-transaction-self-test.de.md)

## Identity

| Field | Value |
| --- | --- |
| Change ID | CR-20270101-haproxy-transaction-self-test |
| UTC date | 2027-01-01 |
| Framework base revision | `bc440226dd3f50445ea0ca95ce5b41610f588fd4` |
| Issue or pull request | Recorded in the pull request |

## Motivation and problem statement

The HAProxy binding still contains one-call entry points of the former SPOP agent. The HTX filter does not use them, but the Framework self-tests do. The Connector can only remove them once the same behavior is tested through the HTX entry points.

## Affected components and security boundaries

The HAProxy binding self-test, one engine-double test and eight source contracts. No security boundary changes.

## Acceptance criteria

Blocking in phase 1 and 2, the request body limit, the CRS probe, error handling and cleanup order are tested through the transaction interface that the HTX filter uses. The tests pass with and without the SPOP entry points in the Connector.

## Alternatives considered

Keeping the old tests would keep product code alive that no host runs. Deleting them without a replacement would lose the checks for cleanup order and failure handling.

## Implementation decision

The self-test creates an engine from a rules file, begins a transaction with the HTX profile, passes the body, finishes the request and finishes the transaction. It also checks an allowed phase 1 request now.

The engine-double test compiles the product binding, mapper and Common code unchanged and replaces only the native engine interface. It covers all four phases, a failure of each native call, and blocking in each phase. The two active cases keep their identifiers.

## Changed files and tests

- `haproxy_modsecurity_binding.inc`, `haproxy_modsecurity_binding_self_test.c`
- `test_haproxy_binding_refactor.py`
- `test_haproxy_native_http_version.py`, `test_haproxy_native_phase4_observations.py`
- `test_haproxy_binding_phase_contract.py`, `test_haproxy_header_validation_contract.py`, `test_haproxy_transaction_contract_binding.py`, `test_native_api_fail_closed_contract.py`, `test_native_host_fallback_contract.py`, `test_native_result_event_protocol.py`, `check-haproxy-htx-overlay.py`
- `test-selection-archive.generated.json` and the inventory bindings, regenerated with their tools

## Commands and results

| Command | Exit code | Concise result | Run ID or approved evidence path |
| --- | --- | --- | --- |
| `connector_native_tests/run.py` with `--self-test`, Connector with and without the SPOP entry points | 0 | pass | None |
| the same with `--self-test-crs` and a small SQL injection rule, Connector without the entry points | 0 | pass; without a matching rule the test fails as intended | None |
| 40 HAProxy and native contract modules, Connector with and without the entry points | 1 | the same failures as before this change, no new one | None |
| `make check-documentation test-change-record-contract` | 0 | pass | None |

## Security impact

No security remediation was performed. The checks for fail-closed handling, endpoint validation and request limits now cover the path that HAProxy runs.

## Documentation and runtime evidence

This paired record and its index entry are new. No runtime evidence was collected.

## Checks not run

No live HAProxy was started. The CRS probe ran with a small local rule because the CRS is not available here.

## Limitations and residual risk

One test is gone: it only checked that the removed CRS entry point refuses a missing host. The mapper test for a missing Host header stays. Tests for the SPOP agent itself fail as before, because the agent no longer exists; they can be deleted separately.

## Final diff and review status

The author reviewed the diff, whitespace and absence of secrets. Owner review and CI are recorded in the pull request. The Parent gitlink is unchanged; MRTS is untouched.
