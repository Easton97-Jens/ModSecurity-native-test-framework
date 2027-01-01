# Change record: CR-20261231-drop-unused-common-checks

**Language:** English | [Deutsch](CR-20261231-drop-unused-common-checks.de.md)

## Identity

| Field | Value |
| --- | --- |
| Change ID | CR-20261231-drop-unused-common-checks |
| UTC date | 2026-12-31 |
| Framework base revision | `1647aa99e06cfdcc401f47fde23a535eb7e9eae6` |
| Issue or pull request | Recorded in the pull request |

## Motivation and problem statement

The shared `common/` code of the Connector may only contain code that the connectors use. Several checks require shared functions, headers and C++ wrappers that no connector calls. The Connector cannot remove them while the checks insist on them.

## Affected components and security boundaries

Common contract and smoke checks, the header fuzz harness, one active header case, C test programs and the source lists of the C standards checks. No security boundary changes.

## Acceptance criteria

The changed checks pass against the current Connector and against a Connector without the unused functions, except for the list comparison named under limitations. The number of active cases, their identifiers and their limits do not change.

## Alternatives considered

Making each removed function optional would keep tests for code that no host executes. Keeping the checks would force the Connector to carry unused code.

## Implementation decision

Requirements for functions without a product caller are removed. Tests that reached active behavior through such a function now call the active function directly:

- Event output is tested through `msconnector_event_write_json_ex`, the integrity hash through `msconnector_integrity_event_hash`.
- The header fuzz harness and the active header case test the resource limits that the connectors apply to request headers. The three case identifiers stay the same. The strict `Content-Length` parser that they tested before has no product caller.
- Connector profiles are looked up with `msconnector_profile_registry_find`.

## Changed files and tests

- `check-common-helpers.sh`, `check-common-sdk-contract.py`, `check-adapter-contracts.py`, `check-common-flow-integrity.py`, `check-common-memory-safety.sh`, `check-adapter-helpers.sh` and the catalog copies
- `common_http_headers_fuzz.c`, `check-common-http-header-fuzz.sh`
- `active_header_case.c`, `run-active-header-case.sh`, `active-cases.json`
- `event_json_query_redaction_test.c`, `event_json_utf8_smoke.c`, `test_resource_limits_hard_caps.c`, `transaction_phase_contract_test.c`, `transaction_runtime_events_test.c`
- `test_pr382_decision_safety.py`, `test_sonar_reliability_contract.py`
- `connector_action_pins.py`, `test_connector_action_pins.py`: reviewed amendment for the common structure action, bound to its exact new bytes
- C standards checks for Apache, HAProxy and NGINX, `adapter_metadata.py`, `write_smoke_result.py`, the common structure action
- `test-selection-archive.generated.json` and the inventory bindings, regenerated with their tools

## Commands and results

| Command | Exit code | Concise result | Run ID or approved evidence path |
| --- | --- | --- | --- |
| Common helper, SDK contract, adapter contract, flow integrity, memory safety and adapter helper checks, current Connector | 0 | pass | None |
| the same checks, Connector without the unused functions | 0 | pass | None |
| the three active header cases, both Connectors | 0 | pass | None |
| header fuzz harness, 60,000 random inputs with AddressSanitizer and UndefinedBehaviorSanitizer, both Connectors | 0 | no finding | None |
| `python -m unittest`, 160 test modules, Connector without the unused functions | 1 | 126 modules pass; the same failures as the unchanged Framework with the current Connector | None |
| the same modules, current Connector | 1 | one additional failure in `test_c_cpp_diagnostics`, see limitations | None |
| the 24 targets of `make lint`, run one by one | 1 | 23 pass; two tests in `test-live-matrix-contract` fail here with and without this change | None |
| `make check-documentation test-change-record-contract` | 0 | pass | None |

## Security impact

No security remediation was performed. The tests for redaction, resource limits, header validation and event size of the active code stay in force.

## Documentation and runtime evidence

This paired record and its index entry are new. No runtime evidence was collected.

## Checks not run

No live host was started. The libFuzzer runtime is not installed here, so the harness ran with random inputs instead. The C standards checks for HAProxy and NGINX need host headers that are missing here; the pull request CI runs what it provides.

## Limitations and residual risk

The on-demand test that compares the NGINX build list with the C standards list fails against the current Connector, because its NGINX build still names `redaction.c` and `crs.c`. It passes once the Connector removes the two files.

`migration-baseline.json` and `test-map.tsv` describe the historical origin of the header case and keep its old purpose text. Coverage of the removed functions ends with this change; it has no effect on a host because no host calls them.

## Final diff and review status

The author reviewed the diff, whitespace and absence of secrets. Owner review and CI are recorded in the pull request. The Parent gitlink is unchanged; MRTS is untouched.
