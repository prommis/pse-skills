# Check a Requested Value Change

Read the relevant section when the target, units, assignment, or allowed range needs clarification. Reuse evidence already established for the same file and model version.

## Find the Effective Input

Identify the model object, unit or stream, and relevant time, phase, or component index. Search the supplied file for that object and its assignments, then follow a called helper or configuration source only when needed.

Do not assume that values are set in a function with a particular name or an old runner decorator. The same variable may be fixed for initialization, changed for simulation, and unfixed for optimization. Identify which stage the user means and whether a later assignment overrides the proposed edit.

If several targets remain plausible, ask a focused question using their process names and current settings. Do not replace every matching number or every assignment to the same variable.

## Preserve What the Assignment Means

A Pyomo `.fix(value)` sets a variable's value and marks it fixed. Setting a variable's value alone does not fix it. Distinguish an operating input from an initial guess, a bound, a parameter, and a calculated result.

For an existing fixed input, preserve the fixed status and edit the source that supplies its value. Do not add or remove `.fix()` or `.unfix()` just to satisfy a numerical request. If the requested target is currently calculated or free, explain that assigning a fixed input changes the model specification and clarify the intended change.

If a `.fix()` argument comes from a named input, dictionary, function argument, or formula, inspect its uses. Change a shared input only when the resulting scope matches the request. Preserve a formula when the user asks to change one of its inputs. Do not replace a calculation with a frozen number without clear intent.

## Verify Units

Check explicit units in the expression, the variable or parameter declaration, and the selected property model's documented units. A bare number can use units declared on its target. A variable name alone is not reliable evidence of units.

For an already available model, Pyomo's unit inspection can help. Do not import or execute an entire flowsheet merely to inspect one unit when source or documentation answers the question.

Convert the requested quantity into compatible model units and preserve an appropriate unit expression. Do not strip existing units or apply a conversion twice. Distinguish absolute temperatures from temperature differences. Pyomo documents special handling for offset temperature conversions.

Ask when the requested units or model basis remain unclear. An explicit, compatible request does not need a separate units-confirmation round. State the interpreted quantity alongside the proposed change.

See [Pyomo units](https://pyomo.readthedocs.io/en/stable/explanation/modeling/units.html) for inspection and conversion details. Read the relevant portion only when needed.

## Check Bounds and Related Specifications

Use actual variable bounds, domain restrictions, and documented model validity limits. Explain a specific conflict before applying an incompatible value. Do not silently clamp it, widen bounds, or change the model to accept it.

A large relative change may warrant a closer look, but a fixed tenfold threshold is not a validity test. Negative values can represent a signed quantity or temperature difference. Ratios, percentages, and fractions need their actual definitions, not rules inferred from their names.

For composition or split changes, check whether the affected entries must sum to a specified total. If the requested edit requires changing other independent inputs, explain the dependency and obtain the missing choice. Do not silently redistribute values or normalize the composition.

## Verify the Edit

Review the diff and parse the updated Python file. Confirm the intended target, index, quantity, and unit representation, and check nearby dependent assignments that could undo the change. For multiple requested edits, review them together and identify any unresolved item separately.

Static checks do not establish model feasibility or solver success. Do not initialize or solve merely to verify a source edit unless execution is requested or already authorized. If execution is needed, imports and runs may write files or Inspector history.

Report the old and new quantity in readable units, the file changed, checks performed, and whether the model was run. Keep unrelated model logic and settings intact.

## API Reference

[Pyomo VarData](https://pyomo.readthedocs.io/en/stable/api/pyomo.core.base.var.VarData.html) documents fixed status, values, units, bounds, and indices. Use documentation compatible with the installed version when an API detail affects the edit.
