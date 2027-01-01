# Change record: native NGINX core event roles

**Language:** English | [Deutsch](CR-20270101-nginx-core-event-roles.de.md)

## Identity

| Field | Value |
| --- | --- |
| Change ID | CR-20270101-nginx-core-event-roles |
| UTC date | 2027-01-01 |
| Framework base revision | `330ebacf3396e49c983b4de876c63ff08a3a52ae` |
| Issue or pull request | Recorded in the task-owned pull request |

## Motivation and problem statement

The aggregate core reader rejects valid native NGINX event roles. The real
streaming barrier is observed during append; the rule decision follows at EOS.
The reader searches only rule events for the barrier fields. It also counts
both the native completion and the resulting intervention's EOS-state flag as
two Engine completions.

## Affected components and security boundaries

Framework-owned aggregate evidence consumption and offline regressions only.
Parent connector code, event producers, raw receipts, source identity, schemas,
isolation and privacy controls are unchanged. Parent gitlink disposition:
`update_required` after separate Framework delivery. MRTS: `default_read_only`.

## Acceptance criteria

Require a real canonical Safe rule decision and a native append observation
from the same transaction, connector, integration and phase. Require exactly
one native completion and one matching Safe intervention at EOS, with equal
valid byte counters and no additional EOS-state record. Missing, duplicate,
foreign and inconsistent records must fail. Preserve other hosts' exactly-once
check and the compact Parent default selection.

## Alternatives considered

Attaching append-time observations to a later rule event would blur their timing.
Counting every `eos_seen` state flag as an Engine invocation rejects the existing
two-role producer contract. The reader can check both records and their causal
link directly without modifying either record.

## Implementation decision

Resolve the native rule decision first, then select only same-transaction native
append observations for the two barrier cases. Validate the existing NGINX
completion/intervention pair by role, message ID, action, mode, visible status
and consistent nonnegative counters. Other hosts retain the original one-event
EOS check. The new Framework-native self-test runs through `make lint`.

## Changed files and tests

Aggregate reader, three Framework-native regression methods, their Make target,
the generated specialist archive, the EN/DE test guide and this paired record.
Counterexamples cover unrelated declared transaction IDs, wrong connector,
integration, phase or role, absent rule decisions, invalid barrier flags,
missing/duplicate/unknown EOS records, unsafe decisions and inconsistent counters.

The Sonar follow-up splits the module-loader precondition into two assertions,
so a failure identifies the missing component directly; test behavior is unchanged.

## Commands and results

| Command | Exit code | Concise result | Run ID or approved evidence path |
| --- | --- | --- | --- |
| Existing aggregate reader on frozen four-host bundles | 1 | Reproduced the three NGINX reader errors | Private task evidence |
| `python -P -m unittest -v modsecurity_connector_tests.test_six_connector_core_completion` | 0 | Five existing contract methods pass | Private task evidence |
| `make test-native-core-event-contract` | 0 | Three new self-tests and their counterexamples pass | Private task evidence |
| Corrected aggregate reader on the same immutable bundles | 0 | Read-only consumer regression passes for all four hosts | Private task evidence |
| `ci/tools/sync-maintenance-test-views.py --write` | 0 | Maintained generator adds three specialist definitions; default admission unchanged | None |

| Initial `make lint` with a private report-path override | 2 | Regular test groups completed; report reader rejected the unsupported input root | Private task evidence |
| Remaining unchanged lint commands with the maintained Framework report input | 0 | Report-promotion guard, data-flow checks, catalog, provisioning and documentation checks pass | Private task evidence |
| `make check-documentation` | 0 | Links, bilingual pairs, source paths, records and freshness checks pass | Private task evidence |

The initial aggregate failure is retained. Transfer line endings were then
normalized to Linux form and generated source hashes refreshed. Final focused,
format and delivery checks are repeated on those exact bytes. The complete
current-head `make lint` invocation remains a required hosted CI gate; no failed
local invocation is relabelled as successful.

## Security impact

This corrects fail-closed reader compatibility, not a product security defect.
It preserves the required observations and tightens their role and transaction
checks. No security remediation, permission change, raw-data rewrite or
relaxation of provenance, privacy or runtime validation is performed.

## Documentation and runtime evidence

The paired test guide documents the Framework-only self-test and its scope.
Read-only checks against existing private host receipts validate the consumer;
they do not constitute a fresh host run or promote connector readiness. Advisory
and raw receipts remain private. Official Parent pin integration and final host
qualification remain separate delivery requirements.

## Checks not run

No new host run, load campaign or deep security audit is part of this consumer
correction. Exact-current-revision integration and runtime gates remain required
for the separate Parent release task. Hosted CI is evidenced on the current PR.

## Limitations and residual risk

The NGINX role checks describe the current native event contract. Future producer
changes require their own reader and regression review. Offline fixtures and a
read-only replay do not establish production support or full protocol coverage.

## Final diff and review status

Prepared in a separate Framework worktree; Parent and MRTS pins are unchanged.
The final candidate must pass maintained checks and a redacted delivery scan.
Framework master integration requires separate explicit authorization. There is
no direct master push, force-push, gate bypass or automatic merge.
