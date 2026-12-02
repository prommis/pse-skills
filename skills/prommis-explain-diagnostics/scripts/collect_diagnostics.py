#!/usr/bin/env python
#####################################################################################################
# “PrOMMiS” was produced under the DOE Process Optimization and Modeling for Minerals Sustainability
# (“PrOMMiS”) initiative, and is copyright (c) 2023-2026 by the software owners: The Regents of the
# University of California, through Lawrence Berkeley National Laboratory, et al. All rights reserved.
# Please see the files COPYRIGHT.md and LICENSE.md for full copyright and license information.
#####################################################################################################

"""Collect runtime evidence from a FlowsheetRunner-wrapped flowsheet.

This command records facts and raw output. It does not diagnose root causes,
edit the flowsheet source or choose a fix. Importing and running the target
executes Python code and may write files or history.
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import importlib.metadata
import importlib.util
import inspect
import io
import json
import platform
import re
import sys
import time
import traceback
from collections.abc import Mapping
from pathlib import Path
from typing import Any, Callable


def _text(value: Any) -> str | None:
    if value is None:
        return None
    try:
        return str(value)
    except Exception:
        return repr(value)


def _json_value(value: Any) -> Any:
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, Mapping):
        return {_text(key): _json_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_json_value(item) for item in value]
    return _text(value)


def _exception_record(error: BaseException) -> dict[str, Any]:
    return {
        "module": type(error).__module__,
        "type": type(error).__name__,
        "message": _text(error),
        "traceback": "".join(traceback.format_exception(error)),
    }


def _capture(
    name: str, operation: Callable[[], Any]
) -> tuple[dict[str, Any], Any]:
    started = time.perf_counter()
    stdout = io.StringIO()
    stderr = io.StringIO()
    value = None
    error = None

    try:
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            value = operation()
        status = "ok"
    except KeyboardInterrupt:
        raise
    except BaseException as caught:
        status = "error"
        error = _exception_record(caught)

    return (
        {
            "name": name,
            "status": status,
            "stdout": stdout.getvalue(),
            "stderr": stderr.getvalue(),
            "exception": error,
            "elapsed_seconds": round(time.perf_counter() - started, 6),
        },
        value,
    )


def _distribution_version(name: str) -> str | None:
    try:
        return importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:
        return None


def _runtime_record() -> dict[str, Any]:
    packages = {}
    for distribution in ("idaes-pse", "pyomo", "idaes-fi"):
        version = _distribution_version(distribution)
        if version is not None:
            packages[distribution] = version

    return {
        "python_executable": sys.executable,
        "python_version": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "packages": packages,
    }


def _import_target(path: Path) -> Any:
    digest = hashlib.sha256(str(path).encode("utf-8")).hexdigest()[:12]
    module_name = f"_prommis_diagnostics_target_{digest}"
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not create an import specification for {path}")

    parent = str(path.parent)
    if parent not in sys.path:
        sys.path.insert(0, parent)

    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def _looks_like_runner(value: Any) -> bool:
    from idaes_fi import FlowsheetRunner

    return isinstance(value, FlowsheetRunner)


def _defined_steps(runner: Any) -> list[str]:
    return [str(step) for step in runner.steps]


def _runner_candidates(module: Any) -> list[dict[str, Any]]:
    candidates = []
    for name, value in vars(module).items():
        if not _looks_like_runner(value):
            continue
        steps = []
        steps_error = None
        try:
            steps = _defined_steps(value)
        except Exception as error:
            steps_error = {
                "module": type(error).__module__,
                "type": type(error).__name__,
                "message": _text(error),
            }
        candidates.append(
            {
                "name": name,
                "type": type(value).__name__,
                "module": type(value).__module__,
                "defined_steps": steps,
                "step_listing_error": steps_error,
                "object": value,
            }
        )
    return sorted(candidates, key=lambda item: item["name"])


def _public_candidate(candidate: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in candidate.items() if key != "object"}


def _select_runner(
    candidates: list[dict[str, Any]], requested_name: str | None
) -> tuple[dict[str, Any] | None, str]:
    if requested_name is not None:
        for candidate in candidates:
            if candidate["name"] == requested_name:
                return candidate, "selected"
        return None, "requested_runner_not_found"
    if len(candidates) == 1:
        return candidates[0], "selected"
    if not candidates:
        return None, "runner_not_found"
    return None, "runner_selection_required"


def _default_solver_probe() -> dict[str, Any]:
    from idaes.core.solvers import get_solver

    solver = get_solver()
    record = {
        "type": type(solver).__name__,
        "module": type(solver).__module__,
        "available": None,
        "version": None,
        "executable": None,
    }

    available = getattr(solver, "available", None)
    if callable(available):
        record["available"] = bool(available(exception_flag=False))

    version = getattr(solver, "version", None)
    if callable(version):
        record["version"] = _json_value(version())

    executable = getattr(solver, "executable", None)
    if callable(executable):
        record["executable"] = _text(executable())

    return record


def _result_is_present(results: Any) -> bool:
    if results is None:
        return False
    if isinstance(results, (Mapping, list, tuple)):
        return bool(results)
    return True


def _solver_result_record(results: Any) -> dict[str, Any]:
    if not _result_is_present(results):
        return {"present": False}

    if isinstance(results, (list, tuple)):
        return {
            "present": True,
            "results": [_solver_result_record(item) for item in results],
        }
    record = {"present": True}
    solver = getattr(results, "solver", None)
    if solver is None:
        record["solver_section_present"] = False
        return record

    record["solver_section_present"] = True
    for field in ("status", "termination_condition", "message"):
        try:
            value = getattr(solver, field)
        except Exception:
            value = None
        record[field] = _json_value(value)

    try:
        from pyomo.opt import check_optimal_termination

        record["check_optimal_termination"] = bool(
            check_optimal_termination(results)
        )
    except Exception as error:
        record["check_optimal_termination"] = None
        record["optimality_check_error"] = {
            "module": type(error).__module__,
            "type": type(error).__name__,
            "message": _text(error),
        }
    return record


def _suggested_methods(output: str, toolbox: Any) -> list[str]:
    suggestions = []
    for name in re.findall(r"\b([A-Za-z_][A-Za-z0-9_]*)\s*\(", output):
        if name in suggestions or name.startswith("_"):
            continue
        try:
            method = getattr(toolbox, name)
        except Exception:
            continue
        if callable(method):
            suggestions.append(name)
    return suggestions


def _failure_record(step: str | None, error: BaseException) -> dict[str, Any]:
    """Classify the failing boundary, not an inferred model root cause."""
    from idaes_fi import Steps
    from idaes_fi.common import is_solve_step

    frames = traceback.extract_tb(error.__traceback__)
    reporting = any(
        "/idaes_fi/actions/" in frame.filename.replace("\\", "/")
        and frame.name in {"after_step", "after_run", "report"}
        for frame in frames
    )
    if reporting:
        category = "reporting"
    elif step == Steps.build:
        category = "build"
    elif step in (Steps.initialize, Steps.initialize_costing):
        category = "initialization"
    elif step and is_solve_step(step):
        category = "solve"
    else:
        category = "unknown"
    return {"step": step, "category": category, "exception": _exception_record(error)}


def _attach_observer(runner: Any, evidence: dict[str, Any]) -> None:
    """Observe public action hooks without replacing Inspector's actions."""
    from idaes_fi.action_base import Action

    class DiagnosticEvidence(Action):
        def __init__(self, owner, state):
            super().__init__(owner)
            self.state = state

        def before_step(self, step_name):
            self.state["current_step"] = step_name
            self.state["steps_started"].append(step_name)

        def after_step(self, step_name):
            self.snapshot(step_name)
            self.state["steps_completed"].append(step_name)

        def snapshot(self, step_name):
            # Read results separately from the model. A failed result read must
            # not prevent the collector from inspecting an available model.
            try:
                results = self._runner.solve_result
                if results:
                    entry = {
                        "step": step_name,
                        "step_visit": len(self.state["steps_started"]),
                        "attempts": [_solver_result_record(item) for item in results],
                    }
                    groups = self.state["solve_results"]
                    if groups and groups[-1]["step_visit"] == entry["step_visit"]:
                        groups[-1] = entry
                    else:
                        groups.append(entry)
            except Exception as error:
                self.state["collection_errors"].append(_exception_record(error))

        def step_failed(self, step_name, err):
            self.state["failures"].append(_failure_record(step_name, err))
            self.snapshot(step_name)

        def after_run(self):
            self.state["after_run_reached"] = True

        def report(self):
            return self.state

    runner.add_action(DiagnosticEvidence, evidence)


def _warning_count(record: dict[str, Any] | None) -> int | None:
    if not record or record.get("status") != "ok":
        return None
    match = re.search(r"^\s*(\d+) WARNINGS\b", record.get("stdout", ""), re.MULTILINE)
    return int(match.group(1)) if match else None


def _numerical_ready(model: Any) -> bool:
    from pyomo.environ import Constraint
    from pyomo.core.expr.visitor import identify_variables

    return all(
        variable.value is not None
        for constraint in model.component_data_objects(
            Constraint, active=True, descend_into=True
        )
        for variable in identify_variables(constraint.body, include_fixed=True)
    )


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Collect runtime, runner, solver-result, and IDAES diagnostics "
            "evidence from a wrapped flowsheet."
        )
    )
    parser.add_argument("flowsheet", help="Path to the wrapped flowsheet file")
    parser.add_argument(
        "--runner", help="Module variable name when more than one runner is present"
    )
    parser.add_argument(
        "--skip-run",
        action="store_true",
        help="Import and discover runners only. Import-time code still executes.",
    )
    parser.add_argument(
        "--last-step", "--last", dest="last_step", help="Stop after this named step"
    )
    parser.add_argument(
        "--write-history",
        action="store_true",
        help="Keep the selected runner's database reporting enabled during execution",
    )
    parser.add_argument(
        "--numerical",
        choices=("auto", "yes", "no"),
        default="auto",
        help=(
            "auto: use structural findings, recorded solves, and available values; "
            "yes: attempt the full report on any retained model; no: skip numerical checks"
        ),
    )
    parser.add_argument(
        "--probe-solver",
        action="store_true",
        help="Probe the IDAES default solver only when version details are needed",
    )
    parser.add_argument(
        "--follow-up",
        help=(
            "Run one exact DiagnosticsToolbox method named by the current "
            "standard report"
        ),
    )
    parser.add_argument("--output", help="Optional path for a copy of the JSON report")
    parser.add_argument("--pretty", action="store_true", help="Indent JSON output")
    parser.add_argument(
        "--quiet", action="store_true", help="Do not print the JSON report to stdout"
    )
    return parser


def _finish_report(report: dict[str, Any], started: float) -> dict[str, Any]:
    report["elapsed_seconds"] = round(time.perf_counter() - started, 6)
    runner = report.get("runner") or {}
    evidence = runner.get("evidence") or {}
    diagnostics = report.get("diagnostics") or {}
    report["summary"] = {
        "outcome": report["outcome"],
        "execution_status": runner.get("execution_status", "not_run"),
        "model_present": runner.get("model_present", False),
        "completed_steps": evidence.get("steps_completed", []),
        "failures": [
            {
                "step": item["step"],
                "category": item["category"],
                "message": item["exception"]["message"],
            }
            for item in evidence.get("failures", [])
        ],
        "collection_errors": [
            {"phase": phase["name"], "message": phase["exception"]["message"]}
            for phase in report["phases"] if phase.get("exception")
        ],
        "solver_results_present": report["solver_result"]["present"],
        "diagnostics_status": diagnostics.get("status", "not_run"),
        "evidence_scope": diagnostics.get("evidence_scope"),
    }
    return report


def collect(arguments: argparse.Namespace) -> dict[str, Any]:
    started = time.perf_counter()
    target = Path(arguments.flowsheet).expanduser().resolve()
    report: dict[str, Any] = {
        "schema_version": 3,
        "collector": "collect_diagnostics",
        "target": str(target),
        "runtime": _runtime_record(),
        "outcome": "collecting",
        "phases": [],
        "runner": None,
        "solver_probe": None,
        "solver_result": {"present": False},
        "diagnostics": None,
        "execution_notice": (
            "Target import and execution may write files. Disabling runner database "
            "reporting applies after import and does not undo import-time side effects."
        ),
    }

    if not target.is_file():
        report["outcome"] = "target_not_found"
        report["input_error"] = f"Flowsheet file does not exist: {target}"
        return _finish_report(report, started)

    if arguments.probe_solver:
        solver_phase, solver_probe = _capture(
            "default_solver_probe", _default_solver_probe
        )
        report["phases"].append(solver_phase)
        report["solver_probe"] = solver_probe

    import_phase, module = _capture("target_import", lambda: _import_target(target))
    report["phases"].append(import_phase)
    if import_phase["status"] != "ok":
        report["outcome"] = "import_failed"
        return _finish_report(report, started)

    discovery_phase, candidates = _capture(
        "runner_discovery", lambda: _runner_candidates(module)
    )
    report["phases"].append(discovery_phase)
    if discovery_phase["status"] != "ok":
        report["outcome"] = "runner_discovery_failed"
        return _finish_report(report, started)

    selected, selection_status = _select_runner(candidates, arguments.runner)
    report["runner"] = {
        "selection_status": selection_status,
        "requested_name": arguments.runner,
        "candidates": [_public_candidate(item) for item in candidates],
        "selected": _public_candidate(selected) if selected is not None else None,
    }
    if selected is None:
        report["outcome"] = selection_status
        return _finish_report(report, started)

    runner = selected["object"]
    if arguments.skip_run:
        report["outcome"] = "discovered_only"
        return _finish_report(report, started)

    evidence = {
        "current_step": None,
        "steps_started": [],
        "steps_completed": [],
        "solve_results": [],
        "failures": [],
        "collection_errors": [],
        "after_run_reached": False,
    }

    def configure_runner():
        last_step = arguments.last_step or runner.last_step
        if last_step is not None and last_step not in runner.steps:
            raise ValueError(f"Unknown last step: {last_step}")
        if not callable(runner.main):
            raise ValueError("The selected runner has no callable main function")
        if not arguments.write_history:
            runner.report_db_off()
        runner.last_step = last_step
        _attach_observer(runner, evidence)
        return {
            "last_step": last_step,
            "database_reporting_enabled": runner.report_db is not None,
        }

    config_phase, run_request = _capture("runner_configuration", configure_runner)
    report["phases"].append(config_phase)
    report["runner"]["run_request"] = run_request
    if config_phase["status"] != "ok":
        report["outcome"] = "runner_configuration_failed"
        return _finish_report(report, started)

    def execute_runner():
        try:
            return runner.run_flowsheet()
        except Exception as error:
            evidence["failures"].append(_failure_record(evidence["current_step"], error))
            raise

    run_phase, _ = _capture("runner_execution", execute_runner)
    report["phases"].append(run_phase)

    def read_state(name):
        phase, value = _capture(f"runner_{name}", lambda: getattr(runner, name))
        report["phases"].append(phase)
        return value

    model = read_state("model")
    current_results = read_state("solve_result")
    runner_report = read_state("report")
    report["runner"]["model_present"] = model is not None
    report["runner"]["evidence"] = evidence
    report["runner"]["report"] = _json_value(runner_report)
    # Retain the final step's raw results even if reporting failed before our
    # observer ran. Do not pretend this fallback has a confirmed step identity.
    result_phase, retained_results = _capture(
        "solver_result_extraction", lambda: _solver_result_record(current_results)
    )
    report["phases"].append(result_phase)
    report["solver_result"] = {
        "present": bool(
            evidence["solve_results"]
            or (retained_results and retained_results.get("present"))
        ),
        "by_step": evidence["solve_results"],
        "retained_results": retained_results,
    }
    run_failed = run_phase["status"] == "error" or bool(evidence["failures"])
    completed = evidence["steps_completed"]
    requested_last = run_request["last_step"]
    if run_failed:
        execution_status = "failed"
    elif requested_last is not None:
        execution_status = (
            "stopped_at_requested_step"
            if requested_last in completed
            else "requested_step_not_reached"
        )
    elif evidence["after_run_reached"] and isinstance(runner_report, Mapping):
        execution_status = "completed"
    else:
        execution_status = "unknown"
    report["runner"]["execution_status"] = execution_status
    scope = {
        "failed": "partial_model_after_failed_run",
        "stopped_at_requested_step": "model_at_requested_step",
        "completed": "model_after_completed_run",
    }.get(execution_status, "model_with_unconfirmed_execution_scope")

    if model is None:
        report["diagnostics"] = {
            "status": "skipped",
            "reason": "No model is available from the selected runner.",
        }
    else:
        diagnostics: dict[str, Any] = {
            "status": "collecting",
            "structural": None,
            "numerical": None,
            "suggested_methods": [],
            "follow_up": None,
            "evidence_scope": scope,
        }

        def create_toolbox() -> Any:
            from idaes.core.util import DiagnosticsToolbox

            return DiagnosticsToolbox(model)

        setup_phase, toolbox = _capture("diagnostics_setup", create_toolbox)
        report["phases"].append(setup_phase)
        if setup_phase["status"] != "ok":
            diagnostics["status"] = "setup_failed"
            report["diagnostics"] = diagnostics
        else:
            structural_method = getattr(toolbox, "report_structural_issues", None)
            if callable(structural_method):
                structural_phase, _ = _capture(
                    "diagnostics_structural", structural_method
                )
                report["phases"].append(structural_phase)
                diagnostics["structural"] = structural_phase
                diagnostics["suggested_methods"].extend(
                    _suggested_methods(
                        structural_phase["stdout"] + structural_phase["stderr"],
                        toolbox,
                    )
                )
            else:
                diagnostics["structural"] = {
                    "status": "unavailable",
                    "reason": "The installed toolbox has no callable structural report.",
                }

            run_numerical = arguments.numerical != "no"
            structural_warnings = _warning_count(diagnostics["structural"])
            diagnostics["structural_warning_count"] = structural_warnings
            full_numerical = arguments.numerical == "yes"
            if (
                arguments.numerical == "auto"
                and structural_warnings == 0
                and report["solver_result"]["present"]
            ):
                readiness_phase, ready = _capture(
                    "numerical_readiness", lambda: _numerical_ready(model)
                )
                report["phases"].append(readiness_phase)
                full_numerical = readiness_phase["status"] == "ok" and ready
            if run_numerical and not full_numerical:
                partial_checks: dict[str, Any] = {
                    "status": "focused_checks_collected",
                    "reason": (
                        "Automatic full numerical checks require a warning-free "
                        "structural report, recorded solve evidence, and populated "
                        "variables in active constraints. Focused state checks were used."
                    ),
                }
                for key, method_name, phase_name in (
                    (
                        "variables_with_none_values",
                        "display_variables_with_none_value_in_activated_constraints",
                        "diagnostics_partial_none_values",
                    ),
                    (
                        "variables_at_or_outside_bounds",
                        "display_variables_at_or_outside_bounds",
                        "diagnostics_partial_bounds",
                    ),
                ):
                    method = getattr(toolbox, method_name, None)
                    if callable(method):
                        check_phase, _ = _capture(phase_name, method)
                        report["phases"].append(check_phase)
                        partial_checks[key] = {
                            "method": method_name,
                            **check_phase,
                        }
                    else:
                        partial_checks[key] = {
                            "status": "unavailable",
                            "method": method_name,
                            "reason": (
                                "The installed toolbox has no callable "
                                f"{method_name} method."
                            ),
                        }
                diagnostics["numerical"] = partial_checks
            elif run_numerical:
                numerical_method = getattr(toolbox, "report_numerical_issues", None)
                if callable(numerical_method):
                    numerical_phase, _ = _capture(
                        "diagnostics_numerical", numerical_method
                    )
                    report["phases"].append(numerical_phase)
                    diagnostics["numerical"] = numerical_phase
                    for method_name in _suggested_methods(
                        numerical_phase["stdout"] + numerical_phase["stderr"],
                        toolbox,
                    ):
                        if method_name not in diagnostics["suggested_methods"]:
                            diagnostics["suggested_methods"].append(method_name)
                else:
                    diagnostics["numerical"] = {
                        "status": "unavailable",
                        "reason": "The installed toolbox has no callable numerical report.",
                    }
            else:
                diagnostics["numerical"] = {
                    "status": "skipped",
                    "reason": "Numerical diagnostics were disabled with --numerical no.",
                }

            if arguments.follow_up is None:
                diagnostics["follow_up"] = {"status": "not_requested"}
            elif arguments.follow_up not in diagnostics["suggested_methods"]:
                diagnostics["follow_up"] = {
                    "status": "not_suggested",
                    "method": arguments.follow_up,
                    "reason": (
                        "The method was not named by the current standard "
                        "DiagnosticsToolbox reports."
                    ),
                }
            else:
                follow_up = getattr(toolbox, arguments.follow_up, None)
                if not callable(follow_up):
                    diagnostics["follow_up"] = {
                        "status": "unavailable",
                        "method": arguments.follow_up,
                    }
                else:
                    signature = inspect.signature(follow_up)
                    required = [
                        parameter.name
                        for parameter in signature.parameters.values()
                        if parameter.default is inspect.Parameter.empty
                        and parameter.kind
                        in (
                            inspect.Parameter.POSITIONAL_ONLY,
                            inspect.Parameter.POSITIONAL_OR_KEYWORD,
                            inspect.Parameter.KEYWORD_ONLY,
                        )
                    ]
                    if required:
                        diagnostics["follow_up"] = {
                            "status": "unsupported_signature",
                            "method": arguments.follow_up,
                            "signature": str(signature),
                            "required_arguments": required,
                        }
                    else:
                        follow_up_phase, _ = _capture(
                            "diagnostics_follow_up", follow_up
                        )
                        report["phases"].append(follow_up_phase)
                        diagnostics["follow_up"] = {
                            "method": arguments.follow_up,
                            "signature": str(signature),
                            "documentation": inspect.getdoc(follow_up),
                            **follow_up_phase,
                        }

            diagnostics["status"] = (
                "collected_with_errors"
                if any(
                    phase["status"] == "error"
                    for phase in report["phases"]
                    if phase["name"].startswith("diagnostics_")
                )
                else "collected"
            )
            diagnostics["timing"] = "after_requested_runner_execution"
            report["diagnostics"] = diagnostics

    if run_failed:
        report["outcome"] = "run_failed_with_evidence"
    elif execution_status in {"unknown", "requested_step_not_reached"}:
        report["outcome"] = execution_status
    else:
        report["outcome"] = "collected"
    return _finish_report(report, started)


def main(argv: list[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    report = collect(arguments)
    indent = 2 if arguments.pretty else None
    encoded = json.dumps(report, indent=indent, ensure_ascii=False)

    if arguments.output:
        output_path = Path(arguments.output).expanduser().resolve()
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(encoded + "\n", encoding="utf-8")

    if not arguments.quiet:
        print(encoded)
    return 0 if report["outcome"] in {"collected", "discovered_only"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
