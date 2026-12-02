"""Import discovery and verification tests using isolated fake packages."""

import importlib
import importlib.util
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


SEARCH = load("get_imports")
VERIFY = load("verify_file_imports")


@pytest.fixture
def package(tmp_path, monkeypatch):
    root = tmp_path / "pse_import_fixture"
    root.mkdir()
    (root / "__init__.py").write_text("", encoding="utf-8")
    monkeypatch.syspath_prepend(str(tmp_path))
    importlib.invalidate_caches()

    def write(relative, source):
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(source, encoding="utf-8")
        importlib.invalidate_caches()
        return path

    yield write
    for name in list(sys.modules):
        if name == root.name or name.startswith(root.name + "."):
            sys.modules.pop(name, None)


def test_direct_module_batches_classes_and_configuration(package, monkeypatch):
    package("models.py", "class Model: pass\nsettings = {'mode': 'ideal'}\n")
    calls = []
    original = SEARCH.importlib.import_module
    def observed(name):
        calls.append(name)
        return original(name)
    monkeypatch.setattr(SEARCH.importlib, "import_module", observed)
    matches, notes = SEARCH.find_imports(["Model", "settings"], modules=["pse_import_fixture.models"])
    assert not notes
    assert matches["Model"] == ["from pse_import_fixture.models import Model"]
    assert matches["settings"] == ["from pse_import_fixture.models import settings"]
    assert calls == ["pse_import_fixture.models"]


def test_public_export_avoids_unrelated_module(package):
    package("models.py", "class Model: pass\n")
    package("__init__.py", "from .models import Model\n")
    package("unrelated.py", "raise RuntimeError('must not import')\n")
    matches, notes = SEARCH.find_imports(["Model"], packages=["pse_import_fixture"])
    assert matches["Model"] == ["from pse_import_fixture import Model"]
    assert not notes
    assert "pse_import_fixture.unrelated" not in sys.modules


def test_source_search_skips_unrelated_tests_and_examples(package):
    package("models.py", "class Model: pass\n")
    package("unrelated.py", "raise RuntimeError('unrelated')\n")
    for folder in ["tests", "fixtures", "examples", "_private"]:
        package(folder + "/__init__.py", "raise RuntimeError('Model must not be imported here')\n")
    matches, notes = SEARCH.find_imports(["Model"], packages=["pse_import_fixture"])
    assert matches["Model"] == ["from pse_import_fixture.models import Model"]
    assert not notes
    assert "pse_import_fixture.unrelated" not in sys.modules


def test_duplicate_names_remain_distinct_candidates(package):
    package("first.py", "class Model: pass\n")
    package("second.py", "class Model: pass\n")
    matches, notes = SEARCH.find_imports(["Model"], packages=["pse_import_fixture"])
    assert len(matches["Model"]) == 2
    assert not notes


def test_import_failure_is_visible(package):
    package("broken.py", "# Model\nimport absent_pse_dependency_621836\n")
    matches, notes = SEARCH.find_imports(["Model"], packages=["pse_import_fixture"])
    assert not matches["Model"]
    assert any("ModuleNotFoundError" in n and "absent_pse_dependency" in n for n in notes)


def test_missing_symbol_is_not_an_import_failure(package):
    matches, notes = SEARCH.find_imports(["Missing"], modules=["pse_import_fixture"])
    assert not matches["Missing"] and not notes


def test_system_exit_in_import_is_reported(package):
    package("broken.py", "raise SystemExit('cannot load')\n")
    matches, notes = SEARCH.find_imports(["Model"], modules=["pse_import_fixture.broken"])
    assert any("SystemExit" in n for n in notes)


def test_limit_reports_incomplete_search(package):
    package("first.py", "class Model: pass\n")
    package("second.py", "class Model: pass\n")
    matches, notes = SEARCH.find_imports(["Model"], packages=["pse_import_fixture"], max_modules=2)
    assert len(matches["Model"]) == 1
    assert any("module limit" in n for n in notes)


def test_cli_exit_codes(package, capsys):
    package("models.py", "class Model: pass\n")
    assert SEARCH.main(["Model", "--module", "pse_import_fixture.models"]) == 0
    assert SEARCH.main(["Missing", "--module", "pse_import_fixture.models"]) == 1
    assert SEARCH.main(["Model", "--module", "absent_pse_package_621836"]) == 2
    assert "Search limitation" in capsys.readouterr().err


def test_private_namespace_not_imported(package):
    package("tests/__init__.py", "raise RuntimeError('must not import')\n")
    matches, notes = SEARCH.find_imports(["Model"], modules=["pse_import_fixture.tests"])
    assert not matches["Model"]
    assert any("Skipped" in n for n in notes)


@pytest.mark.parametrize("statement,expected", [
    ("from example import Model", "Model"),
    ("from example import Model as M", "Model as M"),
    ("from example import (Model as M, Other)", "Model as M"),
])
def test_verifier_accepts_exact_binding(tmp_path, statement, expected):
    path = tmp_path / "flowsheet.py"
    path.write_text(statement + "\n", encoding="utf-8-sig")
    VERIFY.verify_file_imports(path, [("example", expected)])


@pytest.mark.parametrize("source,expected,message", [
    ("from example import Model as M", "Model", "missing"),
    ("from example import Model", "Model as M", "missing"),
    ("from example import Model\nfrom example import Model", "Model", "duplicated"),
    ("if False:\n    from example import Model", "Model", "missing"),
    ("from example import (", "Model", "syntax"),
])
def test_verifier_rejects_missing_duplicate_or_invalid_binding(tmp_path, source, expected, message):
    path = tmp_path / "flowsheet.py"
    path.write_text(source + "\n", encoding="utf-8")
    with pytest.raises(VERIFY.ImportVerificationError, match=message):
        VERIFY.verify_file_imports(path, [("example", expected)])


def test_verifier_never_executes_target(tmp_path):
    marker = tmp_path / "executed.txt"
    path = tmp_path / "flowsheet.py"
    path.write_text(f"from example import Model\nfrom pathlib import Path\nPath({str(marker)!r}).write_text('ran')\n", encoding="utf-8")
    VERIFY.verify_file_imports(path, [("example", "Model")])
    assert not marker.exists()
