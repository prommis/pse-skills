#!/usr/bin/env python3
#####################################################################################################
# “PrOMMiS” was produced under the DOE Process Optimization and Modeling for Minerals Sustainability
# (“PrOMMiS”) initiative, and is copyright (c) 2023-2026 by the software owners: The Regents of the
# University of California, through Lawrence Berkeley National Laboratory, et al. All rights reserved.
# Please see the files COPYRIGHT.md and LICENSE.md for full copyright and license information.
#####################################################################################################

"""Find public imports using targeted modules or a source-filtered package search.

Imports execute package code. Use a process timeout when calling this script.
Package search covers ordinary Python source, not every dynamic or compiled export.
Use --module for a known module, including exports that source search cannot find.
"""

from __future__ import annotations

import argparse
import contextlib
import importlib
import io
import os
from pathlib import Path
import re
import sys
import tokenize
import warnings

DEFAULT_PACKAGES = ("prommis", "idaes", "watertap", "pyomo", "idaes_fi")
EXCLUDED = {"test", "tests", "testing", "fixture", "fixtures", "examples", "tutorials", "demos"}


def excluded(name):
    return any(part.startswith("_") or part.startswith("test_")
               or part.lower() in EXCLUDED for part in name.split("."))


def source_candidates(package, symbols, notes):
    """Locate likely modules without recursively importing packages."""
    pattern = re.compile(r"\b(?:" + "|".join(re.escape(s) for s in symbols) + r")\b")
    for location in getattr(package, "__path__", []):
        base = Path(location)
        if not base.is_dir():
            notes.append(f"Source directory unavailable: {location}")
            continue
        for directory, folders, files in os.walk(base):
            folders[:] = sorted(f for f in folders if not excluded(f)
                                and not (Path(directory)/f).is_symlink())
            for filename in sorted(files):
                if not filename.endswith(".py"):
                    continue
                path = Path(directory)/filename
                parts = list(path.relative_to(base).with_suffix("").parts)
                if parts[-1] == "__init__":
                    parts.pop()
                module = ".".join([package.__name__, *parts])
                if module == package.__name__ or excluded(module):
                    continue
                try:
                    with tokenize.open(path) as handle:
                        source = handle.read()
                except (OSError, UnicodeError, SyntaxError) as error:
                    notes.append(f"Could not read {module}: {type(error).__name__}: {error}")
                    continue
                if pattern.search(source):
                    yield module


def find_imports(symbols, packages=(), modules=(), max_modules=100):
    """Return verified candidate imports and limitations of this search."""
    symbols = list(dict.fromkeys(symbols))
    matches = {symbol: [] for symbol in symbols}
    notes, loaded, visited = [], {}, set()
    capped = False

    def inspect_module(name):
        nonlocal capped
        if name in visited:
            return loaded.get(name)
        if excluded(name):
            notes.append(f"Skipped private, test, or example namespace: {name}")
            visited.add(name)
            return None
        if len(loaded) >= max_modules:
            if not capped:
                notes.append(f"Reached module limit ({max_modules}). Narrow the scope or raise --max-modules.")
                capped = True
            return None
        visited.add(name)
        loaded[name] = None
        output = io.StringIO()
        try:
            with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    module = importlib.import_module(name)
                    for symbol in symbols:
                        try:
                            obj = getattr(module, symbol)
                        except AttributeError:
                            continue
                        statement = f"from {name} import {symbol}"
                        if statement not in matches[symbol]:
                            matches[symbol].append(statement)
            loaded[name] = module
            return module
        except (Exception, SystemExit) as error:
            notes.append(f"Could not inspect {name}: {type(error).__name__}: {error}")
            return None

    for name in dict.fromkeys(modules):
        inspect_module(name)
    for name in dict.fromkeys(packages):
        package = inspect_module(name)
        if package is None:
            continue
        # An explicit public export is enough for that symbol in this package.
        unresolved = [s for s in symbols if f"from {name} import {s}" not in matches[s]]
        if not unresolved:
            continue
        if not hasattr(package, "__path__"):
            continue
        for candidate in source_candidates(package, unresolved, notes):
            if capped:
                break
            inspect_module(candidate)
    return matches, notes


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("symbols", nargs="+", help="Exact public symbol names")
    parser.add_argument("--module", action="append", default=[], help="Inspect only this module's exports. Repeat as needed.")
    parser.add_argument("--package", action="append", default=[], help="Search this package or subpackage. Repeat as needed.")
    parser.add_argument("--max-modules", type=int, default=100, help="Maximum directly inspected modules per call (default: 100).")
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.max_modules < 1:
        parser.error("--max-modules must be positive")
    if any(not symbol.isidentifier() or symbol.startswith("_") for symbol in args.symbols):
        parser.error("symbols must be public Python identifiers")
    names = args.package + args.module
    if any(not all(part.isidentifier() for part in name.split(".")) for name in names):
        parser.error("module and package names must be dotted Python identifiers")
    packages = args.package or ([] if args.module else list(DEFAULT_PACKAGES))
    matches, notes = find_imports(args.symbols, packages, args.module, args.max_modules)
    for symbol, imports in matches.items():
        print(f"## {symbol}")
        if imports:
            print("\n".join(imports))
        else:
            print("No verified match in the searched scope.")
    for note in notes:
        print(f"Search limitation: {note}", file=sys.stderr)
    if packages:
        print("Source search can miss dynamic or compiled exports. Use --module to verify a known candidate.")
    print("Importing a symbol does not establish model compatibility.")
    if notes:
        return 2
    return 0 if all(matches.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
