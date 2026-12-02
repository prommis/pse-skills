# Model Discovery

Use the sections needed for a new model or an uncertain interface. Discover only what the current request needs. Reuse compatible choices and evidence from earlier stages.

## Understand the Requested Process

Identify the requested units, connections, chemistry, operating conditions, and any costing or optimization goal. When extending a flowsheet, read the supplied file and preserve its existing design.

Separate supplied requirements from missing decisions. Ask when a missing choice materially affects topology, physical assumptions, or results. For minor implementation choices, use a supported default and explain any meaningful assumption. Do not infer downstream equipment from a filename or anticipated future work.

## Select an Environment

Reuse the interpreter already confirmed for this flowsheet. Check newly required packages there before searching for another environment.

If no suitable interpreter is known, use the detector with the currently required top-level module names:

```text
<current-python> <skill-directory>/scripts/detect_flowsheet_environment.py <required-module> [<required-module> ...]
```

Pass a project interpreter with `--candidate <python-path>` when available. The helper checks current and supplied interpreters first, then queries Conda only if neither contains the required modules. Prefer the user's selected compatible environment. Ask only if competing environments cannot be distinguished from project context.

Reuse the selected executable path. Package discovery does not verify imports, API compatibility, or solver availability. Check those only when needed by the current work. Do not assume an environment name or install packages without authorization. If dependencies are missing, explain what is needed and offer setup help or an explicitly unverified source-only draft.

## Find the Required Interfaces

Start with user-supplied paths, existing verified imports, and the relevant installed public API or official documentation. Inspect only the required constructor options, methods, and ports. Group independent checks when practical. Recheck evidence when the source, environment, or required behavior changes.

If an import path is unknown:

1. Search the likely installed package or its official documentation for the required symbol or physical operation.
2. Verify a candidate import directly in the selected interpreter.
3. If targeted lookup is insufficient, use the import helper for the unresolved symbols together:

```text
<selected-python> <skill-directory>/scripts/get_imports.py <symbol-a> <symbol-b> --package <package-or-subpackage>
```

Choose the narrowest relevant package scope. Repeat `--package` only for other plausible packages. The helper walks and imports modules, so it can be slower than a direct lookup and can execute package initialization code. Use a tool timeout for exploratory commands. A timeout is not evidence that a model is unavailable.

Stop searching once the required interfaces are established. If one focused search leaves a material gap, state the gap and the next useful check rather than repeatedly expanding the search. Multiple matches require checking physical behavior and compatibility, not just choosing the shortest name.

## Choose Compatible Models

Use installed public source and official documentation as implementation evidence. Read package tests only when those sources leave a specific interface unclear. Follow the [Official Example Approval Checkpoint](../SKILL.md#official-example-approval-checkpoint) before inspecting example implementations. Example discovery is optional. Use approved examples only for relevant technical evidence, not as the process design.

For each new unit or connection, confirm:

- The model represents the requested physical operation and level of detail.
- Property and reaction packages support the required components, phases, state basis, and physical assumptions.
- Connected ports have compatible states, indices, units, and component sets.
- The constructor options and operating specifications being used are supported.

Verify scaling, initialization, solver, costing, or optimization interfaces when that work is requested or required for the current stage. Do not enumerate every available option.

Matching component names alone does not establish compatible property models. Prefer a maintained public configuration that fits the requested physics. Use custom formulations only when supported by authoritative documentation or explicitly requested. Add a translator or other interface only when the process or selected models require it.

Do not silently substitute a different physical model or import test fixtures as production dependencies. Explain unsupported requirements and obtain the user's choice when alternatives change the science or scope.

## Preserve Numerical Meaning

Trace important values to user inputs, documented constants or defaults, or calculations from named inputs. Preserve supplied units and the exact objects to which specifications apply.

Use supported public package methods for physical calculations. Keep derived values as calculations in the generated flowsheet so changes to inputs remain meaningful. Do not paste numerical results from temporary probes into fixed specifications unless a fixed snapshot was requested or the value is a documented constant or initialization value.

Use documented defaults where appropriate. If a necessary value, scaling method, or initialization strategy lacks evidence, explain what is missing instead of inventing a value to make the model run.

## Continue Building

Add the verified imports, property packages, units, and connections to the same working file. Preserve unaffected sections and adapt its helpers as needed. Do not copy the template again when extending a model.

Discovery is complete when the current change has enough evidence to implement. Continue in the selected interaction mode without another approval pause unless a material decision remains unresolved.

- Use [recycle-building.md](recycle-building.md) when adding or changing a recycle loop.
- Use [inspector-integration.md](inspector-integration.md) when runner connections, execution phases, or solve reporting change.
- Use [validation.md](validation.md) for checks affected by the change.
