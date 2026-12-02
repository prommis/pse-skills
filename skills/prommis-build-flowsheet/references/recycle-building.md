# Building Recycle Loops

Read the relevant sections when adding, removing, or changing a directed loop or its initialization. A bypass or purge alone does not necessarily create a loop.

## Confirm the Loop

Identify the forward path, recycle source, return point, and requested outlets. Ask when a missing connection materially changes the process. Add mixers, splitters, purges, or translators only when the requested topology or selected models require them.

Use [model discovery](model-discovery.md) for new or uncertain interfaces. Reuse verified details. Check compatibility of the connected ports, including property basis, phases, components, state variables, and units.

## Build the Connections

Preserve unaffected code in the same working file. Declare the required `Arc` connections before expanding them into constraints. Build a fresh model after source-level topology changes so checks apply to the current connections.

A once-through check can help isolate a connection or initialization failure. Use it when the selected method or unresolved issue calls for it, rather than requiring a separate open-loop model and run for every recycle. Temporary open-loop conditions must not become permanent specifications in the closed model.

After closing or changing the loop, check degrees of freedom and fixed variables against the intended simulation or optimization problem. Do not assume that open-loop specifications remain appropriate. Resolve missing operating conditions from user inputs or applicable documented defaults.

## Choose Initialization for This Model

Use a method supported by the selected models and installed package version. Depending on the process, this may be a model-specific initializer, a documented sequence, or graph-based sequential decomposition. A unit initializer alone does not establish how the surrounding loop converges.

Derive the order from model dependencies and the actual connections. Preserve required scaling and upstream state preparation. Do not choose an initialization method from a universal ranking or copy another flowsheet's order without checking compatibility.

## Use Tear Streams When Needed

A tear stream is a connection temporarily broken for sequential calculation. Its guessed state is updated until the loop agrees.

For `SequentialDecomposition`, use directed, expanded arcs. Derive calculation order and tears from the actual graph, and check that the tear set breaks every relevant cycle. Each unit calculation must provide the outgoing state needed downstream.

Choose supported tear-selection options for the installed environment. If automatic selection needs an unavailable solver, consider a documented alternative or a graph-validated explicit tear set. Do not silently assume another solver is installed.

Base guesses on supplied conditions, compatible upstream states, or documented model guidance. Check units and indices. Distinguish initial guesses from fixed process specifications. Explain material assumptions and ask when required data has no defensible basis.

## Verify and Report

Validate the affected connections, specifications, and initialization within the requested scope. If initialization is requested, check evidence that the tears converged. A completed first pass or exhausted iteration limit does not establish convergence. Initialization alone does not establish a successful full-model solve.

Use [Inspector integration](inspector-integration.md) if execution phases or result capture change, and [validation](validation.md) for the applicable checks. Reuse unchanged results rather than repeating successful runs.

Report whether the loop was constructed, initialization completed, convergence was confirmed, or the full model solved. Preserve partial work if a check fails. Identify the failing phase and missing evidence before proposing a correction. Do not change physical assumptions or repeatedly tune guesses and solver settings just to obtain success.

## Consult Sources as Needed

Use the source relevant to the unresolved question, checking compatibility with the installed version:

- [IDAES General Workflow](https://idaes-pse.readthedocs.io/en/stable/how_to_guides/workflow/general.html) for connections, specifications, initialization, and final solving.
- [Pyomo Network](https://pyomo.readthedocs.io/en/stable/explanation/modeling/network.html#sequential-decomposition) for graph requirements, calculation order, tear selection, guesses, and convergence options.
- The selected PrOMMiS, IDAES, or WaterTAP model's official documentation for model-specific initialization and scaling requirements.

Read only the sections needed. Follow the [example approval checkpoint](../SKILL.md#official-example-approval-checkpoint) before inspecting example implementations. Do not copy unrelated topology, numerical values, or solver settings from an example.
