---
name: prommis-build-flowsheet
description: "Creates and extends PrOMMiS, IDAES, and WaterTAP flowsheets from process descriptions, with Flowsheet Inspector integration. Supports progressive additions, guided stages, and end-to-end builds. Use for creating or expanding a process model, not solely wrapping an existing file, changing a value, finding an import, or explaining a failure."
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

# Build a Flowsheet from a Process Description

Build the requested process and connect it to Flowsheet Inspector. For a new file, use the bundled wrapped template. For an extension, preserve the existing file and add only the requested changes.

Resolve resources relative to this `SKILL.md`. Reuse the project's confirmed Python interpreter. Do not assume local paths or environment names.

## Scope Discipline

The user's requirements determine equipment, connections, property assumptions, operating values, and requested outcomes. A filename or broad process label does not authorize extra equipment or stages.

Building equipment does not by itself request initialization, solving, costing, or optimization. Add these when requested or when they are a verified prerequisite for an explicitly requested operation. Explain any prerequisite that expands the visible work.

Preserve supplied values, units, target objects, model choices, and execution requirements. Explain incompatibilities before substituting a different physical model or changing a requirement. Do not invent missing scientific data to make the model run.

## Start with a Clear Plan

Before editing:

1. Read the supplied flowsheet when extending one. Use its known path directly, searching only if its location is unresolved.
2. Briefly explain the requested process and what already exists.
3. Give a concrete plan naming the requested units, connections, and operations to add or change. Identify material missing inputs. Avoid committing to model classes or APIs that have not been verified.
4. Establish the build mode and target file. Reuse choices already supplied or agreed. Ask any missing mode, filename, and destination questions together, then wait for the answer.

Accept clear natural-language choices such as "add one section at a time," "pause after each stage," or "do it all." If the mode is unclear, offer these short explanations:

| Mode | How it works |
|---|---|
| Progressive Build | Adds and checks only what each prompt requests, then waits for the next addition. |
| Guided Build | Divides the complete requested process into stages and pauses after each stage for review. |
| End-to-End Build | Completes the agreed scope without routine stage-approval pauses. |

If the answer remains ambiguous, ask one focused follow-up. Do not silently choose a mode. Confirm the selected mode briefly before building. One-shot execution removes routine stage pauses, not the initial plan or necessary modeling questions.

If a progressive request only establishes the mode or filename, record those choices and wait for model content before environment discovery or file creation.

## Select the Working File

For a new flowsheet, suggest a descriptive snake-case `.py` filename and establish its destination. Keep generated models outside the installed skill directory.

Check whether the target exists before creating it. If the user has not already specified how to handle an existing target, ask whether to extend it or use another name. Preserve unrelated content. Do not replace it just to start from the template.

When a new target and the first modeling request are established, use:

```text
<selected-python> <skill-directory>/scripts/create_flowsheet.py "<target.py>"
```

This copies [the template](assets/flowsheet_template.py), which starts with a build step and Inspector connections. Extend that file directly without invoking a separate wrapping workflow.

## Build and Check the Requested Work

1. Use [model discovery](references/model-discovery.md) for new or uncertain model details. Reuse compatible properties, imports, and environment evidence.
2. Implement the agreed units, connections, and specifications in dependency order. Add execution phases only where the requested work needs them.
3. Read additional guidance only when applicable:

| Reference | When to read it |
|---|---|
| [Recycle building](references/recycle-building.md) | Adding, removing, or changing a directed loop or its initialization |
| [Inspector integration](references/inspector-integration.md) | Changing runner connections, execution phases, or solver-result capture |
| [Validation](references/validation.md) | Choosing and interpreting checks for the current change |

4. Verify the affected behavior. Reuse unchanged evidence and combine runtime checks when one run covers the requested scope. Keep execution within the user's instructions.
5. Report the implemented changes and actual verification result, then follow the selected mode's stopping point.

Preserve existing work on follow-up requests. Do not copy the template again or rediscover unchanged details. Remember the mode and target unless the user changes them.

Batch independent checks when practical. Read only relevant source sections and stop discovery once the implementation has adequate evidence. Recheck when changed code, dependencies, or unresolved questions require it. Keep temporary probes outside the project and remove them when finished, while preserving requested reports and artifacts.

### Official Example Approval Checkpoint

Example discovery is optional. Use installed public APIs and official model documentation as the primary implementation evidence.

Consider an example only when the principal operation and model family are known, along with a relevant property basis, configuration, connection, or modeling objective. In Progressive Build, that operation must be requested in the current increment. A preparatory feed or property-package addition does not authorize searching for a future process.

If needed, make one focused pass over maintained examples installed with the selected package. Use names, metadata, and descriptions to identify a compatible candidate. Do not read executable bodies before approval or broaden the search to unrelated repositories or hidden solutions. If no clear candidate is found, continue without one.

Before inspecting an implementation, identify the example and provider, explain what relevant detail it could clarify, and ask permission to use it as supporting evidence. Wait for the answer. This checkpoint also applies in End-to-End Build. An explicit request to use or reproduce a named example already provides that permission.

After approval, read only the relevant portions and check compatibility with the selected models and installed APIs. Use the example to verify interfaces, configurations, scaling, initialization, solver behavior, or dependencies. Do not copy its whole flowsheet or build helpers, or inherit unrelated topology, numerical assumptions, costing, or optimization. Explicit reproduction requests follow the user's requested source and scope.

Reuse an approved example while it remains applicable. Search again only when a material model, topology, or purpose change makes it unsuitable. Request permission for a different example. A declined or incompatible example is not a blocker when public APIs and documentation provide enough evidence.

## Communicate and Continue

Use short, ordered explanations in plain language. Explain what was built, why a material choice matters, and what the checks show. Describe the actual model work rather than routine tool calls or searches. Explain an execution problem when it affects progress or the result.

- **Progressive:** summarize only the current increment and wait for the next request. Do not suggest or add unrequested downstream work in the completion report.
- **Guided:** summarize the completed stage and its checks, describe the next stage from the agreed scope, then wait for approval.
- **End-to-End:** continue through the agreed scope. Pause for unresolved material decisions, required authorization, or the example checkpoint, not routine implementation choices.

A useful guided update is: "Added the requested mixer and connected both feeds. Construction checks passed. Next is the heater connection. Continue?" Use this pattern only when that work was requested and those checks actually passed.

If verification fails, preserve partial work and follow the focused failure guidance in [Validation](references/validation.md#handle-failures-without-losing-evidence). Do not change the science or begin an open-ended debugging exercise to claim completion.

## Completion

Report the output file, the requested work completed, checks performed, and any material assumption or remaining limitation. Distinguish code written, model constructed, initialization completed, and solve succeeded. Report Inspector failures separately when useful model evidence exists.

Do not call an incomplete process finished or a model solved without supporting evidence. Mention unperformed later stages only when they were part of the user's requested scope.
