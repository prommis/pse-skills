<!--
“PrOMMiS” was produced under the DOE Process Optimization and Modeling for Minerals Sustainability
(“PrOMMiS”) initiative, and is copyright (c) 2023-2026 by the software owners: The Regents of the
University of California, through Lawrence Berkeley National Laboratory, et al. All rights reserved.
Please see the files COPYRIGHT.md and LICENSE.md for full copyright and license information.
-->

# IPOPT result guide

Use this guide for an identified IPOPT log or results known to come from IPOPT. For another solver, preserve its name and exact result and consult its documentation when interpretation is needed. Do not assume IPOPT from a generic Pyomo status alone.

## Identify the relevant solve

A flowsheet may solve during initialization, costing, and optimization, with several attempts in one step. Associate each result with its step and attempt when that information is available.

- Read `solver_result.by_step` for the collector's recorded groups and their `attempts`.
- Each attempt can include `status`, `termination_condition`, `message`, and `check_optimal_termination`. Nested result collections have a `results` list.
- `solver_result.retained_results` may duplicate the final recorded step or contain results recovered after reporting failed. Do not count it as another solve or assign a step without evidence.
- Match console output to the same attempt before comparing it with a structured result. If a log contains several solves and the association is unclear, say so.

Start with the solve relevant to the user's question. An earlier successful initialization solve does not establish that optimization succeeded. A later successful solve also does not explain an earlier failure by itself.

## Read status without overstating success

Prefer the structured Pyomo result when available, with the matching IPOPT termination message as supporting evidence. If they disagree, report the discrepancy and check that both describe the same attempt.

`check_optimal_termination` evaluates a solver result. A true result supports successful termination for that solve. A false result does not identify the reason, so read the termination condition. A missing value, missing solver section, or `optimality_check_error` means the collector could not establish that conclusion.

Keep these outcomes separate:

- Execution completed: the runner finished its work and reporting.
- This solve succeeded: its result reports successful solver termination.
- Diagnostics completed: the requested checks produced usable evidence.

None of these alone establishes the other two. Do not call the whole flowsheet successful based on one solver result or the collector's exit code.

## Explain common outcomes

Use the exact observed status or termination message alongside a short explanation. These examples are not an exhaustive list.

| Outcome | Plain meaning |
|---|---|
| Optimal termination | This solve met the requested convergence tolerances. For nonlinear optimization, this generally establishes a local result, not a global optimum. |
| Acceptable-level termination | IPOPT met its acceptable tolerances rather than the stricter requested tolerances. Preserve that distinction. |
| Local infeasibility | This attempt ended at an infeasible point. That does not prove no feasible solution exists elsewhere. |
| Iteration or time limit | The allowed work ended before successful termination was established. Useful partial values may remain. |
| Restoration failure | IPOPT could not complete its feasibility-recovery process. This message alone does not identify the cause. |
| Invalid numerical evaluation | An expression or derivative could not be evaluated correctly. Use the reported expression and values to investigate the cause. |
| Unfamiliar termination | State the exact result and explain only what the available evidence establishes. Check the relevant documentation when needed. |

## When results are missing

Distinguish a known failure before the relevant solve from a missing recorded result. The wrapper may not have stored a result, the solver may have raised an exception, or later reporting may have failed. Do not conclude that no solver ran solely because the result field is empty.

Use the available exception, log, and source to explain what is known. If no usable solver evidence exists, say that the solver outcome is unknown. Initialization may have called a solver even when the main solve step was never reached.

## Choose a focused next check

Use findings from the same model state to choose the next action. For example, an invalid evaluation can justify inspecting its expression, while a limit termination can justify checking progress and scaling. Neither result automatically justifies changing solver settings.

Inspect iteration details only when they answer a specific question. Stalled constraint violations, restoration activity, or small steps can guide investigation, but they do not prove a root cause. Keep full iteration tables out of the explanation unless they are relevant or requested.

Connect any proposed change in iteration limits, tolerances, or scaling to evidence and the intended solution requirements. Do not relax requirements merely to obtain a success label. After an approved change, compare the same solve and relevant diagnostic findings, including any later stages that remain unverified.

## Sources

Consult the relevant section when the observed result needs clarification:

- [IPOPT output reference](https://coin-or.github.io/Ipopt/OUTPUT.html): termination meanings and iteration fields.
- [Pyomo optimal-termination check](https://pyomo.readthedocs.io/en/stable/api/pyomo.opt.results.solver.check_optimal_termination.html): interpretation of structured solver results. Use the installed interface when versions differ.
- [Flowsheet Inspector API](https://github.com/prommis/flowsheet-inspector-lib/blob/main/docs/api.md): recording multiple solve results within and across steps.
