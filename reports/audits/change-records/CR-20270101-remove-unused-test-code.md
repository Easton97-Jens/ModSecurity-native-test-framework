# Change record: CR-20270101-remove-unused-test-code

**Language:** English | [Deutsch](CR-20270101-remove-unused-test-code.de.md)

## Identity

| Field | Value |
| --- | --- |
| Change ID | CR-20270101-remove-unused-test-code |
| UTC date | 2027-01-01 |
| Framework base revision | `a1b5cae2b1e315f4a8a3d2739c792257609630ae` |
| Issue or pull request | Recorded in the pull request |

## Motivation and problem statement

The Connector no longer has the HAProxy SPOP agent. Tests, a source reader and diagnostics for it were still here and failed. Many functions and constants in the checks and tools are also not called from anywhere, for example earlier rules for workflows that were merged long ago.

## Affected components and security boundaries

Python code for checks, reports, provisioning and tests. The workflow security check loses only rules that were not called; the rules in use stay unchanged. The NGINX root broker and the Apache adoption check are not touched, because their sources are pinned.

## Acceptance criteria

All checks and tests that passed before still pass. The generated configuration reference stays byte-identical.

## Alternatives considered

Leaving the unused rules in place would suggest checks that do not run.

## Implementation decision

Removed is each top-level function, class and constant whose name occurs only in its own definition, repeated until none was left. Entry points that the Connector or other tools call by name stay.

## Changed files and tests

- `haproxy_spop_runtime_source.py` and its test, seven tests in `test_sonar_reliability_contract.py` and the SPOA cases in `test_prepare_runtime_components.py`
- `check-ci-security-contract.py`, `connector_config_reference.py`, `check-generated-report-layout.py`, `check-common-versions.py`, `generate-case-matrix.py` and smaller parts of further files
- The regenerated test archive and inventory bindings

## Commands and results

| Command | Exit code | Concise result | Run ID or approved evidence path |
| --- | --- | --- | --- |
| 40 Connector lint targets with this Framework | 0 | pass | None |
| 24 Framework lint targets | 1 | 23 pass; two tests of `test-live-matrix-contract` cannot run in this container | None |
| Connector test modules that use the changed files, before and after | 1 | no new failure; 14 failures for the removed SPOP agent are gone | None |
| Digest of the 17 generated configuration documents, before and after | 0 | identical | None |

## Security impact

No security remediation was performed. No active security check changes; the removed workflow rules were not called.

## Documentation and runtime evidence

No documentation outside this record changes. No canonical evidence was created.

## Checks not run

No live run with a web server. `test-live-matrix-contract` does not pass in this container, with or without this change; CI runs it.

## Limitations and residual risk

The HAProxy smoke harness and the CRS profile selection still name the SPOP agent. They move to HTX in a separate change.

## Final diff and review status

The author reviewed the diff, whitespace and absence of secrets. Owner review and CI are recorded in the pull request. The Parent gitlink is unchanged; MRTS is untouched.
