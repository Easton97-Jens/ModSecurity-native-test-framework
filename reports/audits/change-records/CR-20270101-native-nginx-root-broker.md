# Change Record: CR-20270101-native-nginx-root-broker

**Language:** English | [Deutsch](CR-20270101-native-nginx-root-broker.de.md)

## Identity

| Field | Value |
| --- | --- |
| Change ID | CR-20270101-native-nginx-root-broker |
| UTC date | 2027-01-01 |
| Framework base revision | `7e649ea45011e6441b49b3ca9bc1481618e507ed` |
| Issue or pull request | Pull request of this branch |

## Motivation and problem statement

The protected NGINX root workflow cannot start. Its caller and the Framework
forwarding workflow name a commit of the retired Connector repository. That commit
also requires the retired repository name. It does not exist in the history of the
current repository, so a rename alone does not help.

## Affected components and security boundaries

The protected NGINX root job and the broker program it starts. The boundary is the
step from the unprivileged build to fixed root actions on a hosted runner. The set of
fixed root actions stays the same, and the broker gets one additional admission check.

## Acceptance criteria

- The Framework owns the real root job for the current Connector repository.
- Job body, Connector gitlink and broker program come from one Framework revision,
  and the job proves that before any build.
- Root starts only the broker, and only through the authenticating Connector
  entrypoint `ci/run-trusted-framework.py`.
- The variants without CRS and with CRS pass locally with a real root NGINX start.

## Alternatives considered

Restoring the old commit in the current repository was rejected: it would bring back
the old repository name and NGINX 1.31.4. Calling the job from the moving Connector
`master` was rejected, because root must run only reviewed, pinned code.

## Implementation decision

`connector-nginx-root-broker-historical.yml` holds the job `trusted-root-smoke`
instead of a forwarding call. The job body is the reviewed one of the retired
broker. These points differ:

- It uses the current repository name and NGINX 1.31.11 with its reviewed digest.
- The broker program now lies in the Framework. One shared shell function compares
  the Connector entrypoint, `ci/run-trusted-framework.py` and the broker program
  with their Git objects before each use. The entrypoint authenticates the program
  again and runs it from a sealed copy.
- A new check requires the protected Connector entrypoint to select exactly the
  Framework revision that the caller names.
- The component build now bundles PCRE2 and binds it through a run path. The broker
  rejects run paths, because they would let root load libraries from a directory of
  the unprivileged runner. Under the `protected-nginx-broker` contract the build
  therefore links the PCRE2 of the distribution and sets no run path. All other
  builds keep the bundled PCRE2.
- The broker now also inspects the NGINX binary for run paths. Before, it inspected
  only the module and libModSecurity.
- The first complete local run of the root actions showed defects that no mocked test
  could find. They are fixed:
  - `nginx -t` leaves an empty PID file. `start` read it instead of waiting for the PID.
    The configuration test now removes the empty file, and `start` waits for content.
  - A failed `start` did not collect its child process and hid the first error behind a
    timeout. It now collects the child.
  - The NGINX worker could not reach its document root, because the two broker
    directories above it allowed only root and the runner group. They now have mode
    `0711`: other users can pass through, but cannot list them. Every directory below
    still denies other users any access.
  - `stop` dropped the mark that the profile was verified, so the evidence could not be
    written afterwards. It now keeps an existing mark and never adds one.
  - NGINX opened its early error log below the build prefix, which the unprivileged build
    user owns. Every start now names the log of the broker root.
  - The step that fetches CRS did not name the Framework root, which the provisioner
    requires.
  - CRS 4.30.0 ships three empty plugin files instead of one. The broker admits exactly
    these three, each bound to its Git object.
  - The CRS bundle left out the `rules/*.data` lists that the rules read. It now contains
    them. They are verified like every other file and never included as configuration.
  - ModSecurity creates the serial audit log while NGINX loads its configuration. The
    broker required it to be absent. It may now also be empty before the first request.

The file keeps its name, because the Connector entrypoint and its update tools
refer to it. The caller stays unchanged for now: it must pin a Connector commit that
already selects this Framework revision. A following change pins it.

## Changed files and tests

- `.github/workflows/connector-nginx-root-broker-historical.yml`
- `connector_suite/modsecurity_connector_ci/runtime/broker/nginx_root_broker.py`:
  repository name, NGINX version, run path check of the binary and the fixes named above.
- `connector_suite/modsecurity_connector_ci/provisioning/components/prepare-runtime-components.py`:
  PCRE2 linkage of the protected contract.
- `modsecurity_test_framework/workflow_sources.py`,
  `connector_suite/modsecurity_connector_ci/checks/common/check-python-version-contract.py`
  and `ci/checks/security/connector_action_pins.py`: contracts of the new job.
- Tests of these files, the active test inventory and the generated test archive.
- `docs/connector-integration.md`, `docs/testing/protected-nginx-caller-projection.md`
  and their German counterparts.

## Commands and results

| Command | Exit code | Concise result | Run ID or approved evidence path |
| --- | --- | --- | --- |
| All steps of the caller and root workflow locally, unprivileged user with `sudo`, without CRS | 0 | PASS, NGINX 1.31.11 as root with an unprivileged worker, 200 and 403, cleanup PASS | Local run, not retained |
| The same with CRS | 0 | PASS, CRS 4.30.0 with rule 949110 in the audit log, cleanup PASS | Local run, not retained |
| Evidence check of the caller for both variants | 0 | PASS | Local run, not retained |
| 20 affected test modules before and after the change | 1 | No new failure; the remaining failures also occur without this change | Local run, not retained |
| `make lint`, each step | 0 | PASS | Local run, not retained |

## Security impact

The root job now runs code of the current repositories. Connector and Framework stay
pinned to full commit IDs, and both must be part of the reviewed chain. The job keeps
`contents: read`, accepts only a manual start on the protected `master` and receives
no secrets.

## Documentation and runtime evidence

The documents listed above describe the new job. The local runs are not evidence of a
hosted run.

## Checks not run

The hosted workflow cannot run before the Connector pins this revision and the caller
pins that Connector commit.

## Limitations and residual risk

Until the caller is repinned, the protected workflow still does not start. The local
runs used Ubuntu 24.04 instead of the hosted Ubuntu 26.04. The protected profile
tests the PCRE2 of the distribution, not the pinned one.

## Final diff and review status

The diff contains only the files listed above and the record indexes. No secrets and
no submodule changes.
