# Change record: CR-20270101-shared-framework-context-action

**Language:** English | [Deutsch](CR-20270101-shared-framework-context-action.de.md)

## Identity

| Field | Value |
| --- | --- |
| Change ID | CR-20270101-shared-framework-context-action |
| UTC date | 2027-01-01 |
| Framework base revision | `b08942b923e8cee847b7fe65781343cfadc1e8b8` |
| Issue or pull request | Recorded in the pull request |

## Motivation and problem statement

Sixteen Connector jobs repeat the same three steps: read the Framework gitlink, verify the Python interpreter, bind the test context. The Connector will move them into one composite action of its own. The Framework checks read the workflow text and would no longer see these steps.

## Affected components and security boundaries

The workflow reader, the workflow linter and the validation of proposed tool updates. Permissions, credentials and action pins are unchanged.

## Acceptance criteria

The checks give the same results for the current Connector and for the Connector with the shared action.

## Alternatives considered

A Framework-owned action would put one more pinned revision into every job. Relaxing the checks would hide the steps.

## Implementation decision

The reader replaces a call of `$/.github/actions/framework-context` with the steps of that action, so every check still sees what the job executes. It accepts only this path and the exact interpreter binding. A condition, an environment, a failure override or a nested action is rejected.

The linter passes composite actions of the Connector to actionlint and ShellCheck. The validation of tool updates copies the action once the Connector has it.

## Changed files and tests

- `workflow_sources.py`, `lint_workflows.py`, `workflow_update_validation.py`
- `test_workflow_sources.py`, `test_lint_workflows.py`
- `active-cases.json`, `test-selection-archive.generated.json`, regenerated with their tools

## Commands and results

| Command | Exit code | Concise result | Run ID or approved evidence path |
| --- | --- | --- | --- |
| `test_workflow_sources` (31 tests) | 0 | pass | None |
| `test_lint_workflows` (12 tests) | 0 | pass | None |
| 16 workflow test modules with the current Connector, before and after | mixed | same results; the modules with failures failed before as well | None |
| the same 16 modules with the shared action in the Connector | mixed | the same tests pass | None |
| Active groups `supply-chain` and `inventory`, both Connector states | 0 | pass | None |

## Security impact

No security remediation was performed. The closed call contract keeps the steps visible to all checks.

## Documentation and runtime evidence

This paired record and its index entry are new. No runtime evidence was collected.

## Checks not run

The local interpreter was Python 3.15.0b4, not the pinned patch release. CI uses the pinned one.

## Limitations and residual risk

None known.

## Final diff and review status

The author reviewed the diff, whitespace and absence of secrets. Owner review and CI are recorded in the pull request. The Parent gitlink is unchanged; MRTS is untouched.
