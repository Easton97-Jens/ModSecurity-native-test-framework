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

Bind only the new exact repository/project, preserve all existing scanner arguments, source scope, the complete closed inventory of 48 native compilation units, redaction, failure propagation and Quality Gate. Verify normal and rejected identity cases. Preserve provenance and bilingual documentation.

## Alternatives considered

Changing rust or the old project would affect another maintenance line. A loose project override or skipped Quality Gate would discard identity checks. Both are rejected.

## Implementation decision

Prepare the narrowly bound native diagnostic entrypoint first, then pin its immutable commit from the new workflow. Keep the two previously admitted Parent entrypoints explicitly bounded during migration. No unpinned action or permissive repository match.

## Changed files and tests

Existing diagnostic action, canonical source and generated lock, exact workflow contracts, same-revision fuzz source URL, project properties, focused tests and README pair. Only one paired Change Record. No product test selection expansion. The inherited CPython/common-version publishers remain restricted to the original repository and inactive here pending separate maintenance setup.

During preparation, owner-merged dependency PR #1 advanced master to `1f0dee3e71734c0ad1fb6c620b9f6aa55a6214ad` with PyYAML 6.0.5 development requirements. The task branch incorporates that merge and aligns the existing canonical/CI source locks with that already selected version. The source archive URL and SHA-256 come from the [official PyPI release metadata](https://pypi.org/pypi/PyYAML/6.0.5/json). The four existing isolated backend wheel pins stay fixed; the real source-install test and updated dependency checks remain delivery gates. Wrong-source rejection tests still alter the actual selected source.

The build manifest's only change is the reviewed 6.0.5 source URL. Its fixed CI-validator digest is updated to `4a8de2107204f552e9ada78847da8dabd1a7d2e82688c50ea1c9a6b15deeaaef`; validation still requires this one exact file, with no fallback or skipped check. The installer implementations retain their existing digests.

PR CI identified four stale source digests in the existing inventory. Run `python connector_suite/modsecurity_connector_ci/tools/update-inventory-bindings.py --apply`, then its `--check`, followed by `python connector_suite/modsecurity_connector_ci/tools/update-test-archive.py` and its `--check`. All four commands pass. An independent before/after comparison verifies that only those four source-binding hashes changed in the inventory; its 66 execution selectors and 100 expanded catalog cases are identical. The regenerated archive retains 6,561 specialist definitions. These are catalog counts, not new executions or runtime PASS results.

## Commands and results

Initial public clone and empty-repository bootstrap verified at exact master24a; clean source and no tracked Rust/Cargo files. At source `3fb37e326e63ad83923e1ed428b4b42c4f498313`, all 127 targeted regressions pass: 44 Node diagnostics, 5 frozen callers, 21 Sonar scope/compiler contracts, 30 workflow-source cases, 14 canonical workflow-pin cases and 13 common-pin cases. The native inventory is checked against every source file; a real compiler object/argv probe remains mandatory. Canonical workflow generation, workflow/CI trust checks and the four targeted documentation checks pass. Earlier failed fixture/migration attempts are retained as history; no rejection check was disabled. The local quick-check exceeded the initial 600-second driver budget and is not qualified. A complete run with the repository's 25-minute budget and exact-head CI remain required; results belong in the PR delivery record.

Before incorporating dependency PR #1, offline Python was 3.15.3 with PyYAML 6.0.3. After incorporating it, a separate Framework environment successfully installs PyYAML 6.0.5 from the verified source through the unchanged repository installer. Its 13 source-installer, 16 canonical Python-pin and 13 common-pin regressions pass, together with the Python dependency/version contracts and Ruff checks. The final identity tests and exact-head CI must use this updated dependency contract. Offline Node is 22.22.1; the GitHub action still requires Node 24, so its live CI is a separate gate.

## Security impact

Configuration identity migration only. No finding or product fix is introduced; existing scanner confidentiality and gates stay mandatory. Credentials stay in the service/secret store, outside Git and reports.

## Documentation and runtime evidence

README provenance names the original repository and exact imported commit. No new connector runtime qualification is claimed by this infrastructure task.

## Checks not run

New-project authenticated CI analysis has not run on the migration head yet. Repository secret-name metadata confirms SONAR_TOKEN exists; no credential value is read or committed. Live new-project CI and current-head review remain required.

## Limitations and residual risk

A green historical source commit is not a green run in the new repository. Parent adoption through its official updater is a separate later step. The advisory remains private.

## Final diff and review status

Task branch prepared; publication, current-head CI and regular review remain delivery gates. No Framework/Parent merge or pointer update is claimed.
