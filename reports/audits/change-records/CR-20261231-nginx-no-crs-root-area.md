# Change Record: CR-20261231-nginx-no-crs-root-area

**Language:** English | [Deutsch](CR-20261231-nginx-no-crs-root-area.de.md)

## Identity

| Field | Value |
| --- | --- |
| Change ID | CR-20261231-nginx-no-crs-root-area |
| UTC date | 2026-12-31 |
| Framework base revision | `075daef5b600d07217d1991964836240196bc90f` |
| Issue or pull request | [#7](https://github.com/Easton97-Jens/ModSecurity-native-test-framework/pull/7) and its follow-up |

## Motivation and problem statement

The NGINX job of the Parent No-CRS workflow always ends blocked with exit 77.
`run-no-crs-baseline.sh` enables the docroot projection, but the job passes no
path for it. The harness also needs a root master and rejects output below a
directory that an unprivileged user owns. The job meets neither condition.

## Affected components and security boundaries

The No-CRS composite action and one new lifecycle script. The boundary is the
use of root on the hosted runner. The harness and its checks do not change.

## Acceptance criteria

- The NGINX smoke passes both baseline cases.
- Only the NGINX smoke runs as root. Provisioning, build, validation and upload
  stay unprivileged.
- Apache, HAProxy and lighttpd keep their current route.

## Alternatives considered

Running the smoke with plain `sudo` fails, because the runner owns the parent
directories. Relaxing that check or the root requirement was rejected: it would
weaken the isolation that the harness proves.

## Implementation decision

For NGINX, the action creates one fresh root-owned directory below `/tmp` with
mode 0711. The runner builds in its `verified` child. Then
`run-nginx-no-crs-isolated.sh` checks these paths, gives the child to root and
runs only `make runtime-smoke-nginx` as root. Root gets a closed list of
variables through `env -i`. `umask 066` lets the worker pass through directories
but not list them or read private files. An exit trap returns the tree to the
runner, also after a failure. The trap then makes the outer directory
readable, because the unprivileged evidence check opens every parent directory.

The first version of the script used Bash arrays. The Parent lint parses every
lifecycle script with `sh -n`, so the submodule update stopped there. The
follow-up uses POSIX shell with the same checks and the same variable list, and
a test parses the script with `sh` and `bash`.

## Changed files and tests

- `.github/actions/connector-ci/reusable-five-connectors-profile/no-crs/action.yml`
- `connector_suite/modsecurity_connector_ci/runtime/lifecycle/run-nginx-no-crs-isolated.sh`
- `ci/checks/security/connector_action_pins.py` and its test: reviewed digest of
  the changed action.
- `connector_suite/reports/testing/test-selection-archive.generated.json`:
  regenerated for the new tests.
- `tests/ci_security/test_nginx_no_crs_isolated.py`: path rejection, closed
  environment, and root use limited to NGINX.

## Commands and results

| Command | Exit code | Concise result | Run ID or approved evidence path |
| --- | --- | --- | --- |
| Parent No-CRS workflow before the change | 1 | NGINX blocked with exit 77 | [52939778203](https://github.com/Easton97-Jens/ModSecurity-native-c-cpp/actions/runs/52939778203) |
| Parent No-CRS workflow with Framework `4c1ec18` | 0 for all four connector jobs | NGINX, Apache, HAProxy and lighttpd pass | [52979420714](https://github.com/Easton97-Jens/ModSecurity-native-c-cpp/actions/runs/52979420714) |
| Parent submodule update with `ce24c04` | 1 | `sh -n` rejects the first script version | [53023626745](https://github.com/Easton97-Jens/ModSecurity-native-c-cpp/actions/runs/53023626745) |
| `sh -n` over all Connector scripts, after the follow-up | 0 | Pass | Local run, not retained |
| `run-nginx-no-crs-isolated.sh` locally, called as root | 0 | PASS, both cases | Local run, not retained |
| `python -m unittest discover -s tests/ci_security` | 0 | 466 tests pass | Local run, not retained |
| `make check-change-records check-bilingual-docs check-doc-links` | 0 | Pass | Local run, not retained |
| `make lint`, `zizmor --offline .github` | 0 | Pass | Local run, not retained |
| `make check-github-actions-pins check-github-actions-permissions` | 0 | Pass | Local run, not retained |

## Security impact

The NGINX job now runs repository code as root on a disposable hosted runner.
The exact-head NGINX job already does this. No check is relaxed.

## Documentation and runtime evidence

This record is the only documentation change. The workflow run
above is the runtime evidence. It used a temporary Parent branch that pinned this
Framework branch.

## Checks not run

The No-CRS workflow was not repeated after merging Framework `master` (#6, #8)
or after the last script changes: the script now derives the outer directory from
`VERIFIED_RUN_ROOT` instead of reading a second variable, and it is POSIX shell.
The local smoke was repeated with that version. The local tests used Python
3.15.0b4 instead of the pinned 3.15.3.

## Limitations and residual risk

The Parent uses this change only after its Framework revision is updated.

## Final diff and review status

The diff contains only the files listed above and the record indexes. No secrets
and no submodule changes.
