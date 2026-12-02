---
name: prommis-change-value
description: "Changes existing operating inputs in PrOMMiS and IDAES flowsheets from plain-language requests. Locates the effective assignment, checks units and scope, and verifies the edit. Use for targeted value changes, not building a process, adding Inspector integration, or diagnosing a failure."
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

# Change a Flowsheet Input

Make the requested value change in a wrapped or unwrapped flowsheet. Preserve unrelated code, model choices, and fixed or free variable status.

Resolve supporting files relative to this `SKILL.md`. This workflow does not depend on a particular runner version, solver, or function name.

## 1. Locate the Requested Input

Use the supplied file directly. Search only when its location is unresolved. Read the relevant assignments and identify the unit or stream, variable, index, current setting, and requested quantity.

Follow the value to its effective source. It may be a literal `.fix()` argument or an input used by that call. Check relevant later assignments and execution stages rather than assuming all inputs live in `set_operating_conditions`.

Ask a focused question if the target, stage, or new value is ambiguous. If no editable input matches, explain what was found instead of adding a new fixed variable or changing model equations.

## 2. Check and Present the Change

Read only the applicable sections of [value-checks.md](references/value-checks.md):

| Question | Section |
|---|---|
| Which assignment actually controls the input? | [Find the Effective Input](references/value-checks.md#find-the-effective-input) |
| Is this a fixed input, guess, or calculation? | [Preserve What the Assignment Means](references/value-checks.md#preserve-what-the-assignment-means) |
| Are units known and compatible? | [Verify Units](references/value-checks.md#verify-units) |
| Does the value conflict with limits or related inputs? | [Check Bounds and Related Specifications](references/value-checks.md#check-bounds-and-related-specifications) |

Show the file and location, a short before-and-after snippet, and the interpreted quantity in readable units. Explain any required conversion or concrete conflict. Do not infer units or physical validity from variable names alone.

Combine unresolved questions instead of requiring separate units and edit approvals. If the user has clearly authorized the exact change and no material uncertainty remains, present the change and apply it. If they asked for a proposal or approval before editing, wait. Honor authorization already given without asking again.

For multiple requested changes, present one grouped plan. Identify unresolved items separately and do not claim they were applied. Check dependencies before treating edits as independent.

## 3. Apply the Targeted Edit

Edit the effective input source within the authorized scope. Preserve its units and expression meaning, and avoid changing shared inputs when that would affect unrequested equipment or stages.

Do not silently fix a free variable, remove a fix, alter bounds, redistribute composition, or replace a formula with a constant. Clarify a change that would alter the model specification rather than just its input value.

Use the existing file style. Avoid unrelated formatting, import, wrapper, or solver changes. If the requested value is already set, report that without rewriting the file.

## 4. Verify and Summarize

Follow [Verify the Edit](references/value-checks.md#verify-the-edit). Review the diff, parse the updated Python, and confirm the intended assignment and quantity. Reuse known API and unit evidence rather than restarting environment discovery.

Do not initialize or solve unless execution was requested or already authorized. If it was, distinguish the source edit from the outcome of that run. A valid edit does not prove feasibility or convergence.

Finish with the file changed, old and new quantities, checks performed, and whether the model was run. Show only relevant code. Explain a blocker or limitation plainly, without narrating routine searches or requiring scripted stage announcements.
