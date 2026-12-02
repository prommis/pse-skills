---
name: prommis-help-imports
description: "Finds and verifies imports for PrOMMiS, IDAES, WaterTAP, Pyomo, and Flowsheet Inspector symbols in the selected Python environment. Use for import-path questions, ImportError or ModuleNotFoundError investigations, and targeted import fixes. Not for building a flowsheet or diagnosing solver failures."
metadata:
  author: Tanushree Subramanian
license: LICENSE.md
---

<!--
“PrOMMiS” was produced under the DOE Process Optimization and Modeling for Minerals Sustainability
(“PrOMMiS”) initiative, and is copyright (c) 2023-2026 by the software owners: The Regents of the
University of California, through Lawrence Berkeley National Laboratory, et al. All rights reserved.
Please see the files COPYRIGHT.md and LICENSE.md for full copyright and license information.
-->

# Find or Fix an Import

Answer the import question or make the requested import repair using evidence from the selected environment. Resolve bundled scripts relative to this `SKILL.md`.

## 1. Use the Available Context

Read a supplied error and the relevant imports or symbol uses in the named file. Use its known path directly. Do not ask for context already provided or require a context question for a straightforward lookup.

Distinguish the request:

- "How do I import this?" asks for an import statement and explanation. Naming a file supplies context, not automatic permission to edit.
- "Add this import" or "fix this import error in this file" authorizes a targeted repair when the cause and scope are clear.
- A request to review or propose changes remains read-only.

Reuse the project's selected interpreter. If none is known, use project configuration or the active interpreter and state where verification applies. Investigate another environment only when evidence suggests the project uses it. Do not combine results from different environments as if all imports work together.

## 2. Find and Verify the Candidate

Start with the supplied module path, existing imports, installed public source, or relevant official documentation. Use a known candidate directly before broader discovery. Reuse verification when the environment and package have not changed.

For a known module, batch the requested symbols:

```text
<selected-python> <skill-directory>/scripts/get_imports.py <symbol-a> <symbol-b> --module <module-path>
```

If the module is unknown, search the narrowest plausible package or subpackage:

```text
<selected-python> <skill-directory>/scripts/get_imports.py <symbol-a> <symbol-b> --package <package-path>
```

Repeat `--module` or `--package` for additional relevant scopes. Avoid the default multi-package search when the likely family is known. Use source searches by physical role when the user gives an informal model name, then verify the resulting symbol.

The helper checks public exports and filters Python source before importing candidates. It skips private, test, fixture, and example namespaces. Imports still execute package code, including parent initialization. Run discovery with a tool timeout and do not import the user's flowsheet just to check an import.

Read both candidates and limitations:

- Exit 0 means every requested symbol had a verified import in the inspected scope.
- Exit 1 means at least one symbol had no verified match there.
- Exit 2 means the search encountered an error, excluded scope, or inspection limit. Some reported candidates may still be usable.

Source search can miss dynamic or compiled exports. Verify a known module with `--module` when appropriate. If the module limit is reached, narrow the search before considering `--max-modules`. A limit or timeout does not prove that a symbol is absent. Stop once the request has enough evidence.

## 3. Resolve Ambiguity or Failure

A matching name or successful import does not establish that a model fits the process. Compare candidate definitions, required property packages, supported behavior, and how the symbol is used. Neighboring imports are evidence, not a rule that automatically selects a matching folder.

Prefer a documented public export over an internal implementation path. When aliases expose the same object, do not present them as different physical models. If distinct candidates remain plausible, explain the relevant difference and ask one targeted question.

For failures, inspect the actual exception. Distinguish a missing requested package from a missing dependency inside an installed package, an unavailable symbol, version differences, circular imports, and local files shadowing package names. Investigate only the cause suggested by the evidence. Do not install packages, switch the project's environment, or change model families without authorization.

If verification is unavailable, label a documentation-supported suggestion as unverified in the user's environment. Report what was checked and the next useful action instead of claiming an exhaustive search or hiding errors.

## 4. Answer or Apply the Authorized Fix

For a lookup, show the confirmed import in a code block, the environment where it was checked, and any relevant usage distinction. Do not modify a named file unless editing was requested.

For an authorized repair, inspect existing imports, aliases, and qualified symbol uses first. Avoid duplicate imports and name collisions. Keep the file's grouping and style, and change only the imports or directly affected references required by the repair. Preserve unrelated logic. If the import already exists, investigate the reported error rather than inserting it again.

For exact module-level from-imports, check the edited file without executing it:

```text
<selected-python> <skill-directory>/scripts/verify_file_imports.py "<file.py>" <module> <symbol>
```

For an alias, pass `"<symbol> as <alias>"` as the symbol argument. Append additional module/symbol pairs for a batch. The verifier checks syntax and exact bindings, not package availability or runtime name usage. Inspect qualified imports or conditional import layouts separately instead of rewriting valid code to fit the helper.

Review the diff and confirm that the imported names match their uses. Do not build, initialize, or solve the flowsheet to verify an import repair.

## Report the Result

State the import found or file changed, verification performed, and any unresolved limitation. Separate "the import works" from "the flowsheet runs." Keep explanations short and surface errors that affect the answer. No fixed stage announcements or automatic suggestions for unrelated skills are needed.
