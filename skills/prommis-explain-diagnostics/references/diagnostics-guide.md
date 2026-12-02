<!--
“PrOMMiS” was produced under the DOE Process Optimization and Modeling for Minerals Sustainability
(“PrOMMiS”) initiative, and is copyright (c) 2023-2026 by the software owners: The Regents of the
University of California, through Lawrence Berkeley National Laboratory, et al. All rights reserved.
Please see the files COPYRIGHT.md and LICENSE.md for full copyright and license information.
-->

# DiagnosticsToolbox guide

Use this guide to interpret DiagnosticsToolbox findings and choose a relevant check. Read the section needed for the current finding. Preserve exact component names, warning text, values, units, bounds, and reported tolerances.

## Match the check to the model state

- Structural checks examine equations, variables, and units without requiring a solved model. Start with `report_structural_issues()` when investigating model structure, and reconsider structure after a model change.
- IDAES recommends resolving structural issues before numerical analysis. `report_numerical_issues()` needs at least a partial solution and usable variable values. Completion of the Python run alone does not establish those conditions.
- A retained model after failure is not necessarily a partial solution. Missing values, unfinished specifications, and temporary initialization fixes can affect its findings.
- Focused missing-value and bounds checks can describe the available state when a full numerical report is unsuitable. They do not prove the model is feasible or fully initialized.
- Read the collector's `diagnostics.evidence_scope`, report statuses, and actual output. A skipped or failed report does not mean there are no issues. A reporting exception does not, by itself, justify changing model equations.

The collector chooses automatic checks from the available evidence. Use its existing output before requesting another run. Diagnose a failure in the diagnostic tool separately from the model findings it managed to produce.

## Interpret common findings

These are explanations and possible checks, not a list to run in full. Method availability and suggestions depend on the installed IDAES version.

| Finding | Plain meaning | Relevant next check |
|---|---|---|
| Nonzero degrees of freedom | The counts of unfixed variables and active equality constraints do not balance. Whether this is expected depends on the model stage. | Check the intended specifications and optimization decisions before changing `.fix()` calls. |
| Structural singularity | The variable-equation connections contain an under-defined or over-defined part. The report alone does not prove that equations contradict each other. | Inspect the reported sets using `display_underconstrained_set()` or `display_overconstrained_set()` when suggested. |
| Inconsistent units | An expression combines incompatible units. | Use `display_components_with_inconsistent_units()` when suggested, then inspect the expression and conversions. |
| Missing values | A variable has no assigned value. This can be expected during construction but may prevent later evaluation. | Read `display_variables_with_none_value_in_activated_constraints()` output and check where the value should be supplied. |
| Variables at or outside bounds | Current values touch or exceed their limits under the report's tolerance. | Read `display_variables_at_or_outside_bounds()` output. Distinguish a fixed value outside its bounds from a free variable at a valid bound. |
| Variables near bounds | Values are close to limits that may be intentional. | Use `display_variables_near_bounds()` when relevant. Check whether the bound is intended before proposing a change. |
| Potential evaluation errors | Allowed values may lead to invalid calculations, such as division by zero. This is not proof that the current evaluation failed. | Use `display_potential_evaluation_errors()` when suggested and inspect the implicated expression and values. |
| Large residuals | Current variable values do not satisfy some equations closely enough. | Use `display_constraints_with_large_residuals()` when suggested. Check the state and related findings before treating the residual as the cause. |
| Extreme values or scaling issues | Value magnitudes or equation sensitivities may make the numerical problem difficult. | Use the report's suggested value or Jacobian check. Judge magnitudes in context and avoid universal scaling factors. |
| Near-parallel constraints | Two equations behave similarly near the current state. | Use `display_near_parallel_constraints()` when suggested. Confirm redundancy before deactivating an equation. |

## Degrees of freedom and optimization

For a square simulation model, positive degrees of freedom can indicate missing specifications and negative degrees of freedom can indicate excess specifications. Counts alone do not identify which specification is wrong or establish that the model is well posed.

An optimization model may deliberately leave decision variables free. Do not fix them simply to remove a degrees-of-freedom warning. Confirm the intended stage and, when needed, examine the underlying square simulation with meaningful specifications. Any model change must preserve the intended problem.

## Choose the next useful check

- Prioritize evidence connected to the user's question and the operation that failed. Structural or unit problems usually deserve attention before interpreting downstream numerical symptoms.
- A current component finding, such as an invalid fixed value involved in the failure, can be more useful than a broad warning from unfinished state. Verify the connection rather than treating a warning order as proof of cause.
- If the report already identifies the component and relevant value, inspect its source specification instead of repeating a diagnostic merely to obtain the same finding.
- Otherwise, choose the report-suggested method most likely to distinguish the remaining explanations. Explain what it would establish.
- The collector's `--follow-up` accepts an exact suggested method callable without required arguments. If it cannot perform the needed check, state the limitation rather than substituting a similar name or claiming the check ran.

Use installed method documentation when a signature or meaning is uncertain. Reuse a method already verified for the same environment instead of inspecting it again on every follow-up.

## Explain findings without overstating them

Lead with the main relevant finding and summarize secondary warnings. Include the component, current value, allowed range, and source location when they help explain the issue.

Distinguish warnings that need investigation from cautions that may describe intentional behavior. Do not dismiss a caution that is relevant to the failure, or expand the task to investigate every caution automatically.

For an invalid fixed value, show the value and bounds and inspect the source specification. Do not invent a replacement physical value or loosen bounds just to suppress a warning. Ask for missing physical intent when it affects the correction.

Separate confirmed observations from suspected causes. After an approved correction, compare the original finding in a comparable model state. A missing warning from a skipped report or an earlier stopping point is not evidence that the issue was fixed.

## Sources

Consult these for a specific question rather than loading them before every explanation:

- [IDAES model diagnostics workflow](https://idaes-pse.readthedocs.io/en/stable/explanations/model_diagnostics/index.html): structural checks, partial solutions, and the square-model foundation for optimization.
- [DiagnosticsToolbox API](https://idaes-pse.readthedocs.io/en/stable/reference_guides/core/util/diagnostics/diagnostics_toolbox.html): method meanings and prerequisites. Use the installed version when its interface differs.
