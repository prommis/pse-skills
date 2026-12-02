# Validate the Current Flowsheet

Read the sections needed for the current change. Validate the requested scope and report the evidence obtained. Comments and formatting alone do not require model execution.

## Choose the Checks

In Progressive and Guided Build, check the completed increment before continuing. In End-to-End Build, combine checks where one run can cover the requested stages. Use an earlier check when an uncertain dependency or failure needs to be isolated.

| Change | Evidence to check |
|---|---|
| Imports or runner connections | Syntax, required imports, and Inspector integration |
| Units, properties, or connections | Model construction, requested topology, compatible ports, and expanded arcs |
| Operating conditions or scaling | Intended values, units, indices, fixed status, scaling targets, and degrees of freedom |
| Initialization or recycle behavior | Required states, supported initialization sequence, and convergence when requested |
| Solving, costing, or optimization | The requested setup, actual solver results, and relevant outputs |

These are starting points, not a restriction on investigating a concrete concern. Reuse valid evidence. Repeat checks when edits invalidate their results. Do not run a later stage whose prerequisites failed.

Keep execution within the user's scope. Importing or running a flowsheet can write files and history. If runtime verification is unavailable or not authorized, perform applicable static checks and state what remains unverified.

## Check Syntax, Imports, and Integration

Parse the current file without executing it. Reuse verified imports. For uncertain APIs, use [model discovery](model-discovery.md#find-the-required-interfaces).

For explicit module-level `from module import symbol` statements without aliases, the bundled helper can check their presence and reject test-only dependencies:

```text
<selected-python> <skill-directory>/scripts/verify_file_imports.py "<flowsheet.py>" <module> <symbol> [<module> <symbol> ...]
```

This helper does not import the target or verify package availability. For aliases or other valid import styles, inspect the syntax directly and check the relevant imports in the selected environment. Do not rewrite valid code just to fit the helper. Use `--allow-test-only` only for a dependency explicitly accepted by the user.

Follow [Inspector integration checks](inspector-integration.md#check-the-integration) when runner connections, phases, or result capture change. Static checks do not establish successful construction or solving.

## Run the Required Scope

Use `ifi` from the selected Python environment. The current [command documentation](https://github.com/prommis/flowsheet-inspector-lib/blob/main/docs/commands.md) provides this pattern:

```text
ifi flowsheet run --file "<flowsheet.py>" --name <runner-variable> --last-step <step-name> --no-db
```

Use the actual module-level runner variable and stopping step from the generated file. Earlier operations in `main` still execute. Confirm that the requested stopping point was reached. Omit `--last-step` for the full requested run only after checking that an existing `runner.last_step` setting will not stop it early.

`--no-db` disables run-history reporting after module loading. It does not disable reporting actions or prevent import-time and model-specific side effects. Omit it when the requested test includes saving Inspector history. Check `ifi flowsheet run --help` only when command compatibility is uncertain. Use the selected environment's executable path if shell resolution is ambiguous.

The [runner API](https://github.com/prommis/flowsheet-inspector-lib/blob/main/docs/api.md) is another option when the check needs the model in memory. A stopped run may return no value, so inspect `runner.model` when available. Keep Windows checks that use multiprocessing in a real script with a `__main__` guard.

A direct call to a build helper can verify construction without running Inspector's reporting actions. This is useful for an incomplete scaffold, but does not verify Inspector integration. Do not add dummy model equations just to make reporting succeed.

Capture useful output and results from the same run. Avoid rerunning an unchanged solve solely to obtain a summary.

## Inspect the Model and Results

Check the generated code and available model against the user's requirements:

- Requested units and connections are present, with compatible states and property assumptions.
- Operating values, units, indices, and fixed or free variables match the request.
- Scaling is supported and applied after its required objects exist.
- Numerical values come from supplied inputs, documented constants or defaults, or visible calculations. Probe results and example values have not become unexplained constants.
- Costing is attached to the intended units. Optimization decisions, bounds, constraints, and objective match the requested problem.

Use degrees of freedom in context. An unfinished model may need more specifications, while optimization intentionally leaves decisions free. Do not force every stage to zero degrees of freedom by inventing operating values.

For initialization, confirm completion and any required [recycle convergence](recycle-building.md). For a solve, inspect the relevant solver status and termination condition, including which step and attempt produced them. Check that results belong to the current source and model. Distinguish a feasible result from an optimal one when that matters to the request.

A diagram, completed step, zero command exit code, or lack of a raised exception alone does not prove solve success. Missing recorded results leave success unverified until other reliable evidence is available.

## Handle Failures Without Losing Evidence

Identify the first failing operation and retain useful partial state. Separate import, integration, construction, specification, initialization, solver, and Inspector reporting failures. A reporting error can occur after model construction or a solve succeeded.

Correct a confirmed implementation error within the authorized scope, then rerun the affected check and any dependent checks invalidated by the fix. Do not alter physical assumptions, process values, or model choices merely to make a check pass.

If the cause remains uncertain or repeated attempts provide no new evidence, stop and explain the unresolved issue and next useful investigation. Do not turn a build request into an open-ended diagnostic exercise.

## Report What Passed

State the checks performed, the strongest supported outcome, and any remaining limitation. Distinguish static checks, construction, initialization, convergence, and solving. Report Inspector reporting separately if it failed despite useful model results.

A successful later run covers earlier operations it actually executed, not every property of those operations. Keep any unresolved physical or specification concerns visible.
