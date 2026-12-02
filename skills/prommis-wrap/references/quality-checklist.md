<!--
“PrOMMiS” was produced under the DOE Process Optimization and Modeling for Minerals Sustainability
(“PrOMMiS”) initiative, and is copyright (c) 2023-2026 by the software owners: The Regents of the
University of California, through Lawrence Berkeley National Laboratory, et al. All rights reserved.
Please see the files COPYRIGHT.md and LICENSE.md for full copyright and license information.
-->

# Quality Checklist

Check the written wrapper against the original flowsheet and the agreed
changes. Reuse checks already completed on unchanged code. Perform runtime
checks only when relevant and authorized.

## Contents

- [Source preservation](#source-preservation)
- [Runner connections](#runner-connections)
- [Syntax](#syntax)
- [Runtime verification](#runtime-verification)
- [Report results](#report-results)

## Source Preservation

Use a diff or another suitable comparison to check that:

- The original file remains untouched.
- Model operations, parameter values, applicable comments, and existing
  formatting are preserved apart from necessary wrapper changes.
- Actual calls retain the original execution order, branches, and loops.
- Solver creation, configuration, and solve arguments remain equivalent.
- No original operation is accidentally omitted or duplicated.

Check execution order in the code that runs the flowsheet. The runner's
step list alone does not establish that order.

## Runner Connections

Check the connections against the library's
[API documentation](https://github.com/prommis/flowsheet-inspector-lib/blob/main/docs/api.md),
reusing relevant documentation already reviewed:

- Imports and API calls match the supported wrapping approach.
- The runner declares the relevant steps, with names that describe the
  operations. Standard `Steps` constants are preferred when appropriate.
- The runner's `main` property references a function that accepts the runner
  as its first argument.
- Step boundaries surround the intended operations.
- The constructed model is assigned to `runner.model` during the first
  step, before that step ends.
- Available solver results are captured through `runner.solve_result`
  without repeating solves or disrupting existing callers.
- Where direct script execution is provided, it calls
  `runner.run_flowsheet()` under the `if __name__ == "__main__":` guard.

Runner variable names and helper-function structure may vary. Do not reject
appropriate custom step names merely because they are not standard constants.
Check any reporting behavior that depends on those names when relevant.

## Syntax

Parse the completed file without executing the flowsheet. For example,
using the selected Python interpreter:

```python
import ast
from pathlib import Path

ast.parse(Path("<wrapped-file>").read_text(encoding="utf-8-sig"))
```

Report syntax errors without running a formatter or reorganizing imports.
Successful parsing does not verify dependencies, runtime behavior, or solver
success.

## Runtime Verification

When execution is relevant and authorized, use the selected environment and
choose a check appropriate to the task, such as runner discovery, a limited
run, or a full run. Consult the
[command documentation](https://github.com/prommis/flowsheet-inspector-lib/blob/main/docs/commands.md)
when choosing CLI commands.

Module loading can execute top-level code, including runner setup.
Discovery is not a syntax-only check.

Distinguish wrapper errors, environment problems, and unsuccessful solver
outcomes. Use the solver result to assess solve success rather than relying
only on process completion. Expand or repeat checks when a change, failure,
or unresolved concern warrants it.

Do not upgrade packages or alter environments merely to complete verification.
Report missing dependencies or incompatible APIs so the next action can be
agreed with the user.

## Report Results

Briefly report the output file path, checks completed and their results,
anything not checked or still failing, and the environment used if execution
occurred. Do not present skipped checks as passed or successful wrapping as
proof that the model solves successfully.
