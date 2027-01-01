# Change Record: CR-20270101-native-nginx-root-broker-caller

**Language:** English | [Deutsch](CR-20270101-native-nginx-root-broker-caller.de.md)

## Identity

| Field | Value |
| --- | --- |
| Change ID | CR-20270101-native-nginx-root-broker-caller |
| UTC date | 2027-01-01 |
| Framework base revision | `dcc62efb5015d3d38032e925068a5f6e6445b3a2` |
| Issue or pull request | Pull request of this branch |

## Motivation and problem statement

The caller of the protected NGINX root workflow still pins a commit pair of the
retired repositories, so the workflow does not start. The root job for the current
repository is merged, and the Connector `master` selects it.

## Affected components and security boundaries

The reviewed caller source and its projection into the Connector. The caller decides
which code reaches the root job.

## Acceptance criteria

- The caller pins one Connector commit and one Framework commit, both on `master`.
- The Connector commit selects exactly that Framework commit.
- No caller source refers to the retired repositories.

## Alternatives considered

Pinning branch names was rejected, because root must run only reviewed, pinned code.

## Implementation decision

The caller pins Connector `1651a59a82f08d76aafc8e818828b052dab2485c` and Framework
`dcc62efb5015d3d38032e925068a5f6e6445b3a2`. The digest of the caller source is updated
with it. Structure, permissions and trigger of the caller stay the same.

## Changed files and tests

- The caller source `connector-protected-nginx-root-broker-caller.yml` and its
  contracts in `protected_nginx_caller.py`, `protected_nginx_broker_caller.py`,
  `check-python-version-contract.py` and `connector_action_pins.py`.
- Tests of these files, the active test inventory and the generated test archive.
- `docs/testing/protected-nginx-caller-projection.md` and its German counterpart.

## Commands and results

| Command | Exit code | Concise result | Run ID or approved evidence path |
| --- | --- | --- | --- |
| Caller, projection and action pin tests | 0 | PASS | Local run, not retained |

## Security impact

The caller selects reviewed code of the current repositories by full commit ID. It
still accepts only a manual start on the protected `master` and passes no secrets.

## Documentation and runtime evidence

The document listed above names the new pair. There is no hosted evidence yet.

## Checks not run

The hosted workflow runs only after the Connector has projected this caller.

## Limitations and residual risk

The Connector has to adopt this caller in a reviewed change, because its automatic
submodule update stops at a changed protected contract. Later changes of the root job
need the same two steps.

## Final diff and review status

The diff contains only the files listed above and the record indexes. No secrets and
no submodule changes.
