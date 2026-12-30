# Change Record: CR-20261230-nginx-streaming-contract

**Language:** English | [Deutsch](CR-20261230-nginx-streaming-contract.de.md)


## Identity

| Field | Value |
| --- | --- |
| Change ID | CR-20261230-nginx-streaming-contract |
| Date (UTC) | 2026-12-30 |
| Base revision | `447c30be2f1371f5efd098aa299985142881ab1e` |

Framework support for the selected NGINX streaming contract.

## Motivation and problem statement

The selected Parent NGINX contract replaces connector-added response holding with native host scheduling. Existing fixed source shapes and specialist fixtures otherwise require obsolete hold fields, a streaming_only option and Content-Length-based early EOS.

## Affected components and security boundaries

Framework-owned NGINX source checking, controlled C fixtures and configuration documentation renderer. Parent product changes, gitlinks and MRTS are outside this commit.

## Acceptance criteria

Match the owner-selected behavior and current source, retain legitimate controls and truthful evidence layers, preserve unrelated hosts and repository boundaries, and keep both documentation languages and generated material current. No runtime promotion without its actual current run.

## Alternatives considered

Replacing every host hold contract would change unrelated connectors. Accepting arbitrary missing functions would weaken source validation. Preserve the historical fixed contract and add only the complete reviewed NGINX streaming shape.

## Implementation decision

Admit a separately explicit complete streaming dispatch shape alongside the historical bounded-hold route. Require the declared native-scheduling contract, all reviewed functions and absence of obsolete hold/config fields. Preserve header/mapper/encoding/file safety checks. Reject early EOS, postcommit finalization, resumed caching and swallowed headers through controlled source mutations. Update actual-C orchestration fixtures and response-origin context guards. Generated documentation selects the new NGINX semantics without changing the other hosts. The default 66 selectors / 100 expanded cases remain unchanged; specialist definitions stay on-demand.

## Changed files and tests

The strict NGINX adoption checker, shared C-source contract helper, two source/runner contracts, four compiled orchestration fixtures and the configuration-documentation renderer change. The existing inventory binding and specialist archive are regenerated. This paired Framework Change Record is the only additional report. Parent documentation is generated/owned separately.


The official inventory maintenance updates one existing source-binding digest only. All 66 selectors and 100 expanded cases are byte-for-byte unchanged; the specialist archive is regenerated.

## Commands and results

Use the existing source-bound NGINX configure/make entrypoints, actual-C unittest fixtures, check-nginx-common-adoption.py, generate-connector-config-reference.py and its checker, update-test-archive.py and its check as applicable to the scope. Host probes use the existing execution-context/namespace preflight and task-owned loopback services. Full commands, immutable source/binary digests and failed attempts remain in private run receipts. This list describes executed operations, not a claim that every tool applies to every scope.

## Security impact

No gate, warning, lock, credential rule, branch protection, default selection or protocol witness is disabled. A new accepted fixed source shape is not a generic bypass. The new source regression includes legitimate cases and rejected mutations. Parent integration must use this separately reviewed Framework and the official submodule updater.

## Documentation and runtime evidence

Four changed regression modules passed 62 methods against the actual private Parent source. Three selected source/manifest contracts and the strict adoption checker passed. Framework archive generation/check and Parent configuration generation/check passed. Controlled collaborators are not actual host transport; Parent-owned independent H1/H2/H3 receipts remain separate. Later record-only and mutation changes require their own final checks.


The additional targeted mutation method rejects all four modified native dispatch shapes. All 22 methods of the existing upstream-source contract class pass, including the guarded native late-Off path and pre-header status dispatch. Ruff passes for the ten changed Python files. Inventory binding, archive generation/check and the final scoped Framework Secrets scan pass. Three bounded Secrets scans pass without findings across the separate packets. All four repository-owned Framework documentation checks pass. Earlier wrong-context and obsolete-source-shape attempts remain failed records.

## Checks not run

No additional deep security audit, historical matrix expansion, unrelated host campaign or MRTS work was started. Final scoped documentation/secret checks are recorded in the maintained private review receipt before publication.

## Limitations and residual risk

No Framework PASS promotes Parent runtime support. Exact public-head CI and separately named merge authorization remain pending. The unrelated private reader-flush follow-up is not included. Historical Parent shapes are retained; missing new helpers in old source are not fabricated.


Public exact-head CI and review are not yet available. Historical green checks do not qualify this private packet. Required delivery gates remain binding.

## Final diff and review status

Local private candidate, not committed or pushed at record creation. Final diff checks, exact file manifests and source receipts are retained separately. No public PR or merge is claimed.


Private maintainer review. No new public branch, advisory publication, merge or release is authorized by this record. The existing public release is unchanged.

The maintainer explicitly approved publication of this reviewed packet as a separate draft PR on 2026-12-30. This approval does not authorize merge, advisory publication or a new release. Additional load evidence is collected separately and may only update the result documentation without expanding the reviewed product changes.
