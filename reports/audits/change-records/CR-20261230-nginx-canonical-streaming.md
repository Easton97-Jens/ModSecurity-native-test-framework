# Change Record: CR-20261230-nginx-canonical-streaming

**Language:** English | [Deutsch](CR-20261230-nginx-canonical-streaming.de.md)

## Identity

| Field | Value |
| --- | --- |
| Change ID | CR-20261230-nginx-canonical-streaming |
| Date (UTC) | 2026-12-30 |
| Framework base revision | `6bd0af99f06f2b133ed86ecbc6ad03f65bf2691e` |

## Motivation and problem statement

The selected NGINX streaming route no longer holds small responses. Three
native local Safe operations still asserted a pre-commit 403. Four parser
controls incorrectly validated native timestamp-based transaction IDs as run
IDs. A static finite-length Strict fixture could complete its declared bytes
before the native terminal abort, so it could not prove an incomplete transfer.

## Affected components and security boundaries

Framework-owned catalog, closed native operation schemas, runners, validators,
fixtures and tests. Parent product code, gitlinks, other host behavior and MRTS
remain separate. No runtime capability is promoted by this change alone.

## Acceptance criteria

Require actual 400/200 parser controls with a unique native transaction and
cleanup; a complete small Safe response with the real P4 log-only decision,
exact body, EOS and cleanup; and incomplete Strict framing followed by a
successful independent request on a live worker. Retain source/run/artifact
binding and reject damaged evidence.

## Alternatives considered

Accepting 200 under the old Deny identities would misrepresent enforcement.
Treating an internal abort event as an observed client abort would lose the
transport requirement. Both alternatives are rejected.

## Implementation decision

Consolidate three duplicate NGINX local operations into the explicitly named
`phase4_safe_local_response`. Preserve the old generic 403 contracts for the
other hosts and mark them inapplicable to this NGINX route. Their pre-commit
coverage is lost, not passed. The two canonical Strict identities each invoke
a fresh synchronized native sequence with incomplete framing and an independent
follow-up. The old static fixture explicitly describes its separate finite-
length terminal behavior and cannot satisfy canonical abort acceptance.

## Changed files and tests

Update the closed catalog/schema/dispatcher/reader/projection contract together.
The parser control accepts only the bounded native default ID structure,
including its millisecond separator. Uniqueness, URI, native events, 400/200 and
cleanup checks remain. Regressions retain foreign/stale/corrupt evidence rejection
and explicitly prevent Safe evidence from claiming pre-commit denial.

## Commands and results

The focused nine-module unittest selection passed all 143 methods. A further
13-method selection retest passed after explicitly restricting the two new
Strict invocations to H1; their evidence cannot qualify H2/H3. Catalog and all
four documentation checks passed. The official maintenance helper refreshed
existing source digests only; all 66 default selectors and 100 expanded cases
remain unchanged. The regenerated specialist archive passed its check.

All 74 fresh native operation layers passed with the clean private Framework
candidate `33aaef9f799ab5b3bea9f20f6a726445d98e0c48` and unchanged external
Parent source. Both canonical Strict identities independently observed an
incomplete chunked response (10428 bytes) followed by a complete independent
15-byte response on a live worker. The separate finite-length terminal smoke
also passed. These are actual operation/smoke results, not a canonical final
acceptance or an official-pin claim. Source identities remain attached to
their original receipts. No task-owned runtime process remained.

Python/shell syntax, inventory/archive checks and the repository's checksum-
locked, redacted exact-commit-range secret scan passed. Earlier failed caller
setups and regression attempts remain retained.

A second fresh 74/74 native operation-layer run passed on exact Framework
head `2f8b21e279bbb742e63988a67a231b05d9dae687`, with no remaining processes or
OOM events. These receipts retain their original source identities.

The initial public PR lint found a stale generated package contract catalog.
Regenerate it with `python ci/tools/generate-framework-contract-catalog.py`;
`make test-contract-api` then passes all 31 methods, including the installed
external-consumer CLI and the distinction between Safe log-only and complete
finite-length terminal output. Inventory expectations remain exact: 169 No-CRS
cases, 354 total public identities, and 201 YAML identities. This follow-up
changes only generated API metadata, API regressions and this paired record;
the native runtime sources and original receipts are unchanged.

## Security impact

No product security remediation or new deep audit was performed. No gate,
credential rule, isolation check or source seal is disabled. Internal native
events and independently observed downstream transport remain distinct.

## Documentation and runtime evidence

This paired Change Record documents the coverage disposition. Retained old
receipts keep their original status and identity; they are not rewritten to
qualify the new contract. Framework-only regression success is not host acceptance.

## Checks not run

Official exact-head CI and a new canonical native run remain pending until the
Framework delivery and official dependency integration are available. No other
connector load matrix or MRTS work is added. An additional archived 54-method
driver subset has the same one failure and six errors on the official base and
the candidate: stale P2 projection/source-alias expectations. They remain
non-passing and are not substituted for the scoped passing regression or native
results. This change does not expand into that historical backlog.

## Limitations and residual risk

Late termination cannot retract bytes already delivered with a known length.
The exceptional native pre-header path has no new canonical proof. Final native
qualification requires the official Framework pin and a fresh complete run.

## Final diff and review status

Published as Draft Framework PR #4 after explicit maintainer approval. Current
head-bound CI must pass before integration. No merge, release or advisory
publication is claimed. The separately prepared Reader-flush patch is excluded.
