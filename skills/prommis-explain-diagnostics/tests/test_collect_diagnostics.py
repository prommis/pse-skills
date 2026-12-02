"""Collector regression tests using the current runner and synthetic solve results.

Run with the Python environment containing idaes-fi, IDAES, and Pyomo:
    python -B -m unittest discover -s skills/prommis-explain-diagnostics/tests -v
No process flowsheets or external solvers are run. Databases live in temp folders.
"""
from __future__ import annotations

import contextlib
import importlib.util
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import textwrap
import unittest
from unittest.mock import patch

import idaes.core.util
from idaes_fi.actions.solver import Diagnostics

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "collect_diagnostics.py"
SPEC = importlib.util.spec_from_file_location("collect_diagnostics", SCRIPT)
COLLECTOR = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(COLLECTOR)

HEADER = """
from pathlib import Path
from pyomo.environ import ConcreteModel, Var, Constraint, Param, units
from pyomo.opt import SolverResults, SolverStatus, TerminationCondition
from idaes.core import FlowsheetBlock, UnitModelBlockData, declare_process_block_class
from idaes_fi import FlowsheetRunner, Steps

def build_model():
    model = ConcreteModel()
    model.fs = FlowsheetBlock(dynamic=False)
    model.fs.x = Var(initialize=1, bounds=(0, 2), units=units.dimensionless)
    model.fs.equation = Constraint(expr=model.fs.x == 1)
    return model

def solve_result(termination):
    result = SolverResults()
    result.solver.status = SolverStatus.ok
    result.solver.termination_condition = termination
    return result
"""

BASIC = """
runner = FlowsheetRunner(steps=[Steps.build, Steps.initialize, Steps.solve_optimization],
                         report_db=False, quiet=True)
def main(runner):
    runner.step_begin(Steps.build)
    runner.model = build_model()
    runner.step_begin(Steps.initialize)
    runner.step_begin(Steps.solve_optimization)
    runner.solve_result = solve_result(TerminationCondition.optimal)
runner.main = main
"""


class RecordingToolbox:
    calls = []
    warnings = 0

    def __init__(self, model):
        self.model = model

    def report_structural_issues(self):
        self.calls.append("structural")
        print(f"{self.warnings} WARNINGS")
        print("Suggested next steps: display_variables_at_or_outside_bounds()")

    def report_numerical_issues(self):
        self.calls.append("numerical")
        print("0 WARNINGS")

    def display_variables_with_none_value_in_activated_constraints(self):
        self.calls.append("none_values")
        print("No missing values")

    def display_variables_at_or_outside_bounds(self):
        self.calls.append("bounds")
        print("Bounds checked")


class CollectorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.saved_path = list(sys.path)
        self.saved_modules = set(sys.modules)
        self.addCleanup(self.restore_import_state)
        RecordingToolbox.calls = []
        RecordingToolbox.warnings = 0
        self.counter = 0
        # Guard against unintended access to the user's default history DB.
        guard = patch("idaes_fi.api.init_report_db", side_effect=AssertionError("Default history DB accessed"))
        guard.start()
        self.addCleanup(guard.stop)
        solver_guard = patch("pyomo.opt.base.solvers.OptSolver.solve", side_effect=AssertionError("External solve attempted"))
        solver_guard.start()
        self.addCleanup(solver_guard.stop)

    def restore_import_state(self):
        sys.path[:] = self.saved_path
        for name in set(sys.modules) - self.saved_modules:
            if name.startswith("_prommis_diagnostics_target_"):
                del sys.modules[name]

    def write_target(self, source=BASIC):
        self.counter += 1
        target = self.root / f"fixture_{self.counter}.py"
        target.write_text(textwrap.dedent(HEADER) + textwrap.dedent(source), encoding="utf-8")
        return target

    def collect(self, source=BASIC, flags=(), toolbox=RecordingToolbox):
        target = self.write_target(source)
        args = COLLECTOR._parser().parse_args([str(target), *flags])
        with contextlib.ExitStack() as stack:
            if toolbox is not None:
                stack.enter_context(patch.object(idaes.core.util, "DiagnosticsToolbox", toolbox))
            # Keep runner lifecycle/reporting real, but avoid the runner's
            # separate numerical analysis while testing collector decisions.
            stack.enter_context(patch.object(Diagnostics, "after_run", return_value=None))
            report = COLLECTOR.collect(args)
        json.dumps(report)  # Every exit must remain machine-readable.
        self.assertFalse(list(self.root.glob("*.sqlite")))
        return report

    def test_successful_result_and_numerical_checks(self):
        report = self.collect()
        self.assertEqual(report["runner"]["execution_status"], "completed")
        attempt = report["solver_result"]["by_step"][0]["attempts"][0]
        self.assertTrue(attempt["check_optimal_termination"])
        self.assertIn("numerical", RecordingToolbox.calls)

    def test_infeasible_result_is_not_execution_failure_or_optimal(self):
        report = self.collect(BASIC.replace("TerminationCondition.optimal)", "TerminationCondition.infeasible)"))
        self.assertEqual(report["runner"]["execution_status"], "completed")
        attempt = report["solver_result"]["by_step"][0]["attempts"][0]
        self.assertEqual(attempt["termination_condition"], "infeasible")
        self.assertFalse(attempt["check_optimal_termination"])

    def test_multiple_solves_and_steps_are_retained(self):
        source = BASIC.replace(
            "    runner.step_begin(Steps.initialize)",
            "    runner.solve_result = solve_result(TerminationCondition.optimal)\n"
            "    runner.solve_result = solve_result(TerminationCondition.infeasible)\n"
            "    runner.step_begin(Steps.initialize)",
        )
        report = self.collect(source)
        groups = report["solver_result"]["by_step"]
        self.assertEqual([(g["step"], len(g["attempts"])) for g in groups],
                         [("build", 2), ("solve_optimization", 1)])

    def test_build_failure_without_model(self):
        report = self.collect(BASIC.replace("runner.model = build_model()", "raise ValueError('build failed')"))
        self.assertEqual(report["outcome"], "run_failed_with_evidence")
        self.assertFalse(report["runner"]["model_present"])
        self.assertEqual(report["summary"]["failures"][0]["category"], "build")

    def test_initialization_failure_keeps_partial_model(self):
        source = BASIC.replace("    runner.step_begin(Steps.solve_optimization)", "    raise ValueError('initialization failed')")
        report = self.collect(source)
        self.assertTrue(report["runner"]["model_present"])
        self.assertEqual(report["summary"]["failures"][0]["category"], "initialization")
        self.assertEqual(report["diagnostics"]["evidence_scope"], "partial_model_after_failed_run")
        self.assertIn("bounds", RecordingToolbox.calls)
        self.assertNotIn("numerical", RecordingToolbox.calls)

    def test_solve_exception_is_separate_from_infeasibility(self):
        report = self.collect(BASIC.replace("runner.solve_result = solve_result(TerminationCondition.optimal)", "raise RuntimeError('solver crashed')"))
        self.assertEqual(report["runner"]["execution_status"], "failed")
        self.assertEqual(report["summary"]["failures"][0]["category"], "solve")
        self.assertFalse(report["solver_result"]["present"])

    def test_real_reporting_failure_preserves_model(self):
        unit = """
@declare_process_block_class("BrokenReportUnit")
class BrokenReportUnitData(UnitModelBlockData):
    def build(self):
        super().build()
        self.area = Param([0], initialize=1)
    def _get_performance_contents(self, time_point=0):
        return {"params": {"Area": self.area}}
"""
        source = unit + BASIC.replace("runner.model = build_model()", "runner.model = build_model()\n    runner.model.fs.unit = BrokenReportUnit()")
        report = self.collect(source)
        self.assertEqual(report["summary"]["failures"][0]["category"], "reporting")
        self.assertIn("IndexedParam", report["summary"]["failures"][0]["message"])
        self.assertTrue(report["runner"]["model_present"])
        self.assertFalse(report["solver_result"]["present"])

    def test_requested_stop_is_not_failure_and_does_not_reach_solve(self):
        report = self.collect(flags=("--last-step", "build"))
        self.assertEqual(report["runner"]["execution_status"], "stopped_at_requested_step")
        self.assertEqual(report["summary"]["completed_steps"], ["build"])
        self.assertFalse(report["solver_result"]["present"])
        self.assertEqual(report["diagnostics"]["evidence_scope"], "model_at_requested_step")

    def test_unknown_stop_is_rejected_before_execution(self):
        report = self.collect(flags=("--last-step", "missing"))
        self.assertEqual(report["outcome"], "runner_configuration_failed")
        self.assertNotIn("runner_execution", [p["name"] for p in report["phases"]])

    def test_declared_but_unreached_stop_is_reported(self):
        report = self.collect(BASIC.replace("    runner.step_begin(Steps.initialize)", "    return\n    runner.step_begin(Steps.initialize)"), flags=("--last-step", "initialize"))
        self.assertEqual(report["outcome"], "requested_step_not_reached")

    def test_multiple_runners_require_selection_and_selected_runner_executes(self):
        source = BASIC + "\nsecond = FlowsheetRunner(steps=['build'], report_db=False, quiet=True)\ndef second_main(runner):\n    runner.step_begin('build')\n    raise ValueError('selected second')\nsecond.main = second_main\n"
        self.assertEqual(self.collect(source)["outcome"], "runner_selection_required")
        report = self.collect(source, flags=("--runner", "second"))
        self.assertEqual(report["runner"]["selected"]["name"], "second")
        self.assertIn("selected second", report["summary"]["failures"][0]["message"])

    def test_discovery_only_does_not_execute_main(self):
        source = BASIC.replace("runner.model = build_model()", "raise AssertionError('main executed')")
        report = self.collect(source, flags=("--skip-run",))
        self.assertEqual(report["outcome"], "discovered_only")
        self.assertIsNone(report["diagnostics"])

    def test_missing_result_is_not_assumed_success(self):
        source = BASIC.replace("runner.solve_result = solve_result(TerminationCondition.optimal)", "pass")
        report = self.collect(source)
        self.assertFalse(report["solver_result"]["present"])
        self.assertNotIn("numerical", RecordingToolbox.calls)

    def test_numerical_modes_and_structural_warning_gate(self):
        RecordingToolbox.warnings = 1
        self.collect()
        self.assertNotIn("numerical", RecordingToolbox.calls)
        RecordingToolbox.calls = []
        self.collect(flags=("--numerical", "yes"))
        self.assertIn("numerical", RecordingToolbox.calls)
        RecordingToolbox.calls = []
        self.collect(flags=("--numerical", "no"))
        self.assertEqual(RecordingToolbox.calls, ["structural"])

    def test_missing_values_prevent_automatic_full_numerical_report(self):
        report = self.collect(BASIC.replace("runner.solve_result =", "runner.model.fs.x.value = None\n    runner.solve_result ="))
        self.assertNotIn("numerical", RecordingToolbox.calls)
        self.assertEqual(report["diagnostics"]["numerical"]["status"], "focused_checks_collected")

    def test_diagnostic_failure_does_not_erase_solver_evidence(self):
        class BrokenToolbox(RecordingToolbox):
            def report_numerical_issues(self):
                raise RuntimeError("numerical diagnostic failed")
        report = self.collect(toolbox=BrokenToolbox)
        self.assertTrue(report["solver_result"]["present"])
        self.assertEqual(report["diagnostics"]["status"], "collected_with_errors")

    def test_result_extraction_failure_keeps_model_and_diagnostics(self):
        with patch.object(COLLECTOR, "_solver_result_record", side_effect=ValueError("bad result")):
            report = self.collect()
        self.assertTrue(report["runner"]["model_present"])
        self.assertEqual(report["diagnostics"]["structural"]["status"], "ok")
        self.assertTrue(report["runner"]["evidence"]["collection_errors"])
        self.assertIn("bad result", [e["message"] for e in report["summary"]["collection_errors"]])

    def test_failure_closing_final_step_is_captured(self):
        source = BASIC.replace(
            "    runner.solve_result = solve_result(TerminationCondition.optimal)",
            "    runner.solve_result = object()",  # GetSolverResults cannot serialize it.
        )
        report = self.collect(source)
        self.assertEqual(report["runner"]["execution_status"], "failed")
        self.assertEqual(report["summary"]["failures"][0]["category"], "reporting")
        self.assertTrue(report["runner"]["model_present"])
        self.assertIsNotNone(report["diagnostics"])

    def test_followup_only_runs_a_suggested_method(self):
        report = self.collect(flags=("--follow-up", "display_variables_at_or_outside_bounds"))
        self.assertEqual(report["diagnostics"]["follow_up"]["status"], "ok")
        report = self.collect(flags=("--follow-up", "not_a_method"))
        self.assertEqual(report["diagnostics"]["follow_up"]["status"], "not_suggested")

    def test_actual_idaes_structural_report(self):
        report = self.collect(flags=("--last-step", "build", "--numerical", "no"), toolbox=None)
        self.assertEqual(report["diagnostics"]["structural"]["status"], "ok")
        self.assertEqual(report["diagnostics"]["structural_warning_count"], 0)

    def test_database_reporting_default_off_and_explicit_opt_in(self):
        source = BASIC.replace("report_db=False", "report_db=Path(__file__).with_suffix('.sqlite')")
        for flags, expected in [((), False), (("--write-history",), True)]:
            with self.subTest(flags=flags):
                target = self.write_target(source)
                args = COLLECTOR._parser().parse_args([str(target), *flags])
                with patch.object(idaes.core.util, "DiagnosticsToolbox", RecordingToolbox), patch.object(Diagnostics, "after_run", return_value=None):
                    report = COLLECTOR.collect(args)
                self.assertEqual(report["runner"]["run_request"]["database_reporting_enabled"], expected)
                with contextlib.closing(sqlite3.connect(target.with_suffix(".sqlite"))) as db:
                    count = db.execute("SELECT COUNT(*) FROM reports").fetchone()[0]
                self.assertEqual(count > 0, expected)

    def test_cli_writes_json_and_returns_nonzero_for_failure(self):
        target = self.write_target(BASIC.replace("runner.model = build_model()", "raise ValueError('build failed')"))
        output = self.root / "evidence.json"
        result = subprocess.run(
            [sys.executable, "-B", str(SCRIPT), str(target), "--output", str(output), "--quiet"],
            cwd=self.root, capture_output=True, text=True, timeout=30,
            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
        )
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertEqual(json.loads(output.read_text(encoding="utf-8"))["outcome"], "run_failed_with_evidence")


if __name__ == "__main__":
    unittest.main()
