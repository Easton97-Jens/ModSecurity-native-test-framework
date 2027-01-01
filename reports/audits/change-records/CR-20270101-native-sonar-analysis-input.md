# Change record: current native Connector analysis input

**Language:** English | [Deutsch](CR-20270101-native-sonar-analysis-input.de.md)

## Identity

| Field | Value |
| --- | --- |
| Change ID | CR-20270101-native-sonar-analysis-input |
| UTC date | 2027-01-01 |
| Framework base revision | `795b7e75c385dc567c4f95c407ebdeb9ad7d9548` |
| Issue or pull request | Recorded in the pull request |

## Motivation and problem statement

The Framework master analysis preparation still checks out the former Connector
repository at `e35695dd`. That input lacks a HAProxy helper required by the current
native fixture recipe, so preparation fails before the existing automatic-analysis
Quality Gate can be checked. The current native repository contains the helper.

## Affected components and security boundaries

The analysis workflow and its closed source contract. The source remains an
explicit repository and full commit SHA. Credential confinement, compilation,
extractor requirements and exact-commit Quality Gate checks remain required.

## Acceptance criteria

Analysis input comes from `Easton97-Jens/ModSecurity-native-c-cpp` at reviewed
commit `bbd1c410366623999c4289774473ff198aca8f69`. The workflow contract accepts
that exact input and rejects floating, foreign and retired input sources.

## Alternatives considered

Making the required HAProxy helper optional would hide the wrong analysis input.
Using a moving branch would lose the explicit source identity.

## Implementation decision

Update the workflow repository URL and pinned revision together with the existing
closed validator. Add the retired repository to the existing negative source
controls. Refresh inventory bindings and the archive with their generators.

## Changed files and tests

The workflow, `check-github-actions-workflows.py`, the existing
`test_sonar_analysis_contract.py`, two generated metadata files and this paired
record. Default case selection and production code are unchanged.

## Commands and results

| Command | Exit code | Concise result | Run ID or approved evidence path |
| --- | --- | --- | --- |
| `python -m unittest discover -s tests/security_regression -p test_sonar_analysis_contract.py -v` | 0 | All 21 methods pass, including source and credential counterchecks | None |
| `update-inventory-bindings.py --apply` | 0 | Existing source digest slots refreshed | None |
| `update-test-archive.py` | 0 | Archive regenerated | None |
| `make check-documentation` | 0 | Paired records, links and documentation contracts pass | None |
| Inventory and archive check modes | 0 | Generated metadata is current; case selections are unchanged | None |
| Redacted delivery-diff secret scan | 0 | No finding in the complete changed/new file content | None |
| `git diff --check` | 0 | No whitespace errors | None |

The tests used the existing pinned Python 3.15.3 environment. Hosted compilation
and exact-head CI results belong to the pull request checks.

## Security impact

No Connector security remediation is performed. The source checks remain closed;
no permissions, credentials, analysis mode or Quality Gate settings change.

## Documentation and runtime evidence

This paired record describes the CI correction. No host runtime or load evidence
is produced by this Framework-only patch.

## Checks not run

The full hosted analysis job has not run locally; its prepared toolchain belongs
to the existing CI workflow. Native release retesting is a separate task.

## Limitations and residual risk

The fixed input is a reviewed snapshot, not an assertion that later native commits
have been analysed or accepted.

## Final diff and review status

The scoped diff and generated-selection invariants were reviewed. Local source
and metadata checks pass; final hosted status is recorded on the pull request.
