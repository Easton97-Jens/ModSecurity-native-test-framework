# Change record: CR-20261231-optional-unused-product-code

**Language:** English | [Deutsch](CR-20261231-optional-unused-product-code.de.md)

## Identity

| Field | Value |
| --- | --- |
| Change ID | CR-20261231-optional-unused-product-code |
| UTC date | 2026-12-31 |
| Framework base revision | `54b8b284833bef310a2f72bd9243bd0b9df5385d` |
| Issue or pull request | Recorded in the pull request |

## Motivation and problem statement

Several checks require product code that the Connector never runs: a disabled early Apache hook, a full Apache request and response mapper, and a guide generator without a caller. The Connector cannot remove that code while the checks insist on it.

## Affected components and security boundaries

Six on-demand test modules, one C probe and the Apache adoption check. No security boundary changes.

## Acceptance criteria

The changed modules pass against the current Connector and against a Connector without the unused code. The active selection and its limits do not change.

## Alternatives considered

Deleting the tests would lose coverage for Connectors that still carry the code. Keeping them would force the Connector to keep dead code.

## Implementation decision

A Connector either keeps the complete reviewed code or has none of it. If the code exists, the previous assertions run unchanged. If it does not, only the tests for that code are skipped. The Apache probe for the request target and the accepting socket now calls the functions the module itself uses, so it no longer depends on the unused mapper. The adoption check newly requires that the module passes these values to the engine.

## Changed files and tests

- `apache_common_adoption_base.py`
- `apache_i12_mapper_probe.c`, `test_apache_i12_mapper.py`
- `test_apache_connection_phase_contract.py`, `test_apache_native_security_contract.py`
- `test_apache_common_adoption.py`: the fingerprint of the reviewed adoption checker is updated for the predicate change above
- `test_connector_guides.py`, `test_native_host_fallback_contract.py`
- `test-selection-archive.generated.json`, regenerated with its tool

## Commands and results

| Command | Exit code | Concise result | Run ID or approved evidence path |
| --- | --- | --- | --- |
| `python -m unittest` for the changed modules, current Connector | 1 | all pass except the two known failures in `test_connector_guides` | None |
| the same modules, Connector without the unused code | 0 | pass; tests for absent code skipped | None |
| `make -i quick-check` in a Connector without the unused code | 0 | no failed check | None |
| `update-inventory-bindings.py --check` | 0 | bindings verified | None |
| `make check-documentation test-change-record-contract` | 0 | pass | None |

## Security impact

No security remediation was performed. The connection, header and fail-closed assertions for the active Apache path stay in force.

## Documentation and runtime evidence

This paired record and its index entry are new. No runtime evidence was collected.

## Checks not run

No live host was started. `make lint` did not finish within 280 seconds here; the pull request CI runs it. `build-migration-map.py --check` could not run in this environment because it needs an old Connector revision that the clone does not contain.

## Limitations and residual risk

Two of the three tests in `test_connector_guides.py` already fail against the current Connector: they expect 96 guides, the generator now yields 64. They are on-demand tests and disappear from the run once the Connector removes the generator.

## Final diff and review status

The author reviewed the diff, whitespace and absence of secrets. Owner review and CI are recorded in the pull request. The Parent gitlink is unchanged; MRTS is untouched.
