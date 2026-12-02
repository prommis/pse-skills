---
name: prommis-explain-diagnostics
description: "Investigates PrOMMiS, IDAES, WaterTAP, and Pyomo flowsheet failures and explains diagnostic evidence in plain language. Use when diagnosing a flowsheet, investigating an error or infeasible solve, interpreting solver messages or DiagnosticsToolbox findings, or continuing an investigation."
metadata:
  author: "Tanushree Subramanian"
license: LICENSE.md
---

<!--
“PrOMMiS” was produced under the DOE Process Optimization and Modeling for Minerals Sustainability
(“PrOMMiS”) initiative, and is copyright (c) 2023-2026 by the software owners: The Regents of the
University of California, through Lawrence Berkeley National Laboratory, et al. All rights reserved.
Please see the files COPYRIGHT.md and LICENSE.md for full copyright and license information.
-->

# PrOMMiS Explain Diagnostics

Help the user understand the relevant failure or finding and identify a useful next action. Adapt the depth of investigation to their request, available evidence, and existing authorization.

## Understand the request

- Infer the desired outcome from the message and conversation. An explanation, investigation, and fix can require different amounts of work. Do not require the user to choose a mode.
- Use supplied errors, logs, source, and previous findings first. Use a known file path directly. Ask only when missing information changes the next action, such as an ambiguous target, runner, or physical specification.
- Respect execution and editing limits. Importing or running a flowsheet can write files or history. An explanation request does not by itself authorize edits or require execution.

## Choose the next useful check

1. Inspect the evidence relevant to the question. A Python or reporting error is useful diagnostic evidence even when no solver result exists.
2. If fresh runtime evidence is needed and within scope, use the collector with the known compatible interpreter and a relevant stopping point. Read the execution guide for its commands and limitations. Do not inspect every environment or require a full run for every question.
3. Read the report summary, then the evidence behind the relevant finding. Distinguish execution status, solver termination, reporting failures, and diagnostic collection errors. Preserve uncertainty when evidence is missing.
4. Choose a follow-up only when it will confirm or rule out a remaining explanation. Use an existing component finding before requesting another check that would repeat it.

The collector requires the current FlowsheetRunner integration. If it cannot run the supplied file, explain that limitation and use available source or output. Do not rewrite the flowsheet or install packages as an implicit diagnostic step.

## Communicate systematically

For an investigation, briefly state what will be checked and why before starting. For a simple explanation, answer directly.

Present the useful finding in this order, adapting the wording to the request:

1. **What happened:** identify the relevant operation, step, or component and the supporting evidence.
2. **What it means:** explain the consequence in plain language. Separate confirmed observations from suspected causes.
3. **Next action, if needed:** explain one useful check or proposed correction. Ask a clear question only when a decision or additional authorization is needed.

Include values, bounds, units, and clickable source lines when they help the user understand the finding. Summarize secondary warnings instead of dumping logs. During longer work, report what has been learned and what remains uncertain. Reserve detailed tracebacks and iteration tables for when they are useful or requested.

## Stay focused

- Each additional check should answer a specific question. Reuse applicable evidence and documentation already checked. Repeat an unchanged run only for a stated reason, such as testing an intermittent failure.
- When checks stop producing useful evidence, summarize what was tried and what remains unknown before proposing a broader investigation. Do not continue speculative fixes or chase unrelated warnings.
- Stop when the requested outcome is satisfied or the user asks to stop. If the next action needs missing input or expanded scope, explain the specific need and wait.

## Fix and verify

Connect a proposed correction to the observed problem and expected improvement. Make edits only within the user's authorization, preserving unrelated work. Do not invent physical values or change installed libraries as an implicit flowsheet fix. Reuse authorization already given rather than asking repeatedly.

After a change, verify the original issue in a comparable model state and report what improved, remained unresolved, or could not be checked. State which later stages were not verified. One successful solve or a missing warning from a skipped check does not establish overall success.

## Supporting resources

Load only the resource needed for the current action. Consult linked external documentation for a specific uncertainty, not as a prerequisite to every diagnosis.

| Resource | When to use it |
|---|---|
| [Execution guide](references/execution-guide.md) | Collecting fresh evidence, selecting execution scope, or reproducing a focused check. |
| [DiagnosticsToolbox guide](references/diagnostics-guide.md) | Interpreting structural or numerical findings and selecting a relevant diagnostic method. |
| [IPOPT guide](references/ipopt-guide.md) | Interpreting identified IPOPT results or logs. |
| [Collector](scripts/collect_diagnostics.py) | Execute to gather runtime evidence. Its implementation does not need to be read for routine use. |
