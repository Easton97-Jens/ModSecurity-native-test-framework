# Change record: CR-20270101-event-log-request-fields

**Language:** English | [Deutsch](CR-20270101-event-log-request-fields.de.md)

## Identity

| Field | Value |
| --- | --- |
| Change ID | CR-20270101-event-log-request-fields |
| UTC date | 2027-01-01 |
| Framework base revision | `ef9bade602cf6522ca8cce93277b60ace71649cb` |
| Issue or pull request | Recorded in the pull request |

## Motivation and problem statement

The four Connectors write the same JSONL event log, but not the same content: NGINX and Apache leave the client address empty, and HAProxy also leaves the method and the address of the request empty. The Connector is about to fill these fields. Several checks compare the text of the writers or compile them alone, so they would reject the new code.

## Affected components and security boundaries

The NGINX adoption check, the native HAProxy fixtures and their tests. The order and failure handling that the NGINX writer must keep are still compared exactly.

## Acceptance criteria

The same Framework passes with the Connector before and after the change. With the new Connector, the tests prove the new fields in the written line.

## Alternatives considered

Accepting any code between the writer steps would no longer prove that a failed step stops the write.

## Implementation decision

The NGINX writer may contain the client step, but only complete: with its buffer and at its place before the serializer. Without the buffer the step is rejected, and the other way round. Two tests that compare two lines now set a fixed timestamp, because the serializer will add the current one.

## Changed files and tests

- `check-nginx-common-adoption.py` and a new mutation in `test_nginx_common_adoption.py`
- `test_nginx_bounded_event_uri.py`: new test for a normal, a longest, an oversized and a missing client address
- `test_haproxy_native_physical_events.py`: method, address without query, and client address in every written line
- `native-cfamily-recipes.py`, `haproxy_i10_host_caller_test.c`, four NGINX fixtures and two event tests
- The regenerated test archive and inventory bindings

## Commands and results

| Command | Exit code | Concise result | Run ID or approved evidence path |
| --- | --- | --- | --- |
| Nine changed test modules with the old and the new Connector | 1 | same result for both; eight pass, `test_native_result_event_protocol` has the three errors it had before (sources that no longer exist) | None |
| `check-nginx-common-adoption.py` with the old and the new Connector | 0 | pass | None |
| Four writer mutation tests of `test_nginx_common_adoption` with both Connectors | 0 | pass | None |

## Security impact

No security remediation was performed. No check becomes weaker for the existing writer.

## Documentation and runtime evidence

No documentation outside this record changes. No canonical evidence was created.

## Checks not run

No live run with a web server. The remaining tests of `test_nginx_common_adoption` were not run locally.

## Limitations and residual risk

Both forms of the writer are accepted until the Connector change is merged.

## Final diff and review status

The author reviewed the diff, whitespace and absence of secrets. Owner review and CI are recorded in the pull request. The Parent gitlink is unchanged; MRTS is untouched.
