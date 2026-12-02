<!--
“PrOMMiS” was produced under the DOE Process Optimization and Modeling for Minerals Sustainability
(“PrOMMiS”) initiative, and is copyright (c) 2023-2026 by the software owners: The Regents of the
University of California, through Lawrence Berkeley National Laboratory, et al. All rights reserved.
Please see the files COPYRIGHT.md and LICENSE.md for full copyright and license information.
-->

# Wrapping Reference Guide

Adapt an existing flowsheet for Flowsheet Inspector while preserving its
calculations and execution flow.

## API documentation

Use the Flowsheet Inspector library's API documentation for wrapping:

- [Minimal wrapper](https://github.com/prommis/flowsheet-inspector-lib/blob/main/docs/api.md#minimal-wrapper)
  for the overall structure.
- [Properties](https://github.com/prommis/flowsheet-inspector-lib/blob/main/docs/api.md#properties)
  for connecting the main function, model, and solver results.

Consult other sections as needed. Reuse documentation already checked in
the session. If the installed API differs, resolve the relevant mismatch
before applying the documented pattern.

## Contents

- [API documentation](#api-documentation)
- [Plan and approval](#plan-then-approve)
- [Protect the original file](#protect-the-original-file)
- [Step names and execution order](#step-names-and-execution-order)
- [Preserve execution order](#preserve-execution-order)
- [Apply the wrapper](#apply-the-wrapper)
- [Solver behavior and results](#preserve-solver-behavior-and-capture-results)
- [Choose step boundaries](#choose-step-boundaries)
- [File output](#file-output)
- [Supporting references](#supporting-references)

## Plan Then Approve

Follow the [user workflow](../SKILL.md#user-workflow) for the conversation
sequence, filename and mode choices, and approval points.

## Protect the Original File

Write the wrapper to the agreed new file, leaving the original untouched.

Preserve the existing calculations, execution order, solver settings,
comments, and formatting. Make only the changes needed to connect the
flowsheet to Flowsheet Inspector. Avoid unrelated cleanup or restructuring.

Make any wrapping corrections in the output file.

## Step Names and Execution Order

Choose step names based on what each phase actually does. Prefer the
standard `Steps` constants described in the
[API documentation](https://github.com/prommis/flowsheet-inspector-lib/blob/main/docs/api.md#steps).

The API also accepts custom string names. If a standard name does not
fit, use a descriptive name and check any reporting behavior that
depends on it.

The runner's step list records the steps. It does not execute them.
Preserve execution order in the flowsheet's main function.

## Preserve Execution Order

Follow the original entry point and the functions it calls to understand
how the flowsheet runs. Use the actual call sequence rather than the order
of function definitions.

Place step boundaries around the existing operations, preserving their
order, branches, loops, and solver setup. Keep helper functions unchanged
where possible.

If the intended execution flow cannot be determined from the code,
ask a focused question before wrapping that part.

## Apply the Wrapper

Adapt the documented wrapper pattern to the existing code:

- Create a module-level `FlowsheetRunner` with the relevant steps.
- Assign its `main` property to the function that runs the flowsheet,
  accepting the runner as its first argument.
- Mark phase boundaries with `runner.step_begin(...)`.
- Assign the constructed model to `runner.model` during the first step,
  before that step ends.
- For direct script execution, call `runner.run_flowsheet()` inside the
  `if __name__ == "__main__":` guard.

Existing helper functions can keep their arguments and return values.
The name `runner` is illustrative. Use a name that fits the file.

Starting a step closes the previous one. The final open step closes
automatically. Use an explicit `step_end()` only when code should run
outside a step. See the
[step-boundary documentation](https://github.com/prommis/flowsheet-inspector-lib/blob/main/docs/api.md#step-beginend).

## Preserve Solver Behavior and Capture Results

Keep solver creation, configuration, and solve calls in their original
places. Preserve solver options and arguments rather than forcing a
shared solver or a separate setup step.

Capture available solve results through `runner.solve_result`, as
described in the
[API properties](https://github.com/prommis/flowsheet-inspector-lib/blob/main/docs/api.md#properties).
If a helper hides the result, make the smallest necessary change to
expose it while preserving existing callers. Do not repeat a solve
just to capture its result.

A completed solve call does not necessarily mean the solve succeeded.
Use the solver result when reporting its outcome.

## Choose Step Boundaries

Represent meaningful phases already present in the flowsheet. Do not
add initialization, costing, optimization, or extra solves merely to
match a standard template.

A step may contain several existing function calls. Helpers do not
need their own steps unless they represent a distinct phase worth
inspecting.

Choose names from the work performed, following
[Step Names and Execution Order](#step-names-and-execution-order).
Do not infer a phase's purpose solely from its function name or its
position after another phase.

## File Output

Write to the agreed output path without leaving temporary files in the
workspace. If temporary files are needed, use the system temporary
folder and remove those created for this task when finished.

Report the saved file path, checks performed, and anything not verified.
When giving run instructions, use the selected Python environment rather
than inferring an environment name from the flowsheet's imports.

## Supporting References

- [Before-and-after example](examples.md): consult when a concrete wrapping
  example would clarify how to adapt the source.
- [Quality checklist](quality-checklist.md): use to check the completed
  wrapper against the original and verify the relevant API connections.
- [Command documentation](https://github.com/prommis/flowsheet-inspector-lib/blob/main/docs/commands.md):
  consult when command-line discovery or execution is needed.
