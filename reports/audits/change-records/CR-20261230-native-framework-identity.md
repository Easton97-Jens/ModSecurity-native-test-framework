# Change Record: CR-20261230-native-framework-identity

**Language:** English | [Deutsch](CR-20261230-native-framework-identity.de.md)

## Identity

| Field | Value |
| --- | --- |
| Change ID | CR-20261230-native-framework-identity |
| Date (UTC) | 2026-12-30 |

Owner-authorized independent native Framework maintenance line from public master `24a03c0ab1c7810ddeb93ff5536490212698f5c9`.

## Motivation and problem statement

The existing Sonar project has rust as main; the organization refuses master Quality Gate queries. A separate repository and project keep both maintenance lines independent.

## Affected components and security boundaries

Framework-only repository/project and exact immutable workflow identity. Parent product, pins and MRTS remain unchanged. The old repository and its Rust branches are untouched.

## Acceptance criteria

Bind only the new exact repository/project, preserve all existing scanner arguments, source scope, 49 native compilation units, redaction, failure propagation and Quality Gate. Verify normal and rejected identity cases. Preserve provenance and bilingual documentation.

## Alternatives considered

Changing rust or the old project would affect another maintenance line. A loose project override or skipped Quality Gate would discard identity checks. Both are rejected.

## Implementation decision

Prepare the narrowly bound native diagnostic entrypoint first, then pin its immutable commit from the new workflow. Keep the two previously admitted Parent entrypoints explicitly bounded during migration. No unpinned action or permissive repository match.

## Changed files and tests

Existing diagnostic action, exact workflow contract/lock, project properties, focused tests and README pair. Only one paired Change Record. No product test selection expansion.

## Commands and results

Initial public clone and empty-repository bootstrap verified at exact master24a; clean source and no tracked Rust/Cargo files. Scoped migration validation is pending.

## Security impact

Configuration identity migration only. No finding or product fix is introduced; existing scanner confidentiality and gates stay mandatory. Credentials stay in the service/secret store, outside Git and reports.

## Documentation and runtime evidence

README provenance names the original repository and exact imported commit. No new connector runtime qualification is claimed by this infrastructure task.

## Checks not run

New-project authenticated CI analysis is not yet available: its repository credential must be configured by the account owner. Existing scoped offline checks will run before PR delivery.

## Limitations and residual risk

A green historical source commit is not a green run in the new repository. Parent adoption through its official updater is a separate later step. The advisory remains private.

## Final diff and review status

Task branch prepared; publication, current-head CI and regular review remain delivery gates. No Framework/Parent merge or pointer update is claimed.
