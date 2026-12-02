<!--
“PrOMMiS” was produced under the DOE Process Optimization and Modeling for Minerals Sustainability
(“PrOMMiS”) initiative, and is copyright (c) 2023-2026 by the software owners: The Regents of the
University of California, through Lawrence Berkeley National Laboratory, et al. All rights reserved.
Please see the files COPYRIGHT.md and LICENSE.md for full copyright and license information.
-->

# Execution and evidence guide

Use this guide when fresh runtime evidence is needed. Explanation-only requests may be answered from supplied output and relevant source without running the collector.

## Choose the run

- Use the supplied file directly when its location is known. Resolve ambiguity only when it affects the target or runner.
- Reuse the known compatible interpreter. Investigate the environment only when imports or execution reveal a compatibility problem.
- Choose execution that answers the current question. A build or initialization problem may need only an early stopping point. A solve investigation needs the preceding setup and the relevant solve.
- Give each additional check a purpose. Reuse applicable evidence and reassess when repeated checks stop narrowing the cause.

Importing and executing a flowsheet runs Python code and may write files. This is not a read-only operation. Stay within the user's execution and editing instructions.

## Run the collector

Use a fresh process with the selected interpreter. Substitute actual paths in this command template:

```text
<python> "<skill>/scripts/collect_diagnostics.py" "<flowsheet>" --output "<report>.json" --quiet
```

The collector imports the module, selects a runner, and calls `runner.run_flowsheet()`. The flowsheet's `main` function determines execution order. `runner.steps` describes the steps, it does not execute them. Keep the report outside the flowsheet source files and read its `summary` first, then the relevant evidence sections.

| Option | When to use it |
|---|---|
| `--runner <name>` | Select a module-level runner variable when the file contains several runners. Without a unique selection, collection stops before execution. |
| `--last-step <step>` | Stop after a declared step, including its reporting actions. Earlier steps still execute. If omitted, an existing `runner.last_step` setting is respected. |
| `--skip-run` | Discover runners without calling their main function. Import-time code still executes. This does not produce a fresh diagnostic run. |
| `--numerical auto` | Default. Attempt the full numerical report when structural warnings are zero, solve results were recorded, and variables in active constraint bodies have values. Otherwise collect focused missing-value and bounds checks. |
| `--numerical yes` | Explicitly attempt the full numerical report on the retained model when the investigation justifies it. It can fail or produce findings that reflect unfinished state. |
| `--numerical no` | Skip numerical and focused state checks when structural evidence is sufficient. |
| `--follow-up <method>` | Request one exact method suggested by the standard reports from this invocation. The method must be callable without required arguments. |
| `--write-history` | Preserve the runner's configured database reporting when saving this diagnostic run is wanted. It does not enable a database that the flowsheet disabled. |
| `--probe-solver` | Check the IDAES default solver when availability or version details matter. This does not establish which solver the flowsheet actually uses. |

By default, the collector disables the selected runner's database reporting after import. Import-time database creation or other file writes may already have occurred. Reporting actions remain enabled, so reporting failures are still observable.

## Read the evidence

The JSON separates execution, solver results, and diagnostic collection:

| Field | What to inspect |
|---|---|
| `summary` | Execution status, model availability, completed steps, failures, and collection errors. |
| `phases` | Import, configuration, execution, state-read, and diagnostic records, including captured output and exceptions. |
| `runner.evidence` | Observed steps, failures, and per-step result-collection errors. |
| `runner.report` | Inspector action reports and captured solver output, when final reporting succeeded. |
| `solver_result.by_step` | Recorded solve attempts grouped by step and visit. Read each relevant attempt's status and termination. |
| `solver_result.retained_results` | Results still available after execution, including when reporting failed. They may duplicate the last recorded step and lack a confirmed step identity. |
| `diagnostics` | Structural, numerical, and follow-up results with the model's evidence scope. |

Interpret `runner.execution_status` separately from solver termination:

- `completed`: execution and final reporting completed. This does not establish that a solver found an optimal solution.
- `stopped_at_requested_step`: execution reached the selected stopping point. Later stages were not verified.
- `failed`: an execution exception was observed. An available model and earlier solve results may still be useful.
- `requested_step_not_reached` or `unknown`: completion of the requested scope is not established.

The failure category identifies an observed boundary, not a proven root cause. Reporting can fail while closing a build, initialization, or solve step. Use the exception and relevant source to distinguish that from failure of the model operation itself. Custom steps or incomplete evidence may remain unclassified.

A missing recorded solver result does not prove no solve occurred. Partial-model warnings can reflect unfinished setup or temporary initialization settings. Do not call them the cause without supporting evidence. Diagnostic errors also do not erase valid evidence from other phases.

A nonzero collector exit can accompany a usable JSON report. Read it before deciding collection produced nothing. A zero exit means the collector completed its collection or discovery path, not that every solve or diagnostic succeeded.

## Follow up and verify

If current evidence already answers the question, do not rerun merely to obtain another report. Otherwise identify what the next check will confirm or rule out.

For a focused method, repeat the collector command with `--follow-up <method>` and the same runner and stopping point. Each invocation rebuilds the model state. It does not resume the previous in-memory model. Read `diagnostics.follow_up` to confirm whether the method ran, was unavailable, or was not suggested. Do not silently substitute a similar method.

After an approved change, reproduce the relevant scope and compare the original failure or component finding, solver termination, and applicable diagnostics. Report whether the issue is resolved, improved, unchanged, worsened, or not comparable. State which later stages remain unverified. Expand to a full run when needed to answer the user's requested outcome.

Retain evidence needed for the current comparison. Remove collector-created temporary reports when they are no longer needed, but preserve reports the user asked to keep.

## API references

Consult these for a specific API or compatibility question, rather than rereading them for every run:

- [Flowsheet Inspector API](https://github.com/prommis/flowsheet-inspector-lib/blob/main/docs/api.md): runner properties, execution, step boundaries, and reporting.
- [Flowsheet Inspector commands](https://github.com/prommis/flowsheet-inspector-lib/blob/main/docs/commands.md): direct CLI usage when needed. The collector options above belong to this skill's script.
