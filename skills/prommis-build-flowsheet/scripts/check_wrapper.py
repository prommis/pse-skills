#!/usr/bin/env python3
"""Check the current runner structure without importing or running the flowsheet.

This checks the generated single-runner pattern and follows local helpers that
receive the runner. Dynamic setup is reported as unverified. It does not prove
execution order, model validity, or solver success.
"""

from __future__ import annotations

import argparse
import ast
from pathlib import Path
import sys
from typing import Sequence


class WrapperValidationError(ValueError):
    """A required part of the generated wrapper is missing or inconsistent."""


def _nodes(node):
    """Visit expressions and statements, excluding nested definitions."""
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
        return
    yield node
    for child in ast.iter_child_nodes(node):
        if not isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            yield from _nodes(child)


def _assignments(node):
    if isinstance(node, ast.Assign):
        return node.targets, node.value
    if isinstance(node, ast.AnnAssign):
        return [node.target], node.value
    return [], None


def _qualified(node, imports):
    if isinstance(node, ast.Name):
        return imports.get(node.id, node.id)
    if isinstance(node, ast.Attribute):
        return _qualified(node.value, imports) + "." + node.attr
    return ""


def _main_guard(node):
    if not isinstance(node, ast.If):
        return False
    test = node.test
    if not (isinstance(test, ast.Compare) and len(test.ops) == 1
            and isinstance(test.ops[0], ast.Eq) and len(test.comparators) == 1):
        return False
    values = (test.left, test.comparators[0])
    return (any(isinstance(v, ast.Name) and v.id == "__name__" for v in values)
            and any(isinstance(v, ast.Constant) and v.value == "__main__" for v in values))


def _standard_steps():
    try:
        from idaes_fi import Steps
    except ImportError as error:
        raise WrapperValidationError(
            "Cannot verify Steps constants. Use an interpreter with the current idaes_fi API."
        ) from error
    return {name: value for name, value in vars(Steps).items()
            if not name.startswith("_") and isinstance(value, str)}


def validate_source(source: str, filename: str, step_constants: dict[str, str] | None = None) -> list[str]:
    """Return verification limitations, or raise for a missing/inconsistent structure.

    step_constants optionally supplies the installed Steps attribute/value mapping
    for callers testing without the modeling packages. Custom string names are valid.
    """
    try:
        tree = ast.parse(source, filename=filename)
    except SyntaxError as error:
        raise WrapperValidationError(
            f"Python syntax error at line {error.lineno}: {error.msg}"
        ) from error

    imports, constants, functions = {}, {}, {}
    for node in tree.body:
        if isinstance(node, ast.ImportFrom):
            if (node.module or "").startswith("idaes_fi.structfs"):
                raise WrapperValidationError("Legacy structfs import. Use the current idaes_fi runner API.")
            for item in node.names:
                imports[item.asname or item.name] = f"{node.module}.{item.name}"
        elif isinstance(node, ast.Import):
            for item in node.names:
                imports[item.asname or item.name.split(".")[0]] = item.name if item.asname else item.name.split(".")[0]
        elif isinstance(node, ast.FunctionDef):
            functions[node.name] = node
        targets, value = _assignments(node)
        for target in targets:
            if isinstance(target, ast.Name) and value is not None:
                constants[target.id] = value

    warnings = []

    def resolve(node, seen=frozenset()):
        if isinstance(node, ast.Name) and node.id in constants and node.id not in seen:
            return resolve(constants[node.id], seen | {node.id})
        return node

    def step_name(node):
        nonlocal step_constants
        node = resolve(node)
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return node.value
        if isinstance(node, ast.Attribute) and _qualified(node.value, imports) in {
            "idaes_fi.Steps", "idaes_fi.common.Steps", "idaes_fi.api.Steps"
        }:
            if step_constants is None:
                step_constants = _standard_steps()
            if node.attr not in step_constants:
                raise WrapperValidationError(f"Unknown installed Steps constant: {node.attr}")
            return step_constants[node.attr]
        return None

    runners = []
    for node in tree.body:
        targets, value = _assignments(node)
        if isinstance(value, ast.Call) and _qualified(value.func, imports) in {
            "idaes_fi.FlowsheetRunner", "idaes_fi.api.FlowsheetRunner"
        }:
            names = [t.id for t in targets if isinstance(t, ast.Name)]
            if len(names) != 1:
                raise WrapperValidationError("Assign the generated runner to one module-level name.")
            runners.append((names[0], value, node.lineno))
    if len(runners) != 1:
        raise WrapperValidationError(
            f"This checker expects one module-level runner in a generated file, found {len(runners)}. "
            "Other layouts require separate verification."
        )
    runner_name, constructor, runner_line = runners[0]
    steps_node = next((k.value for k in constructor.keywords if k.arg == "steps"), None)
    if steps_node is None and constructor.args:
        steps_node = constructor.args[0]
    if steps_node is None:
        raise WrapperValidationError("FlowsheetRunner must declare explicit steps.")
    steps_node = resolve(steps_node)
    declared = None
    if isinstance(steps_node, (ast.Tuple, ast.List)):
        declared = [step_name(item) for item in steps_node.elts]
        if not declared:
            raise WrapperValidationError("The generated wrapper must declare at least one step.")
        if None in declared:
            warnings.append("Some declared step names are dynamic and could not be verified.")
    else:
        warnings.append("The declared step sequence is dynamic and could not be verified.")

    registration = []
    guards = []
    for node in tree.body:
        targets, value = _assignments(node)
        for target in targets:
            if (isinstance(target, ast.Attribute) and target.attr == "main"
                    and isinstance(target.value, ast.Name) and target.value.id == runner_name):
                registration.append((value, node.lineno))
        if _main_guard(node):
            # Only the true branch is the script entry point.
            for statement in node.body:
                for child in _nodes(statement):
                    if (isinstance(child, ast.Call) and isinstance(child.func, ast.Attribute)
                            and isinstance(child.func.value, ast.Name)
                            and child.func.value.id == runner_name
                            and child.func.attr == "run_flowsheet"):
                        guards.append(node.lineno)
    if len(registration) != 1:
        raise WrapperValidationError(f"Assign {runner_name}.main once at module level.")
    entry, registration_line = registration[0]
    if not guards:
        raise WrapperValidationError(f'__main__ guard must call {runner_name}.run_flowsheet().')
    if runner_line >= registration_line or registration_line >= min(guards):
        raise WrapperValidationError("Create and register the runner before the script entry point.")
    if not isinstance(entry, ast.Name) or entry.id not in functions:
        raise WrapperValidationError("Cannot statically verify runner.main. Use a module-level function or verify it separately.")
    main_function = functions[entry.id]
    if main_function.lineno >= registration_line:
        raise WrapperValidationError("Define the main function before assigning it to the runner.")
    parameters = main_function.args.posonlyargs + main_function.args.args
    if not parameters:
        raise WrapperValidationError("The main function must accept the runner as its first positional argument.")

    visited, begun = set(), set()
    model_assigned = False
    uncertain_helpers = False
    dynamic_steps = False

    def inspect_function(function, aliases):
        nonlocal model_assigned, uncertain_helpers, dynamic_steps
        key = (function.name, tuple(sorted(aliases)))
        if key in visited:
            return
        visited.add(key)
        aliases = set(aliases)
        nodes = [child for statement in function.body for child in _nodes(statement)]
        for node in nodes:
            targets, value = _assignments(node)
            for target in targets:
                if isinstance(target, ast.Name) and isinstance(value, ast.Name) and value.id in aliases:
                    aliases.add(target.id)
                if (value is not None and isinstance(target, ast.Attribute) and target.attr == "model"
                        and isinstance(target.value, ast.Name) and target.value.id in aliases):
                    model_assigned = True
            if not isinstance(node, ast.Call):
                continue
            method = node.func
            if (isinstance(method, ast.Attribute) and isinstance(method.value, ast.Name)
                    and method.value.id in aliases):
                if method.attr in {"step", "run_steps"}:
                    raise WrapperValidationError(f"Legacy runner method {method.attr}. Use step_begin and run_flowsheet.")
                if method.attr == "step_begin":
                    argument = node.args[0] if node.args else next((k.value for k in node.keywords if k.arg == "name"), None)
                    if argument is None:
                        raise WrapperValidationError("step_begin requires a step name.")
                    name = step_name(argument)
                    if name is None:
                        dynamic_steps = True
                    else:
                        begun.add(name)
            helper = functions.get(method.id) if isinstance(method, ast.Name) else None
            passed = [arg for arg in node.args] + [k.value for k in node.keywords]
            passes_runner = any(isinstance(arg, ast.Name) and arg.id in aliases for arg in passed)
            if helper is not None:
                params = helper.args.posonlyargs + helper.args.args
                helper_aliases = {runner_name} - {param.arg for param in params}
                for param, arg in zip(params, node.args):
                    if isinstance(arg, ast.Name) and arg.id in aliases:
                        helper_aliases.add(param.arg)
                for keyword in node.keywords:
                    if keyword.arg and isinstance(keyword.value, ast.Name) and keyword.value.id in aliases:
                        helper_aliases.add(keyword.arg)
                inspect_function(helper, helper_aliases)
            elif passes_runner:
                uncertain_helpers = True

    inspect_function(main_function, {runner_name, parameters[0].arg})
    if uncertain_helpers:
        warnings.append("Runner use in external or dynamic helpers requires runtime verification.")
    if dynamic_steps:
        warnings.append("Dynamic step_begin names require runtime verification.")
    if not model_assigned:
        if uncertain_helpers:
            warnings.append("Model assignment could not be verified in the inspected functions.")
        else:
            raise WrapperValidationError("Missing runner.model assignment in main or its reachable local helpers.")
    if not begun and not dynamic_steps and not uncertain_helpers:
        raise WrapperValidationError("Missing step_begin call in main or its reachable local helpers.")
    if declared is not None:
        known = set(declared) - {None}
        undeclared = begun - known
        if undeclared and None not in declared:
            raise WrapperValidationError("Started steps missing from runner.steps: " + ", ".join(sorted(undeclared)))
        unused = known - begun
        if unused:
            if dynamic_steps or uncertain_helpers:
                warnings.append("Could not confirm step_begin calls for: " + ", ".join(sorted(unused)))
            else:
                raise WrapperValidationError("Declared steps without reachable step_begin calls: " + ", ".join(sorted(unused)))
    return warnings


def validate_file(path: Path) -> list[str]:
    try:
        source = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as error:
        raise WrapperValidationError(f"Cannot read {path}: {error}") from error
    return validate_source(source, str(path))


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, help="Generated Python flowsheet")
    args = parser.parse_args(argv)
    try:
        warnings = validate_file(args.file)
    except WrapperValidationError as error:
        print(f"Wrapper validation failed: {error}", file=sys.stderr)
        return 1
    for warning in warnings:
        print(f"Unverified: {warning}")
    if warnings:
        print("Wrapper validation incomplete. Resolve the unverified items or check them at runtime.")
        return 2
    print(f"Static wrapper checks passed: {args.file}")
    print("The flowsheet was not executed. Step ordering, model state, and solver results need runtime checks.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
