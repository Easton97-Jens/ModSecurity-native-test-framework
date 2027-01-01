# Change record: Apache Off abort event proof

**Language:** English | [Deutsch](CR-20270101-apache-off-abort-proof.de.md)

## Identity

| Field | Value |
| --- | --- |
| Change ID | CR-20270101-apache-off-abort-proof |
| UTC date | 2027-01-01 |
| Framework base revision | `f4437881f8b539a1892f92154a00518d5ae35d65` |
| Issue or pull request | Recorded in the pull request |

## Motivation and problem statement

The Apache smoke runner rejects a current Off decision after the response has
started: the native connector records `abort_connection` with the reason
`native_phase4_mode_off`. The runner accepts that reason only with `deny`, so it
stops before completing the client and event proof.

## Affected components and security boundaries

This changes the Apache smoke runner and artifact verifier's closed event
predicates and their offline regressions. URI, rule, transaction, requested action, committed response, end of
stream and Off mode must still match. Client transport and byte checks remain
separate requirements.

## Acceptance criteria

Accept the current abort/reason pair, retain both legacy pairs and reject
`log_only` or an unrelated reason. Complete the selected runtime proof before
claiming a host result. Preserve default test selection and all other gates.

## Alternatives considered

Accepting any Off event would lose the explicit action/reason contract. Changing
the native event to satisfy the old predicate would change correct product
behaviour for a test-only mismatch.

## Implementation decision

Add exactly one allowed pair to both existing predicates. Execute the shell
predicate in three offline regressions, with one valid and two invalid events.
Extend the artifact proof's existing positive and negative pair checks.
Refresh generated test metadata through the maintained generators.

## Changed files and tests

The Apache shell runner and artifact verifier, their two test modules, generated test metadata and
this paired record. Parent connector code, MRTS and default case admission are
unchanged. Parent gitlink disposition: `update_required` after Framework delivery;
MRTS impact: `default_read_only`.

## Commands and results

| Command | Exit code | Concise result | Run ID or approved evidence path |
| --- | --- | --- | --- |
| Three new event-predicate regressions before the correction | 1 | Current valid pair fails; both counterchecks pass | Private task evidence |
| `python -P -m unittest -v modsecurity_connector_tests.test_apache_sync_proof modsecurity_connector_tests.test_apache_off_proof` | 0 | All 38 methods pass with explicit Parent context | Private task evidence |

| Current pair in artifact proof before the correction | 1 | The current pair is rejected; legacy and negative cases retain their result | Private task evidence |
| Inventory binding and archive generators, then check modes | 0 | Existing admission preserved; three new specialist definitions archived | None |
| `make check-documentation` | 0 | Paired records, links and generated summary contracts pass | None |
| Redacted delivery-content secret scan | 0 | All eight changed/new files checked; no finding | Private task evidence |
| `git diff --check` | 0 | No whitespace errors | None |

The full Apache lifecycle rerun and hosted checks are tracked separately; no
pending check is represented as successful.

## Security impact

This corrects a stale test expectation. It does not change connector decisions,
event generation, permissions, credential handling or a security control.

## Documentation and runtime evidence

This paired record explains the narrower test correction. Independent client
observations and source identity remain mandatory. Raw host receipts stay private.

## Checks not run

At record creation, the full Apache lifecycle rerun and hosted CI are pending.
The new four-connector load campaign and release acceptance remain separate.

## Limitations and residual risk

Offline predicate tests alone do not prove host behaviour or production readiness.
The full lifecycle must still satisfy its original transport and identity guards.

## Final diff and review status

The implementation adds one closed pair to both verifiers and three regressions,
and extends the existing artifact-pair test. Final generated
metadata, runtime and hosted checks are tracked in the pull request.
