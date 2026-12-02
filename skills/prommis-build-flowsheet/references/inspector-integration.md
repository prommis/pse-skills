# Inspector Integration

Read the relevant section when changing runner connections, execution phases, or solve reporting. Reuse guidance already checked unless the API or affected code changes.

Continue editing the same generated flowsheet. Its template already includes the runner connections, so a separate wrapping workflow or output copy is unnecessary.

## API Reference

Use the [current API documentation](https://github.com/prommis/flowsheet-inspector-lib/blob/main/docs/api.md) for API details. Start with the linked section needed for the change. Check the selected environment's installed API if version differences affect implementation. Do not reread the full manual for each increment.

## Connect the Model

The [minimal wrapper](https://github.com/prommis/flowsheet-inspector-lib/blob/main/docs/api.md#minimal-wrapper) shows the basic pattern already used by the [template](../assets/flowsheet_template.py):

- Create a module-level `FlowsheetRunner` with the phases used by this flowsheet.
- Perform the work in `main(runner)` and assign that function to `runner.main` before execution.
- Assign the constructed model to `runner.model` during the first step, before that step ends. Inspector uses this model for reports.
- Call `runner.run_flowsheet()` inside the script's `__main__` guard. It returns the result of `main`.

Use `flowsheet_block` when the model's flowsheet block has a name other than the default `fs`.

## Choose Steps and Order

Add `runner.step_begin(name)` before a meaningful phase that should appear in Inspector. Keep functions that organize work within that phase as ordinary helpers. A separate step does not make a phase independent of earlier model construction or setup.

Prefer standard [Steps constants](https://github.com/prommis/flowsheet-inspector-lib/blob/main/docs/api.md#steps) where they fit. Descriptive custom string names are also supported. Keep `runner.steps` consistent with the phases used in the code.

Execution follows calls in `main` and its helpers. The `runner.steps` list records phases but does not execute or reorder them. Derive the actual order from the requested process and model dependencies. For example, apply required scaling after the relevant objects exist and before the initialization or solve that needs it.

A new `step_begin()` closes the previous step. The runner closes the final open step when execution finishes. Use explicit `step_end()` only when subsequent work belongs outside any step. Use `runner.last_step` when execution should stop after a selected phase. See [step boundaries](https://github.com/prommis/flowsheet-inspector-lib/blob/main/docs/api.md#step-beginend).

## Preserve Solver Behavior and Results

Keep the required solver type, options, solve arguments, and initialization behavior. Pass the model and solver between helpers as ordinary Python objects. Configure a solver before the solve that uses it.

Assign each available solver return value to `runner.solve_result` immediately after its solve, while the correct step is open. The runner can collect multiple results within one step. Do not add extra solves just to obtain a result from an initializer that does not expose one.

A finished step does not prove a successful solve. Check the actual solver status and termination condition before reporting success. See [runner properties](https://github.com/prommis/flowsheet-inspector-lib/blob/main/docs/api.md#properties).

## Check the Integration

After changing integration code, run:

```text
<selected-python> <skill-directory>/scripts/check_wrapper.py <flowsheet.py>
```

This static checker covers the generated single-runner pattern, including registration, model assignment, step names, and the script entry point. It reads the file without importing or executing it.

- Exit 0 means the supported static checks passed.
- Exit 1 means a required structure is missing, inconsistent, or outside the checker's supported layout. Read the message before changing valid alternative code.
- Exit 2 means dynamic behavior needs further verification.

Also review step boundaries, dependency order, and solve-result capture in the affected code. The checker does not prove these are correct or that the model builds or solves.

Use [validation.md](validation.md) for the applicable model checks. Reuse results that the change has not invalidated. Runtime checks can execute model side effects and write Inspector history. For an isolated check, `report_db=False` disables Inspector database reporting, but not other model side effects.

Report the strongest result actually verified, such as static checks passed, model built, initialized, or solved.
