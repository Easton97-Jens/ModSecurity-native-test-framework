# Change Record: CR-20270101-libmodsecurity-3-0-19

**Language:** English | [Deutsch](CR-20270101-libmodsecurity-3-0-19.de.md)

## Identity

| Field | Value |
| --- | --- |
| Change ID | CR-20270101-libmodsecurity-3-0-19 |
| UTC date | 2027-01-01 |
| Framework base revision | `02376bffaa025b4913f7bc167efebc649b19a7f4` |
| Issue or pull request | None at record creation |

## Motivation and problem statement

libModSecurity v3.0.19 of 2026-12-21 is a security release. The Framework still
built and tested with v3.0.18. The NGINX Connector also takes over the security fixes of
ModSecurity-nginx v1.0.6, and nine C fixtures do not compile with that source.

## Affected components and security boundaries

The reviewed libModSecurity identity in `ci/lib/common.sh`. Provisioning and builds
accept only this tag and commit. The official repository stays the same.

## Acceptance criteria

- Tag `v3.0.19` and commit `3e7c72a5da28805b9b39b1f08da86eebe4b48aa1` belong together
  in the official repository.
- The compiler guide test expects the same identity.
- The nine NGINX fixture modules pass with the Connector before and after that change.

## Alternatives considered

Staying on v3.0.18 was rejected because its published advisories remain open.

## Implementation decision

Only tag and commit change. The guides in the Connector repository follow through its
submodule update workflow. The fixtures get the new fields and host stubs. One new test
covers an error page that a header filter replaces.

## Changed files and tests

`ci/lib/common.sh`, `test_compiler_guides.py`, nine `test_nginx_*.py` modules, and the regenerated inventory bindings
and test archive.

## Commands and results

| Command | Exit code | Concise result | Run ID or approved evidence path |
| --- | --- | --- | --- |
| `git ls-remote` for the tag in the official repository | 0 | tag points to the commit | None |
| Build of libModSecurity v3.0.19 and of NGINX 1.31.11 with the connector | 0 | passed | None |
| The nine NGINX fixture modules against both Connector states | 0 | passed | None |
| Inventory binding and test archive tools with `--check` | 0 | passed | None |

## Security impact

Builds and tests use the release with the published fixes. The release makes multipart
parsing stricter, so some malformed requests that were accepted before are rejected.

## Documentation and runtime evidence

Paired record added. No runtime evidence is claimed.

## Checks not run

Full connector runtime runs are left to the CI.

## Limitations and residual risk

The Connector repository uses the new release only after its submodule update.

## Final diff and review status

The author reviewed the final diff, whitespace, and the absence of secrets.
Independent review and CI are pending.
