# Protected NGINX caller projection

**Language:** English | [Deutsch](protected-nginx-caller-projection.de.md)

The immutable protected broker accepts a five-job inline Parent caller with
deny-default top-level permissions, exact master/non-fork dispatch gates and the
fixed concurrency contract. A one-job wrapper delegating the caller to Framework
does not satisfy that parser. This is separate from ordinary hosted NGINX smoke.

Framework owns the canonical caller and execution/test logic in
`.github/workflows/connector-protected-nginx-root-broker-caller.yml`. The generated
Parent `.github/workflows/run-protected-nginx-root-broker.yml` projects those exact
bytes, replacing only `workflow_call` with `workflow_dispatch` and adding source
revision/hash comments. It retains both protected broker calls at
`1651a59a82f08d76aafc8e818828b052dab2485c` with protected Framework
`dcc62efb5015d3d38032e925068a5f6e6445b3a2`. These protected identities are distinct
from the current Framework source revision generating the caller.

The broker commit is a Connector commit whose gitlink and broker entrypoint both
select that protected Framework revision. The root job checks this pair before any
build (see [connector integration](../connector-integration.md)). A new broker version
therefore needs two steps: first a Connector commit that selects the Framework revision
with the new broker, then a caller that names this commit.

From the Framework checkout, with the approved Framework interpreter, actual
Parent path and exact Framework source revision:

```sh
"$PYTHON" ci/tools/generate-protected-nginx-caller.py --check \
  --parent-root "$CONNECTOR_ROOT" --framework-revision "$FRAMEWORK_SHA"
```

Use `--sync` in place of `--check` only for an authorized projection update.
The generator reads the fixed regular blob from that exact Git object, never a
mutable source copy. Unknown source bytes, symbolic revisions or symlink targets
are rejected. The reviewed source SHA-256 is
`1b10ee42ed0fd135d2c05622b5690ddbc8a83f62ab5f6234a37c813b348424b0`.
Source-body changes require semantic review and ordinary source/generator
contract maintenance; changing a checksum alone is insufficient.

Parent's component synchronizer has a distinct `framework-inline-caller` target.
It reads the fixed candidate workflow as bounded regular Git data, requires the
reviewed source hash, reconstructs the previous projection and writes the new
projection in the existing transaction. It does not import candidate Python,
invent reusable references, or rewrite protected broker identities. The default
object repository is Parent's Framework submodule; isolated preparations can
select an existing read-only object repository with `--framework-object-root`.
Only the exact former delegated caller at its captured baseline is admitted for
one-time migration; altered/mixed callers fail. The frozen historical rejection
fixture remains a negative regression after the current caller is repaired.

Focused on-demand checks require `CONNECTOR_ROOT` to identify the actual Parent
checkout containing the immutable broker Git object:

```sh
"$PYTHON" -m unittest -v tests.ci_security.test_protected_nginx_caller_projection
env ON_DEMAND_TESTS=1 "$PYTHON" -m unittest -v modsecurity_connector_tests.test_protected_nginx_caller_projection
```

The standalone Framework module runs two generator checks with its own exact HEAD, including shallow checkouts. The seven Parent integration checks require explicit CONNECTOR_ROOT, the candidate Parent projector and the immutable broker Git object; missing context fails before execution and is never skipped.

These tests load the Framework-owned broker source, which accepts only the current
Connector repository name.
They prove the generated caller is accepted and weakened gates, writable
permissions and changed/mutable protected pins are rejected. They also compare
Framework generation with Parent's typed projection and exercise exact Git reads.
No privileged broker action, publisher or administrative operation is invoked.

Parser compatibility establishes caller readiness only. Final delivery must
regenerate using the delivered Framework source revision, preserve the actual
Parent/Framework pair, run hosted workflow/security gates and obtain separately
authorized protected-master runtime evidence. No new immutable broker publication
is required solely for this caller-shape correction; no runtime PASS follows.
