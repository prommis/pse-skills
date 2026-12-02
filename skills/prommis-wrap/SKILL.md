---
name: prommis-wrap
description: "Wraps existing PrOMMiS/IDAES flowsheets for the Flowsheet Inspector VS Code extension. Use when the user asks to wrap a flowsheet or add missing FlowsheetRunner integration. Not for requests solely to run an already wrapped flowsheet, change parameter values, fix imports, or diagnose solver failures."
metadata:
  author: Tanushree Subramanian
license: LICENSE.md
---

<!--
“PrOMMiS” was produced under the DOE Process Optimization and Modeling for Minerals Sustainability
(“PrOMMiS”) initiative, and is copyright (c) 2023-2026 by the software owners: The Regents of the
University of California, through Lawrence Berkeley National Laboratory, et al. All rights reserved.
Please see the files COPYRIGHT.md and LICENSE.md for full copyright and license information.
-->

# PrOMMiS Flowsheet Wrapping

Add Flowsheet Inspector integration to an existing flowsheet while
preserving its model behavior.

## Preserve the Source

- Write to the agreed new file, leaving the original untouched.
- Preserve calculations, execution order, solver settings, applicable
  comments, and existing formatting apart from necessary wrapper changes.
- Keep changes focused on wrapping. Avoid unrelated cleanup or restructuring.
- Do not leave temporary files in the workspace.

## API Documentation

Before editing, consult the relevant sections of the library's API
documentation for the supported wrapping approach:

- [Minimal wrapper](https://github.com/prommis/flowsheet-inspector-lib/blob/main/docs/api.md#minimal-wrapper)
  for the overall structure.
- [Properties](https://github.com/prommis/flowsheet-inspector-lib/blob/main/docs/api.md#properties)
  for connecting the main function, model, and solver results.
- [Step boundaries](https://github.com/prommis/flowsheet-inspector-lib/blob/main/docs/api.md#step-beginend)
  when deciding where steps begin and end.

Read the flowsheet before looking up documentation. Consult references
at the stage where they are needed, or earlier if an uncertainty affects
the plan. Reuse documentation already checked in the session and expand
research only for a relevant uncertainty or API mismatch.
The runner's step list records phases. Actual function calls determine
execution order.

## User Workflow

Follow the stages below in order. Keep explanations brief and clearly
identify the current stage and next action. Ask only the current stage's
question and wait where indicated. Reuse answers and approvals already
provided, and follow explicit user instructions if they change the workflow.

### Multiple Flowsheets

Apply the same stages to the batch:

- Read each requested file and present a brief wrapping plan for each.
- Suggest all output filenames together using the naming rule below, then
  wait for confirmation.
- Explain both wrapping modes and ask once which to use for the batch,
  then wait for the choice.
- Wrap and verify each file individually, reporting results per file.

A batch request alone does not approve suggested filenames or one-shot mode.

## 1. Understand the Flowsheet

Use the supplied file or path directly. If only a filename is given,
search for it within the current workspace. Read a unique match immediately.
For multiple matches, ask which file to use. If none is found, ask for its
location rather than searching unrelated folders.

Begin reading without asking permission to start. Follow the file's entry
point to identify model creation, execution flow, and solver calls.
Determine whether wrapping is missing, partial, or already complete.
Do not add a second wrapper when the requested integration is complete.

Check the environment only when execution is requested or a compatibility
question affects wrapping. Use the selected Python environment rather than
inferring one from its name or the file's imports.

## 2. Explain the Flowsheet and Wrapping Plan

Briefly explain what the flowsheet does in plain language. Clearly
separate that overview from the proposed wrapping steps and meaningful
changes, presented as numbered points. Continue to the filename question
without a separate approval pause.

## 3. Choose the Output Filename

Suggest `wrapped_<original filename>`, preserving the file extension.
Ask whether to use it or another name, then wait for the answer.

## 4. Choose the Wrapping Mode

Ask which mode the user prefers and briefly explain both:

- One shot: complete the wrapper, check it, and summarize the changes.
- Step by step: explain each proposed change and wait for approval before
  applying it.

Wait for the choice before writing. In step-by-step mode, confirm each
meaningful portion before applying it.

## 5. Apply the Wrapper

Use the relevant sections of the [wrapping guide](references/wrapping-guide.md)
for step selection, runner connections, model assignment, and solver-result
capture. Adapt the documented API to the existing code and preserve the
original execution flow.

Write to the agreed output file using the selected mode. Consult the
[before-and-after example](references/examples.md) when a concrete example
would help. Its model, solver, names, and step sequence are illustrative.

## 6. Verify and Deliver

Use the [quality checklist](references/quality-checklist.md) to check the
written wrapper's source preservation, runner connections, and syntax.
Perform runtime verification when relevant and authorized, using the
selected environment. Reuse completed checks on unchanged code and expand
verification when a failure or unresolved concern warrants it.

Report the output path, checks completed, failures, and anything not run.
Include the environment used if execution occurred. Distinguish successful
wrapping from a successful model solve. Keep updates and results concise,
with enough detail for the user to understand important changes or blockers.
