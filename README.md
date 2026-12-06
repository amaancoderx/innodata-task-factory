<div align="center">

# Innodata Task Factory

**A repository at a fixed commit in. Harbor-valid feature-development tasks out.**

The generator only proposes text. Deterministic code decides what is valid.

[![Track](https://img.shields.io/badge/Innodata%20AI%20Hackathon-Track%201%3A%20Coding%20Task%20Factory-0b1f3a?style=for-the-badge)](#)
[![Harbor](https://img.shields.io/badge/Harbor-0.25-1d4f8a?style=for-the-badge)](https://www.harborframework.com/)
[![Repo](https://img.shields.io/badge/pallets%2Fclick-8.5.1-3776ab?style=for-the-badge&logo=python&logoColor=white)](https://github.com/pallets/click/tree/8.5.1)
[![License](https://img.shields.io/badge/license-MIT-16a34a?style=for-the-badge)](LICENSE)

[![Tasks](https://img.shields.io/badge/tasks%20accepted-5%2F5-16a34a)](evidence/REPORT.md)
[![Harbor matrix](https://img.shields.io/badge/harbor%20nop%2Foracle-0.0%20%2F%201.0-16a34a)](evidence/harbor_matrix.json)
[![Regression](https://img.shields.io/badge/pass__to__pass-2434%20tests%20per%20task-1d4f8a)](evidence/REPORT.md)
[![Mutation](https://img.shields.io/badge/mutation%20testing-gated%20%E2%89%A5%2080%25-7c3aed)](docs/TECHNICAL.md)

Team **Code Rebels**

</div>

---

## Contents

- [Why this exists](#why-this-exists)
- [Results](#results)
- [The five tasks](#the-five-tasks)
- [How a task earns its place](#how-a-task-earns-its-place)
- [Quick start](#quick-start)
- [Task package layout](#task-package-layout)
- [Repository layout](#repository-layout)
- [Models and tools](#models-and-tools)
- [Documentation](#documentation)

## Why this exists

Benchmarks for AI coding agents need many realistic feature tasks. Generated tasks fail in quiet
ways: tests that pass without the feature, reference solutions that break other code, five
copies of one idea with new names. This factory makes every one of those failures a hard,
automatic rejection, and keeps the rejections as evidence.

## Results

Repository `pallets/click`, release tag `8.5.1`, base commit
`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`. Full table with links: [`evidence/REPORT.md`](evidence/REPORT.md).

<!-- RESULTS:START -->
| task | axis | factory gate | fail_to_pass | pass_to_pass | mutation score | harbor nop | harbor oracle |
|---|---|---|---|---|---|---|---|
| `click-choice-suggestions` | error-behaviour | accepted | 9 | 2434 | 9/10 (0.9) | 0.0 PASS (expected 0.0) | 1.0 PASS (expected 1.0) |
| `click-command-aliases` | command-dispatch | accepted | 11 | 2434 | 15/16 (0.938) | 0.0 PASS (expected 0.0) | 1.0 PASS (expected 1.0) |
| `click-duration-type` | new-type | accepted | 29 | 2434 | 15/16 (0.938) | 0.0 PASS (expected 0.0) | 1.0 PASS (expected 1.0) |
| `click-help-sections` | help-rendering | accepted | 7 | 2434 | 3/3 (1.0) | 0.0 PASS (expected 0.0) | 1.0 PASS (expected 1.0) |
| `click-option-conflicts` | param-interaction | accepted | 12 | 2434 | 9/9 (1.0) | 0.0 PASS (expected 0.0) | 1.0 PASS (expected 1.0) |
<!-- RESULTS:END -->

## The five tasks

Every task uses a different variation axis and touches a different code path.

| Task | Axis | What the agent must build |
|---|---|---|
| [`click-duration-type`](tasks/click-duration-type/instruction.md) | New type | `click.Duration`: parse `90s`, `1h30m`, `2d` into `timedelta`, with inclusive bounds |
| [`click-option-conflicts`](tasks/click-option-conflicts/instruction.md) | Option interaction | `conflicts_with=`: symmetric, explicit values only, checked before the callback |
| [`click-command-aliases`](tasks/click-command-aliases/instruction.md) | Command dispatch | `aliases=`: `ls` resolves to `list`, canonical names, help listing, collision errors |
| [`click-choice-suggestions`](tasks/click-choice-suggestions/instruction.md) | Behaviour change | `Choice` errors say `Did you mean 'green'?`, case-aware, can be switched off |
| [`click-help-sections`](tasks/click-help-sections/instruction.md) | Help rendering | `help_group=`: options rendered under named sections in `--help` |

## How a task earns its place

```
generation record ─► gates ─► worktree at base commit ─► git diff = solution.patch
                                              │
                         one --network none container
                         ├─ base run    feature tests must FAIL
                         ├─ oracle run  feature tests and the full suite must PASS
                         └─ mutants     feature tests must KILL them
                                              │
          fail_to_pass / pass_to_pass derived from the runs ─► Harbor package
                                              │
                    harbor run -a nop = 0.0  and  harbor run -a oracle = 1.0
```

| # | Gate | Rejects a task when |
|---|---|---|
| 1 | Variation | two tasks share an axis or a new identifier, or their summaries overlap (Jaccard > 0.35) |
| 2 | Novelty | a new identifier already exists at the base commit or on upstream `main` |
| 3 | Spec coverage | a new name the tests rely on is missing from `instruction.md` |
| 4 | Implementable | an edit does not apply exactly once, touches anything outside `src/`, or breaks parsing |
| 5 | Discriminating | any hidden test passes without the feature |
| 6 | Correct | the reference fails a hidden test or breaks an existing one |
| 7 | Strict | the hidden tests kill fewer than 80% of mutants of the reference solution |
| 8 | Harbor-valid | `nop` is not 0.0 or `oracle` is not 1.0 |

The solution patch is produced by `git diff`, never written by a model. The test lists are
measured from real runs, never declared. The verifier restores the original tests before
grading, so a solver cannot weaken them.

## Quick start

Needs Python 3.12+, Git and a running Docker daemon.

```bash
git clone https://github.com/amaancoderx/innodata-task-factory
cd innodata-task-factory
./run.sh                       # build every task, run the Harbor matrix, write evidence/REPORT.md
```

Step by step:

```bash
python -m venv .venv && . .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt                   # harbor==0.25.*
python -m factory build                           # generation records to tasks/, evidence/<task>/
python -m factory harbor                          # nop and oracle for every task
python -m factory report                          # evidence/REPORT.md
python -m factory all --only click-help-sections  # one task, every stage
```

Check one package by hand, exactly as the participant guide specifies:

```bash
harbor run -p tasks/click-duration-type -a nop    -k 1 -o out/nop    --no-delete -y   # 0.0
harbor run -p tasks/click-duration-type -a oracle -k 1 -o out/oracle --no-delete -y   # 1.0
```

## Task package layout

```
tasks/click-option-conflicts/
├── instruction.md              the only file the evaluated agent sees
├── task.toml                   repository, base_commit (40 chars), license, counts
├── environment/Dockerfile      fetches the exact commit, asserts HEAD, runs the existing suite
├── solution/solve.sh           git apply /solution/solution.patch
├── solution/solution.patch     reference implementation (from git diff)
└── tests/
    ├── test.sh                 restore original tests, add hidden tests, run suite, grade
    ├── grade.py                0.0 if any pass_to_pass fails, else share of fail_to_pass passing
    ├── fail_to_pass.json       hidden feature tests (derived)
    ├── pass_to_pass.json       2,434 existing tests that must stay green (derived)
    └── feature/test_tf_*.py    hidden feature tests
```

## Repository layout

| Path | Purpose |
|---|---|
| [`factory.toml`](factory.toml) | repository, base commit, runtime and gate thresholds |
| [`factory/pipeline.py`](factory/pipeline.py) | gates, container check, test-list derivation, packaging |
| [`factory/mutate.py`](factory/mutate.py) | mutants on the lines the reference patch adds |
| [`factory/variation.py`](factory/variation.py) | variation guard |
| [`factory/repo.py`](factory/repo.py) | worktrees at the base commit, patch, novelty check |
| [`factory/harbor_check.py`](factory/harbor_check.py) | Harbor nop and oracle matrix |
| [`factory/generate.py`](factory/generate.py) | LLM generator backend (OpenAI-compatible, OpenRouter) |
| [`factory/templates/`](factory/templates) | Dockerfile, verifier, grader, solver, container scripts |
| [`generations/`](generations) | generator output: spec, instruction, edits, hidden tests |
| [`tasks/`](tasks) | Harbor packages written by the factory, never edited by hand |
| [`evidence/`](evidence) | logs, mutation results, Harbor matrix, report |
| [`evidence_rejections/`](evidence_rejections) | every record a gate rejected, kept as failure evidence |

## Models and tools

| Role | Used |
|---|---|
| Generation records for the five sample tasks | Claude Code coding agent, model Claude Opus 5.5 (agent backend) |
| Alternative generator | any chat model via [`factory/generate.py`](factory/generate.py) (implemented, not used for these samples) |
| Validation | Harbor 0.25.0, Docker, Git, pytest 8.4.2, Python 3.12 |

## Documentation

- [`docs/TECHNICAL.md`](docs/TECHNICAL.md): design decisions, assumptions, variation strategy, model declaration, failure cases and fixes
- [`evidence/REPORT.md`](evidence/REPORT.md): validation report
- [`deck/CodeRebels_TaskFactory.pdf`](deck/CodeRebels_TaskFactory.pdf): submission deck (follows the official template)
- [`video/build_video.py`](video/build_video.py): builds the walkthrough video from real pipeline output

<div align="center">

Built by **Team Code Rebels** for the Innodata AI Hackathon 2026.

</div>
