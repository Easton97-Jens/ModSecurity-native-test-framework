# Change record: CR-20270101-remove-old-response-hold

**Language:** English | [Deutsch](CR-20270101-remove-old-response-hold.de.md)

## Identity

| Field | Value |
| --- | --- |
| Change ID | CR-20270101-remove-old-response-hold |
| UTC date | 2027-01-01 |
| Framework base revision | `ae873730d90e5af18bea497f4250984a1e33e4d7` |
| Issue or pull request | Recorded in the pull request |

## Motivation and problem statement

No connector holds a response back for Phase 4 any more. The checks and tests still carried the contracts for the earlier hold, so that they could run against both states of the Connector. The mode probes of the HAProxy harness also still expected that a small response is not sent before the Phase 4 result. The scheduled no-CRS baseline therefore failed for HAProxy, although the Connector is correct.

## Affected components and security boundaries

The common-adoption checks for NGINX and Apache, the generator of the configuration reference, the HAProxy mode probes, the recipes of the native C analysis, and test modules with their fixtures. No security boundary changes.

## Acceptance criteria

The checks and tests pass with the current Connector. The NGINX check rejects a Connector that holds headers or body data back again, and one that no longer forwards the headers after an allowed decision.

## Alternatives considered

Keeping both contracts would let a Connector return to the hold without a failing check.

## Implementation decision

The branches for the hold, the release of held data and the separate streaming directive are removed. The direct streaming contract stays and now also requires that allowed response headers go to the next filter at once. Two new mutations prove that. The fingerprint of the Apache check is renewed. The HAProxy mode probes now require a committed response at the Phase 4 result for every response.

## Changed files and tests

- `check-nginx-common-adoption.py`, `apache_common_adoption_base.py`, `connector_config_reference.py`, `native-cfamily-recipes.py`
- `test_nginx_common_adoption.py` and the other NGINX modules for Phase 4, `test_apache_common_adoption.py`, `test_connector_config_reference.py`
- `haproxy_htx_smoke_helper.py` and its test module
- Fixtures for HAProxy and lighttpd, `c_source_contract.py`, and the regenerated archive

## Commands and results

| Command | Exit code | Concise result | Run ID or approved evidence path |
| --- | --- | --- | --- |
| 40 Connector lint targets, Connector master `2c56844` with this Framework | 0 | pass | None |
| 24 Framework lint targets | 1 | 23 pass; two tests of `test-live-matrix-contract` cannot run in this container | None |
| `test_nginx_common_adoption` (130 tests) | 0 | pass | None |
| 12 further changed test modules and the HAProxy helper tests (40) | 0 | pass | None |
| No-CRS baseline for HAProxy 3.2.28, before the change | 1 | five mode probes fail on the committed response | None |
| the same with this change and libModSecurity 3.0.19 | 0 | pass, all five mode probes | None |

## Security impact

No security remediation was performed. The checks that engine errors and native Reject fail closed stay.

## Documentation and runtime evidence

The text of the generated configuration reference does not change. No canonical evidence was created.

## Checks not run

HTTP/2 and HTTP/3 were not run live, and no live run was done for Apache, NGINX and lighttpd.

## Limitations and residual risk

Comments in three harnesses still explain sizes with the earlier hold; the sizes stay valid.

## Final diff and review status

The author reviewed the diff, whitespace and absence of secrets. Owner review and CI are recorded in the pull request. The Parent gitlink is unchanged; MRTS is untouched.
