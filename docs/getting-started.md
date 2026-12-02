<!--
“PrOMMiS” was produced under the DOE Process Optimization and Modeling for Minerals Sustainability
(“PrOMMiS”) initiative, and is copyright (c) 2023-2026 by the software owners: The Regents of the
University of California, through Lawrence Berkeley National Laboratory, et al. All rights reserved.
Please see the files COPYRIGHT.md and LICENSE.md for full copyright and license information.
-->

# Getting Started

This guide explains how to install the PSE Agent Skills and prepare the scientific Python environment used to inspect, build, run, and diagnose flowsheets.

Agent Skills and scientific modeling software are separate:

- The Agent Skills provide reusable instructions, templates, and validation utilities to an AI coding agent.
- The scientific Python environment provides the PrOMMiS, IDAES, WaterTAP, Pyomo, Flowsheet Inspector, and solver functionality used by a flowsheet.

Installing an Agent Skill does not install or modify the scientific Python environment.

## 1. Install the Agent Skills

### Requirements

Install a current [Node.js LTS release](https://nodejs.org/) that meets the [skills CLI requirements](https://github.com/vercel-labs/skills#install-a-skill). Node.js includes `npm` and `npx`.

Confirm that the commands are available:

```shell
node --version
npm --version
npx --version
```

If repository access is restricted, use an account with access and configure [Git authentication](https://github.com/vercel-labs/skills/blob/main/docs/commands.md#private-repositories).

### Install all skills

Choose one of the following commands. The `-g` option makes the skills available across projects. Omit it for a project-only installation.

Install all skills globally for every supported agent:

```shell
npx skills add prommis/pse-skills --skill '*' --agent '*' -g
```

Install all skills globally and select the target agents interactively:

```shell
npx skills add prommis/pse-skills --skill '*' -g
```

Install all skills globally for a specific agent:

```shell
npx skills add prommis/pse-skills --skill '*' -g -a <agent-name>
```

For example:

```shell
npx skills add prommis/pse-skills --skill '*' -g -a codex
```

### Install one skill

Install one skill globally for a specific agent:

```shell
npx skills add prommis/pse-skills --skill <skill-name> -g -a <agent-name>
```

Install one skill and select the target agents interactively:

```shell
npx skills add prommis/pse-skills --skill <skill-name> -g
```

For example:

```shell
npx skills add prommis/pse-skills --skill prommis-build-flowsheet -g -a codex
```

Each skill directory is independently installable. Installing one skill does not require cloning the complete PSE Skills repository.

On Windows PowerShell, use `npx.cmd` instead of `npx` if the local script execution policy prevents `npx` from running.

### Verify the installation

List the installed global skills:

```shell
npx skills list -g
```

### Update the installation

Update the currently installed global skills:

```shell
npx skills update -g
```

Rerun the installation command with `--skill '*'` when new skills have been added to the repository. These commands update installed skills from their recorded sources. They do not publish local repository edits.

The CLI can link agent folders to a shared installed copy. This does not by itself mean the installed copy points to a local development checkout. See the [installation methods](https://github.com/vercel-labs/skills/blob/main/docs/commands.md#installation-methods).

## 2. Prepare the Scientific Python Environment

Use an existing compatible project or organization-provided Python environment when available. Select that interpreter in the editor or agent, and activate the same environment in terminals used for verification or execution. No particular environment name is required.

A source checkout of PrOMMiS, IDAES, or WaterTAP is not required for standard use. Install the released Python packages by following the official guide for the framework required by the flowsheet.

### Select the appropriate framework

- Use [PrOMMiS](https://prommis.readthedocs.io/en/stable/getting_started.html) for process systems involving critical minerals, rare-earth elements, and other PrOMMiS models. The standard PrOMMiS installation includes its IDAES and WaterTAP dependencies.
- Use [IDAES](https://idaes-pse.readthedocs.io/en/stable/tutorials/getting_started/) for general process systems engineering flowsheets and IDAES unit models.
- Use [WaterTAP](https://watertap.readthedocs.io/en/stable/getting_started.html) for water treatment, desalination, and WaterTAP unit models.
- Use the [Flowsheet Inspector library](https://github.com/prommis/flowsheet-inspector-lib) for Inspector integration and runtime reporting. Its package name is `idaes-fi` and its Python import is `idaes_fi`. The current [API documentation](https://github.com/prommis/flowsheet-inspector-lib/blob/main/docs/api.md) describes the integration expected by these skills.

Follow the selected project’s official installation guide rather than relying on fixed local paths, environment names, or package versions from this repository. Install the packages needed by the flowsheet and the requested task.

The Inspector README includes a developer installation with editable source and test dependencies. That setup is for library development and is not a prerequisite for installing these skills.

### Install solver extensions

Install a compatible solver when the requested initialization or solve needs one. Reading source, explaining supplied errors, and making source-only edits do not require a solver. PrOMMiS, IDAES, and WaterTAP commonly use the solvers distributed through the IDAES extensions.

After activating the scientific Python environment and installing the selected framework, follow the applicable [IDAES installation instructions](https://idaes-pse.readthedocs.io/en/stable/tutorials/getting_started/) for the operating system.

The standard extensions command is:

```shell
idaes get-extensions
```

Additional platform-specific steps may be required. The official IDAES and WaterTAP installation guides are the source of truth for supported platforms and solver installation.

## 3. Requirements by Skill

Requirements depend on the requested check. Source review and Python syntax checks do not establish that a model can run or solve.

| Skill | Source or explanation work | Runtime verification |
| --- | --- | --- |
| `prommis-change-value` | Review and edit the effective input assignment. Modeling packages are not needed for a source-only edit. | Use the model's environment if execution is requested. A solver is needed only for operations that use one. |
| `prommis-help-imports` | Suggest imports from source or documentation, marking them unverified if they cannot be checked. | Verify imports with the selected Python interpreter and the relevant installed packages. No flowsheet solve is needed. |
| `prommis-wrap` | Add runner integration and check syntax and source preservation against the API documentation. | Runner discovery and execution need the current Inspector library and the model's dependencies. Solving also needs a compatible solver. |
| `prommis-explain-diagnostics` | Explain supplied errors, logs, or source without requiring a fresh run. | The collector needs current Inspector integration and the model's dependencies. Solver requirements depend on the stages being investigated. |
| `prommis-build-flowsheet` | Develop the requested model code and perform applicable source checks. | Construction needs the selected model packages and Inspector for runner checks. Initialization or solving may also need a compatible solver. |

State which checks were completed and which remain unverified. Missing runtime dependencies do not prevent useful source-level work.

## 4. Verify the Scientific Environment

Use the selected Python environment. Run only the checks relevant to the task, reusing successful checks unless the environment changes.

Confirm the interpreter:

```shell
python -c "import sys; print(sys.executable)"
```

Verify Pyomo and IDAES:

```shell
python -c "import pyomo, idaes; print('Pyomo and IDAES are available')"
```

Verify PrOMMiS when needed:

```shell
python -c "import prommis; print('PrOMMiS is available')"
```

Verify WaterTAP when needed:

```shell
python -c "import watertap; print('WaterTAP is available')"
```

Verify the current Inspector API imports and CLI:

```shell
python -c "from idaes_fi import FlowsheetRunner, Steps; print('Inspector API imports are available')"
ifi --help
```

These checks import packages or display help. They do not execute the user's flowsheet or verify solver availability, model construction, or solve success. The `ifi` executable must come from the same environment as the selected Python interpreter.

### Checking a wrapped flowsheet

When runner discovery is relevant, list the steps in a wrapped file:

```shell
ifi flowsheet steps --file "<wrapped-file.py>"
```

Replace the placeholder with the actual file path. This command imports the flowsheet, so its top-level code can run and write files or history. It is not a syntax-only check.

For an authorized model run, use `ifi flowsheet run` with the file, runner, and stopping step appropriate to the task. Consult the [current command documentation](https://github.com/prommis/flowsheet-inspector-lib/blob/main/docs/commands.md) for options. Running a model can write files and history. The `--no-db` option disables run-history reporting, not all possible side effects.

## 5. Troubleshooting

### A package cannot be imported

Check the interpreter used by the failing command:

```shell
python -c "import sys; print(sys.executable)"
```

Compare it with the interpreter selected for the project. Read the full error before installing anything. The cause may be a missing dependency, an unavailable symbol, or a local file shadowing an installed package. If a package is missing, follow its official installation guide in the selected environment.

### `ifi` is unavailable or an old command is suggested

The current CLI uses `ifi`, replacing older `fi-steps` and `fi-run` guidance. Check `ifi --help` in the selected environment. If Python can import `idaes_fi` but the shell cannot find `ifi`, check environment activation and the executable search path. If the API or subcommands differ, compare the installed library with the [current Inspector documentation](https://github.com/prommis/flowsheet-inspector-lib/blob/main/docs/commands.md) before changing packages.

### A solver is unavailable

If the requested operation needs a solver, follow the [IDAES solver installation guidance](https://idaes-pse.readthedocs.io/en/stable/tutorials/getting_started/) for the operating system. Verify it from the same environment used for the flowsheet. Source checks and explanations of existing output can continue without a solve.

### The skill is installed but does not appear in the agent

Check the installation scope used earlier:

```shell
npx skills list -g
```

For a project installation, run `npx skills list` from that project instead. Confirm that the intended agent was selected during installation. If installation is missing, use:

```shell
npx skills add prommis/pse-skills --skill <skill-name> -g -a <agent-name>
```

Omit `-g` for a project installation. Follow the agent's refresh or restart guidance if the installed skill is still not discovered. See the [supported agents and installation paths](https://github.com/vercel-labs/skills/blob/main/docs/agents.md).

## 6. Test Local Skill Changes

For skill development, verify which files the agent actually reads before testing behavior:

1. Identify the installed skill path for the selected agent and scope.
2. If it is a link, inspect its target. A link to `skills/<skill-name>` in this checkout exposes local edits. A link to a separate installed copy does not.
3. If it is a copy, reinstall from the local skill directory after changes, or deliberately configure a direct link supported by the agent and operating system. Preserve existing local edits before replacing an installation.
4. Start a fresh test conversation and confirm the loaded `SKILL.md` path and content match the edited file. If they do not, check for another installation with the same skill name and follow the agent's refresh guidance.

For a local-copy installation, the CLI accepts a directory as its source:

```shell
npx skills add "<repo-path>/skills/<skill-name>" -g -a <agent-name>
```

Do not assume this creates a live link to the checkout. Inspect the installed path and link target. A matching file confirms which instructions are available, but behavior still needs testing.
