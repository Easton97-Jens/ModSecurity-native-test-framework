# Change record: native capability profile report

**Language:** English | [Deutsch](CR-20270102-native-capability-profile-report.de.md)

## Identity

| Field | Value |
| --- | --- |
| Change ID | CR-20270102-native-capability-profile-report |
| UTC date | 2027-01-02 |
| Framework base revision | `e026842a01287ddeb49587f5f4e30d164a018c78` |

## Motivation and problem statement

The optional capability report compares full-lifecycle inventories with generic declarations and rejects valid native profile metadata and capability selections.

## Affected components and security boundaries

Framework report consumption and offline tests only. Connector code, runtime producers, catalog selection, canonical receipts, provenance checks, isolation and MRTS stay unchanged. Parent gitlink disposition: update_required through the official updater.

## Acceptance criteria

Reconstruct the current selected profile, match its complete inventory, retain validate-all and exact current provenance, reject wrong profiles and inventory changes, and never promote negative source states. Preserve original statuses and raw bytes.

## Alternatives considered

Trusting the inventory alone would lose the independent source comparison. Comparing only the generic manifest rejects the maintained overlay. Changing canonical evidence or promoting buffering support would misstate the result.

## Implementation decision

Rebuild the effective contract with the existing source resolver, require result/manifest profile agreement and exact inventory equality, then use the unchanged complete canonical validator. Scope accepted legacy profile observations separately; negative generic capabilities remain negative and unpromoted. Direct generic negative-state promotion remains an error. The Sonar follow-up extracts the profile comparison into a separate helper; an additional counterexample rejects inconsistent internal profile identifiers.

## Changed files and tests

Capability report reader, five focused regression methods, paired test guide and Change Record, and generated specialist metadata. Default test admission, host runners, product source and workflow gates are unchanged.

## Commands and results

| Check | Result | Scope |
| --- | --- | --- |
| Original capability report | FAIL | Retained private baseline |
| Initial focused reader review | 10/11 methods PASS, one error | Retained; caught attempted negative-state promotion |
| Corrected focused reader review | 11/11 methods PASS | Five new and six existing regression methods |
| Complete reader on immutable current-tuple bundles | PASS; 1440 original evidence files unchanged | No host re-execution |

Repository documentation, metadata, complete local lint and the exact eight-file delivery scan pass for `6e3734b`. Hosted Sonar analysis for that head passes with one complexity warning. The follow-up receives focused local checks; complete lint and Sonar at the final head remain required CI gates.

## Security impact

This is a fail-closed report compatibility correction, not an established product vulnerability. It does not change validation predicates, credentials, permissions, source declarations or security settings. All original validation layers remain required.

## Documentation and runtime evidence

The paired test guide documents profile-scoped observations and unpromoted negative source states. Existing private canonical bundles retain their original source/run identities. Reader replay does not establish a fresh runtime result at a new Framework revision. Advisory and raw receipts remain private.

## Checks not run

No new load campaign, product behavior test, protocol campaign, deep security audit or deployment is included in this reader change. Current-head CI and authorized integration remain separate delivery requirements.

## Limitations and residual risk

The legacy profile name response_body_buffered can mean body availability, while the generic declaration means Common BUFFERED mode. The report preserves that distinction and does not infer a full-catalog PASS from selected passing cases. Future profile changes require their own review.

## Final diff and review status

Prepared in an isolated Framework worktree. Parent sources and pins are untouched. Final bytes require local validation and exact-head CI before integration. No direct master push, force-push, administrative bypass or implicit merge authority.
