# Change record: CR-20270101-phase4-without-response-hold

**Language:** English | [Deutsch](CR-20270101-phase4-without-response-hold.de.md)

## Identity

| Field | Value |
| --- | --- |
| Change ID | CR-20270101-phase4-without-response-hold |
| UTC date | 2027-01-01 |
| Framework base revision | `b87b82590c211a27fc6f63ca81d3256a8d1db0ef` |
| Issue or pull request | Recorded in the pull request |

## Motivation and problem statement

Apache, HAProxy and lighttpd are about to stop holding responses of up to 64 KiB back for Phase 4. Many tests and the held-response runner expect the hold, so the Connector cannot change before the Framework does.

## Affected components and security boundaries

The native late-response runner, the lifecycle matrix, the Apache, HAProxy and lighttpd harnesses, their source contracts and the generator of the configuration reference. No security boundary changes.

## Acceptance criteria

The lint targets of the Connector pass with the Connector before and after its change. The runner proves for Safe, Strict and Off that the first part of a response arrives before its end, what the client sees after a late match, and that other streams continue.

## Alternatives considered

Changing both repositories at the same moment is not possible, because the Connector pins the Framework by revision. Checks that run in the Connector CI therefore accept both states.

## Implementation decision

The held-response runner becomes the late-response runner. Its backend sends the first part, waits until the client has it, and then sends the marker. Strict and Off must close an HTTP/1 connection and reset only the affected HTTP/2 stream; Safe must deliver everything and log.

Checks and generated texts look for the header `response_hold.h` of the Connector and choose the matching contract. Harness modes that only tested the hold are removed: `precommit_deny` and `engine_append_failure` of the Apache smoke.

## Changed files and tests

- `tests/runners/native_late_response_run.py`, `native_late_wire.py`, `test_native_late_response.py` replace the held-response files; `live_matrix.py`
- Apache, HAProxy and lighttpd harnesses under `connector_suite/adapters`
- `apache_common_adoption_base.py`, `connector_config_reference.py`, `apache_off_proof.py`
- Test modules for Phase 4 under `connector_suite/modsecurity_connector_tests`
- `active-cases.json` with the same number of cases, and the regenerated archive
- Connector test guide, lifecycle matrix and protocol preparation, in English and German

## Commands and results

| Command | Exit code | Concise result | Run ID or approved evidence path |
| --- | --- | --- | --- |
| 40 Connector lint targets, Connector with the hold and without it | 0 | pass | None |
| 215 test modules with the Connector without the hold | 1 | no failure that the earlier Framework did not have as well | None |
| the same with the Connector that still holds responses | 1 | nine on-demand modules require the new behavior | None |
| Late-response runner on Apache 2.4.58 and HAProxy | 0 | 9 of 9 controls each | None |

## Security impact

No security remediation was performed. The checks that engine errors and native Reject fail closed in every mode stay.

## Documentation and runtime evidence

The guides are updated in both languages. The live runs are local controls, not canonical evidence.

## Checks not run

The late-response runner was not run on NGINX, because no matching build is available here. HTTP/3 was not run.

## Limitations and residual risk

The branches for a Connector that holds responses can be removed after the Connector has changed.

## Final diff and review status

The author reviewed the diff, whitespace and absence of secrets. Owner review and CI are recorded in the pull request. The Parent gitlink is unchanged; MRTS is untouched.
