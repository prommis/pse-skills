"""Tests for current-API wrapper checks without executing target flowsheets."""

import importlib.util
from pathlib import Path
import subprocess
import sys

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check_wrapper.py"
SPEC = importlib.util.spec_from_file_location("check_wrapper", SCRIPT)
CHECK = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CHECK)
ERROR = CHECK.WrapperValidationError
STEPS = {"build": "build", "initialize": "initialize"}

VALID = '''from idaes_fi import FlowsheetRunner, Steps
runner = FlowsheetRunner(steps=[Steps.build, "inspect_streams"])

def main(runner):
    runner.step_begin(Steps.build)
    runner.model = model = build_model()
    runner.step_begin("inspect_streams")
    return model

runner.main = main
if __name__ == "__main__":
    model = runner.run_flowsheet()
'''


def validate(source):
    return CHECK.validate_source(source, "generated.py", STEPS)


def test_accepts_standard_and_custom_steps():
    assert validate(VALID) == []


def test_accepts_import_aliases():
    source = VALID.replace("import FlowsheetRunner, Steps", "import FlowsheetRunner as FR, Steps as S")
    source = source.replace("= FlowsheetRunner(", "= FR(").replace("Steps.build", "S.build")
    assert validate(source) == []


def test_accepts_module_import_and_positional_steps():
    source = VALID.replace("from idaes_fi import FlowsheetRunner, Steps", "import idaes_fi as fi")
    source = source.replace("FlowsheetRunner(steps=", "fi.FlowsheetRunner(").replace("Steps.build", "fi.Steps.build")
    assert validate(source) == []


def test_resolves_module_step_list():
    source = VALID.replace('runner = FlowsheetRunner(steps=[Steps.build, "inspect_streams"])',
                           'sequence = [Steps.build, "inspect_streams"]\nrunner = FlowsheetRunner(steps=sequence)')
    assert validate(source) == []


def test_accepts_steps_and_model_in_reachable_helper():
    source = VALID.replace("def main(runner):", "def setup(context):").replace("    runner.", "    context.")
    source = source.replace("runner.main = main", "def main(runner):\n    return setup(context=runner)\n\nrunner.main = main")
    source = source.replace("model = context.run_flowsheet()", "model = runner.run_flowsheet()")
    assert validate(source) == []


def test_repeated_steps_and_conditional_steps_are_not_rejected():
    source = VALID.replace('    runner.step_begin("inspect_streams")',
                           '    if model is not None:\n        runner.step_begin("inspect_streams")\n    runner.step_begin("inspect_streams")')
    assert validate(source) == []


@pytest.mark.parametrize("old,new,message", [
    ('steps=[Steps.build, "inspect_streams"]', '', 'explicit steps'),
    ('steps=[Steps.build, "inspect_streams"]', 'steps=[]', 'at least one'),
    ('Steps.build', 'Steps.bulid', 'Unknown installed Steps'),
    ('steps=[Steps.build, "inspect_streams"]', 'steps=[Steps.build]', 'Started steps missing'),
    ('    runner.step_begin("inspect_streams")\n', '', 'Declared steps without'),
    ('runner.main = main', '', 'Assign runner.main'),
    ('runner.main = main', 'runner.main = missing', 'Cannot statically verify'),
    ('def main(runner):', 'def main():', 'first positional argument'),
    ('    runner.model = model = build_model()', '    model = build_model()', 'Missing runner.model'),
    ('    model = runner.run_flowsheet()', '    pass', '__main__ guard'),
    ('    model = runner.run_flowsheet()', '    model = runner.run_steps()', '__main__ guard'),
    ('from idaes_fi import', 'from idaes_fi.structfs.fsrunner import', 'Legacy structfs'),
    ('    runner.step_begin(Steps.build)', '    runner.step_begin()', 'requires a step name'),
])
def test_rejects_broken_structure(old, new, message):
    with pytest.raises(ERROR, match=message):
        validate(VALID.replace(old, new))


def test_rejects_registration_after_script_execution():
    source = VALID.replace("runner.main = main\n", "") + "\nrunner.main = main\n"
    with pytest.raises(ERROR, match="before the script entry point"):
        validate(source)


def test_ignores_unused_and_nested_helpers():
    source = VALID.replace('    runner.model = model = build_model()',
                           '    def unused():\n        runner.model = build_model()\n    model = build_model()')
    with pytest.raises(ERROR, match="Missing runner.model"):
        validate(source)


def test_ignores_main_call_in_false_branch():
    source = VALID.replace('    model = runner.run_flowsheet()', '    pass\nelse:\n    runner.run_flowsheet()')
    with pytest.raises(ERROR, match="__main__ guard"):
        validate(source)


def test_reports_multiple_runners_as_outside_checker_scope():
    with pytest.raises(ERROR, match="expects one module-level runner"):
        validate(VALID + '\nsecond = FlowsheetRunner(steps=[Steps.build])\n')


def test_dynamic_steps_are_explicitly_unverified():
    source = VALID.replace('steps=[Steps.build, "inspect_streams"]', 'steps=choose_steps()')
    assert any("dynamic" in message for message in validate(source))


def test_external_helper_is_unverified_not_assumed_broken():
    source = VALID[:VALID.index("def main")] + '''def main(runner):
    external_setup(runner)

runner.main = main
if __name__ == "__main__":
    runner.run_flowsheet()
'''
    warnings = validate(source)
    assert any("external" in message for message in warnings)
    assert any("Model assignment" in message for message in warnings)


def test_syntax_error_is_explained():
    with pytest.raises(ERROR, match="Python syntax error"):
        validate("def broken(:")


def test_file_check_does_not_execute_target(tmp_path):
    target = tmp_path / "flowsheet.py"
    marker = tmp_path / "executed.txt"
    target.write_text(f"from pathlib import Path\nPath({str(marker)!r}).write_text('executed')\n" + VALID,
                      encoding="utf-8")
    assert CHECK.validate_file(target) == []
    assert not marker.exists()


def test_cli_exit_codes_and_runtime_limitations(tmp_path):
    target = tmp_path / "flowsheet.py"
    for source, code, expected in [
        (VALID, 0, "not executed"),
        (VALID.replace("runner.main = main", ""), 1, "validation failed"),
        (VALID.replace('steps=[Steps.build, "inspect_streams"]', 'steps=choose_steps()'), 2, "incomplete"),
    ]:
        target.write_text(source, encoding="utf-8")
        result = subprocess.run([sys.executable, "-B", str(SCRIPT), str(target)],
                                capture_output=True, text=True, timeout=30)
        assert result.returncode == code, result.stdout + result.stderr
        assert expected in result.stdout + result.stderr
