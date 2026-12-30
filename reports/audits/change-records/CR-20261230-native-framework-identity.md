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

Bind only the new exact repository/project. Preserve the complete closed 48-unit native build inventory and source provenance. Keep the owner-selected Automatic Analysis and verify its official app's Quality Gate for the exact commit, project and PR/master context. Retain failure propagation and bounded credential use. Verify normal and rejected identity cases and maintain bilingual documentation.

## Alternatives considered

Changing rust or the old project would affect another maintenance line. A loose project override or skipped Quality Gate would discard identity checks. Both are rejected.

## Implementation decision

Retain the narrowly bound diagnostic entrypoint and two exact legacy Parent callers for compatibility. The Framework workflow follows the owner's explicit Automatic Analysis choice: compile all native sources, then read the official Sonar GitHub App check through GitHub's API. The gate fixes app ID 12526, slug sonarqubecloud, owner SonarSource and the project; it also checks the immutable head SHA, PR/master details URL and successful Quality Gate outcome. Missing, ambiguous, stale or failed results cannot pass. Read-only contents/checks permissions and a ten-minute deadline bound the call. Both workflow validators enforce the same complete source/credential profile and fixed inline-body digest. The generic token allow-list is unchanged.

## Changed files and tests

Existing diagnostic action, canonical source and generated lock, inline Automatic Analysis gate, both workflow validators, same-revision fuzz source URL, project properties, focused tests and README pair. Only one paired Change Record. Generated inventory/archive views follow their existing generators. No product test selection expansion. The inherited CPython/common-version publishers remain restricted to the original repository and inactive here pending separate maintenance setup.

During preparation, owner-merged dependency PR #1 advanced master to `1f0dee3e71734c0ad1fb6c620b9f6aa55a6214ad` with PyYAML 6.0.5 development requirements. The task branch incorporates that merge and aligns the existing canonical/CI source locks with that already selected version. The source archive URL and SHA-256 come from the [official PyPI release metadata](https://pypi.org/pypi/PyYAML/6.0.5/json). The four existing isolated backend wheel pins stay fixed; the real source-install test and updated dependency checks remain delivery gates. Wrong-source rejection tests still alter the actual selected source.

The build manifest's only change is the reviewed 6.0.5 source URL. Its fixed CI-validator digest is updated to `4a8de2107204f552e9ada78847da8dabd1a7d2e82688c50ea1c9a6b15deeaaef`; validation still requires this one exact file, with no fallback or skipped check. The installer implementations retain their existing digests.

PR CI identified four stale source digests in the existing inventory. Run `python connector_suite/modsecurity_connector_ci/tools/update-inventory-bindings.py --apply`, then its `--check`, followed by `python connector_suite/modsecurity_connector_ci/tools/update-test-archive.py` and its `--check`. All four commands pass. An independent before/after comparison verifies that only those four source-binding hashes changed in the inventory; its 66 execution selectors and 100 expanded catalog cases are identical. The regenerated archive retains 6,561 specialist definitions. These are catalog counts, not new executions or runtime PASS results.

## Commands and results

Initial public clone and empty-repository bootstrap verified at exact master24a; clean source and no tracked Rust/Cargo files. On the final Automatic Analysis candidate, all 179 targeted regressions pass: 58 Node diagnostics/gate tests, 5 frozen callers, 21 Sonar scope/compiler contracts, 30 workflow-source cases, 14 canonical workflow-pin cases, 13 common-pin cases, 13 source-installer cases, 16 canonical Python-pin cases and 9 generic workflow cases. The actual inline gate is executed offline with virtual time/HTTP, including wrong app, commit, project, PR, conclusion, missing result and timeout cases. Both complete workflow/CI validators, canonical pin checks, dependency/version checks, four targeted documentation checks and scoped Ruff checks pass. The native inventory is checked against every source file; the real compiler object/argv probe remains mandatory.

Earlier failed fixture/migration attempts and isolated one-second timing-test failures remain historical; the unchanged timing test also passed in the complete 16-test Python-pin suite. All attempts are retained. Local full quick-check attempts exhausted the initial 600-second and later 1,500-second budgets and are not PASS. Hosted full scaffold-lint at b3b8b1e succeeded; the final head must pass its own complete CI. No rejection check or timeout threshold was weakened.

Before incorporating dependency PR #1, offline Python was 3.15.3 with PyYAML 6.0.3. After incorporating it, a separate Framework environment successfully installs PyYAML 6.0.5 from the verified source through the unchanged repository installer. Final local checks use this updated dependency contract. Offline Node is 22.22.1. The retained legacy diagnostic action declares Node 24; the new inline gate uses the hosted runner's Node runtime and still requires its own live CI proof.

## Security impact

Configuration identity migration only. No finding or product fix is introduced; existing scanner confidentiality and gates stay mandatory. Credentials stay in the service/secret store, outside Git and reports.

## Documentation and runtime evidence

README provenance names the original repository and exact imported commit. No new connector runtime qualification is claimed by this infrastructure task.

## Checks not run

The final Automatic Analysis gate requires a live current-head CI run and review. It uses the built-in read-only GitHub token. The prior manual scanner conflicted with Automatic Analysis; its failure remains historical and is replaced by the explicitly selected automatic gate. At b3b8b1e, the separate native compilation of all 48 units and all non-scanner CI checks passed. The first automatic-gate head's CI exposed a direct CLI import missing the Framework root when PYTHONPATH is absent. The checker now loads its own repository root explicitly; its existing CLI regression removes PYTHONPATH and enables PYTHONSAFEPATH. This does not substitute for the final head's checks.

## Limitations and residual risk

A green historical source commit is not a green run in the new repository. Automatic Analysis ignores sonar-project.properties and does not import this workflow's compilation database or coverage; the native build and app analysis are separate evidence. Parent adoption through its official updater is a separate later step. The advisory remains private.

## Final diff and review status

Published as draft Framework PR #2. The Automatic Analysis follow-up still requires current-head CI and regular review. No Framework/Parent merge or pointer update is claimed.
