# Change record: CR-20270101-unused-common-code-checks

**Language:** English | [Deutsch](CR-20270101-unused-common-code-checks.de.md)

## Identity

| Field | Value |
| --- | --- |
| Change ID | CR-20270101-unused-common-code-checks |
| UTC date | 2027-01-01 |
| Framework base revision | `7e649ea45011e6441b49b3ca9bc1481618e507ed` |
| Issue or pull request | Recorded in the pull request |

## Motivation and problem statement

The Connector is about to remove Common code that no connector uses. The automatic Framework update of the Connector failed, because the NGINX C17 source list no longer named two files that the Connector still compiles. Two other checks would fail in the opposite direction, once the Connector removes the unused code.

## Affected components and security boundaries

The NGINX C17 source list and its comparison, the active test inventory, and the Common security contract. No security boundary changes.

## Acceptance criteria

All lint targets of the Connector pass with this Framework, both with the current Connector and with the Connector without the unused code.

## Alternatives considered

Changing both repositories at the same moment is not possible, because the Connector pins the Framework by revision.

## Implementation decision

The C17 script adds `redaction.c` and `crs.c` only while the NGINX module configuration lists them. The comparison with that configuration stays exact for every other file.

The inventory no longer records four headers that only unused code needs. The cases, groups and identifiers are unchanged.

The Common security contract required the word `non_crypto` somewhere in the integrity API. It now requires it in the name of every public hash helper, and it requires the sentence that the hashes do not authenticate event records.

## Changed files and tests

- `check-nginx-c-standards.sh`, `check-nginx-c-standard-wiring.py`
- `check-common-security-contract.py`
- `active-cases.json`; `test-selection-archive.generated.json`, regenerated with its tool

## Commands and results

| Command | Exit code | Concise result | Run ID or approved evidence path |
| --- | --- | --- | --- |
| 40 Connector lint targets, Connector master `d2819e41` | 0 | pass | None |
| the same with the Connector without the unused Common code | 0 | pass | None |
| `make quick-check` in the Connector, both states | 0 | pass | None |
| Common security contract with a hash helper of a wrong name and without the sentence | 1 | fails as intended | None |

## Security impact

No security remediation was performed. The naming rule for hash helpers is stricter than before.

## Documentation and runtime evidence

This paired record and its index entry are new. No runtime evidence was collected.

## Checks not run

The C17 syntax check of the NGINX and HAProxy sources did not run locally, because the host headers are missing here. It runs in CI.

## Limitations and residual risk

The exception for the two source files can be removed after the Connector has dropped them.

## Final diff and review status

The author reviewed the diff, whitespace and absence of secrets. Owner review and CI are recorded in the pull request. The Parent gitlink is unchanged; MRTS is untouched.
