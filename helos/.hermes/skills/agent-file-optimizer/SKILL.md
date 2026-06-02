# agent-file-optimizer

name: agent-file-optimizer
category: file

# The agent optimizes Helm‑style agent files (Python modules, config files, etc.)
# by running lint, format and static analysis for higher performance and
# maintainability. The skill can be called as a one‑shot or triggered
# automatically by the file‑manager agent.  It returns a summary of the
# changes that were made.

inputs:
  - name: target_path
    type: string
    description: Absolute path to the root directory containing agent files.
  - name: pattern
    type: string
    default: "*.py"
    description: Glob pattern to filter files to optimise (Python by default).
  - name: lint
    type: boolean
    default: true
  - name: format
    type: boolean
    default: true
  - name: static_analysis
    type: boolean
    default: false

outputs:
  - name: summary
    type: string

steps:
  - name: optimise_files
    description: Run linters and formatters on the target directory.
    command: "python $HOME/.hermes/skills/agent-file-optimizer/optimize.py {{target_path}} {{pattern}} {{lint}} {{format}} {{static_analysis}}"

pitfalls: |
  * Requires the relevant Python tooling (`ruff`, `black`, `mypy`, etc.) to be
    installed in the environment. The first run will install dependencies if
    missing.
  * On Windows, file permissions may prevent the script from overwriting the
    files; make sure the current shell has write access.
  * The optimization step rewrites the files in place; a fresh `git add` will
    stage changed files automatically.
