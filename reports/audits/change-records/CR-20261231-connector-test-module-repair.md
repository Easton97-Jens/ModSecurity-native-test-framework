# Change Record: CR-20261231-connector-test-module-repair

**Language:** English | [Deutsch](CR-20261231-connector-test-module-repair.de.md)

## Identity

| Field | Value |
| --- | --- |
| Change ID | CR-20261231-connector-test-module-repair |
| UTC date | 2026-12-31 |
| Framework base revision | `c02a17a95e5ecd9c3c21db6a41b78633a7c0230b` |
| Issue or pull request | None at record creation |

## Motivation and problem statement

37 on-demand test modules for the native Connectors failed: NGINX 26, HAProxy 5,
Apache 4, and lighttpd 2. Most of them no longer matched the Connector code, the
workflows, or the Framework layout. A red module proves nothing, so the contracts
behind these modules were not checked.

## Affected components and security boundaries

The 37 modules, one shared test helper, the bounded NGINX case runner, one call in
the NGINX smoke harness, and the NGINX common adoption checker. The bounded runner
crosses a privilege boundary through `sudo`.

## Acceptance criteria

- Every one of the 37 modules passes with the current Connector `master`.
- The NGINX modules also pass with the native streaming variant that is under review.
- No assertion is weakened to become green. A test is removed only when its product
  no longer exists.
- Deliberate faults in the product code or workflow make the modules fail.

## Alternatives considered

Removing the modules was rejected because their products still exist. Skipping them
was rejected because it would hide the missing coverage.

## Implementation decision

Each test follows the current behaviour and keeps its original claim. The HAProxy
evidence workflow module is rewritten: HAProxy left that workflow with Framework
PR #306, so its projection, verification, and upload steps no longer exist. The
module now proves that HAProxy is refused before a runtime starts and that the
remaining privileged step keeps its boundary.

Four faults were in the tools and not in the tests:

- The bounded NGINX runner started Framework helpers without their import paths,
  bound outdated file locations, and expected one retired case per variant. It now
  passes an explicit environment, binds the current locations, and expects 59 and
  60 cases. The privileged step uses Python `-P` instead of `-I`, because `-I`
  ignores the required fixed `PYTHONPATH`. `sudo env -i` still removes the
  environment of the caller.
- The NGINX smoke harness derived the output root from the result path, so every path
  authorized itself. It now uses the validated log root. Two passing modules expected
  the old value and are adapted.
- The adoption checker accepted a holding Connector that releases its response
  headers on a repeated header filter call.
- The adoption checker accepted changed header forwarding in the streaming variant.

The protected workflow tests now check every job by itself. A text search over the
whole file missed a weakened copy of a guard or permission.

## Changed files and tests

Changed: `run-bounded-nginx-cases.py`, `run_nginx_smoke.sh`,
`check-nginx-common-adoption.py`, `header_driver_test_support.py`, the test modules
in this diff, and the regenerated inventory bindings and test archive.

## Commands and results

| Command | Exit code | Concise result | Run ID or approved evidence path |
| --- | --- | --- | --- |
| 36 modules, Connector `bd57445` | 0 | passed | None |
| 36 modules, native streaming variant | 0 | passed, one test skipped because it covers only the holding variant | None |
| `test_nginx_common_adoption`, every test method separately, both variants | 0 | 135 passed for each variant, including skips for the variant that does not apply | None |
| about 800 sampled single faults in product code and workflows | not applicable | every module detected at least one relevant fault; most undetected faults are outside the claim of the module | None |
| all other connector modules, compared with the base revision in the same environment | 1 | 60 modules outside this scope fail with the same tests as before; no new failure | None |
| `unittest discover` for `tests/ci_security`, `contract_api`, `workflow_contract`, `makefile_contract` | 0 | passed | None |
| `make check-documentation` | 0 | passed | None |
| inventory binding and test archive tools with `--check` | 0 | current | None |

## Security impact

No vulnerability in the Connector was remediated. The adoption checker now rejects
two unsafe source changes that it accepted before, and the NGINX test harness no longer
writes a case result outside its log root.

## Documentation and runtime evidence

Paired record and index updated. No runtime evidence is claimed.

## Checks not run

No canonical No-CRS or CRS run, no protected workflow run, and no real `sudo` run of
the bounded NGINX runner.

## Limitations and residual risk

The sampled faults are not a complete mutation test. The protected workflows still
require the former repository name `ModSecurity-conector`. The tests describe that
state and do not change it, so these jobs do not start in the current repository.

## Final diff and review status

The author reviewed the final diff, whitespace, and the absence of secrets.
Independent review and CI are pending.
