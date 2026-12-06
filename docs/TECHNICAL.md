# Technical explanation

Team Code Rebels. Innodata AI Hackathon, Track 1: Coding Task Factory.

## 1. What the factory does

The factory turns one repository at one fixed commit into Harbor 0.25 task packages for
evaluating AI coding agents. Each package asks for a realistic feature, ships a reference
implementation as a patch, and carries hidden tests that prove the feature exists and that
nothing else broke.

The design rule is simple: **a generator may only propose text; code decides what is valid.**
A model (or coding agent) writes a *generation record*: an instruction, source edits and
feature tests. Everything that makes a task trustworthy is deterministic code that a judge can
rerun without any model or API key.

```
generation record ──► novelty + spec gates ──► worktree at base commit ──► git diff = solution.patch
  (generator)                                                                  │
                                                     one --network none container
                                                     ├─ base run   (feature tests must FAIL)
                                                     ├─ oracle run (feature tests must PASS,
                                                     │              existing suite must PASS)
                                                     └─ mutants    (feature tests must KILL)
                                                                   │
                            derive fail_to_pass / pass_to_pass ◄───┘
                                                                   │
                                     package Harbor task ──► harbor run -a nop    (expect 0.0)
                                                         └─► harbor run -a oracle (expect 1.0)
```

## 2. Repository and starting commit

- `pallets/click`, release tag **8.5.1**, commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`
  (5 Nov 2026). A release tag is the most stable recent point.
- The environment Dockerfile fetches exactly that commit, asserts `HEAD` equals it, installs
  Click in editable mode with pytest 8.4.2, and **runs the existing suite during the build**.
  If the starting point is not green the image does not build, so no task can start from a
  broken or modified repository.
- The suite is run the way the project configures it (`addopts = -m 'not stress'`): 2,434
  passing tests, 24 skipped, 1 xfail, 31,000 stress-parametrisations deselected by the project.

Why Click over zod or jsoncpp: pure Python with no runtime dependencies, so builds are fast
and hermetic; a 33-second suite makes three suite runs plus mutants per task affordable on a
6 GB laptop; and its public surface (types, options, groups, help, errors) offers many
genuinely different feature axes.

## 3. Pipeline stages

| stage | module | gate (a record is rejected if it fails) |
|---|---|---|
| Load + variation guard | `records.py`, `variation.py` | every task uses a different variation axis; summary token-Jaccard between any two tasks ≤ 0.35; no shared new identifiers |
| Novelty | `repo.py` | each declared new identifier is absent at the base commit **and** on upstream `main` (`git grep`), so the feature does not already exist upstream |
| Spec coverage | `pipeline.py` | every new identifier the tests rely on is named in `instruction.md` (the solver only sees that file) |
| Reference implementation | `repo.py` | SEARCH/REPLACE edits apply exactly once each, only under `src/` (a solution may not touch tests), every edited Python file still parses; the patch is produced by `git diff`, never written by the model |
| Container check | `templates/check_in_container.sh` | base run: no feature test passes without the feature. Oracle run: every feature test passes, no previously passing test breaks (unless the record is declared a behaviour change) |
| Mutation testing | `mutate.py`, `templates/run_mutants.py` | mutants made only on lines the patch adds (comparison boundaries, `and`/`or`, `True`/`False`, `in`/`not in`, integer constants, negated conditions, dropped `raise`, `return None`); mutation score ≥ 0.80 |
| Packaging | `pipeline.py` | writes the Harbor layout; `fail_to_pass.json` / `pass_to_pass.json` are **derived from the runs**, not declared |
| Harbor matrix | `harbor_check.py` | `harbor run -a nop` must give 0.0 and `harbor run -a oracle` must give 1.0 |

### Deriving the test lists

- `fail_to_pass` = feature tests that are not passing on the base commit and pass with the
  reference patch.
- `pass_to_pass` = existing tests that pass both before and after the patch. For a declared
  behaviour change, existing tests whose expectation the change alters are excluded and listed
  in the report for review.

### Grading (inside the Harbor verifier)

`tests/test.sh` restores the original `tests/` directory from the base commit (so a solver cannot
weaken existing tests), copies the hidden feature tests in, runs the full suite once and calls
`tests/grade.py`, which applies the official rule: any `pass_to_pass` failure gives 0.0, otherwise
the reward is the share of `fail_to_pass` tests that pass. A missing or skipped test counts as not
passed. `reward.txt` is written first as 0 and rewritten on every path, so a solver cannot plant a
reward. `--continue-on-collection-errors` keeps partial solutions gradable.

## 4. Task variation strategy

Variation is enforced, not hoped for. Each record names one of six axes, and the guard allows
each axis once per batch:

| axis | what changes | sample task |
|---|---|---|
| `new-type` | a new parameter type with parsing and validation rules | `click-duration-type` |
| `param-interaction` | a rule relating several parameters of one command | `click-option-conflicts` |
| `command-dispatch` | how a group resolves and lists subcommands | `click-command-aliases` |
| `error-behaviour` | a change to existing behaviour | `click-choice-suggestions` |
| `help-rendering` | how `--help` is organised | `click-help-sections` |
| `io-utility` | reserved for the next batch | |

The five tasks touch different code paths (`types.py` conversion, `Command.parse_args`,
`Group.add_command`/`get_command`/`resolve_command`, `Choice` error messages,
`Command.format_options`), test different kinds of behaviour (value parsing, cross-option rules,
dispatch and context naming, message wording, layout), and include both new features and a
deliberate change of existing behaviour.

## 5. Generation and models (declaration)

The generation record format is the only interface between a generator and the factory.
Two backends are implemented:

- **agent backend (used for the submitted samples).** The five records in `generations/`
  were written by the Claude Code coding agent (model: Claude Opus 5.5) working against the
  base commit, following the record contract. Each record's `spec.toml` carries
  `generator = "claude-code (Claude Opus 5.5), agent backend"`. Everything after the record,
  including the solution patch, test lists, packaging and all validation, was produced by the
  factory code in this repository.
- **openrouter backend (`factory/generate.py`).** A two-call pipeline for any chat model:
  `propose` lists the public API of the repository (AST inventory) and asks for twice as many
  candidates as needed, then keeps a diverse subset (one per axis, low summary overlap);
  `implement` sends the chosen proposal and the relevant source files and asks for the four
  record files. A rejected record can be sent back with the factory's rejection reasons
  (`--feedback`). This backend is implemented but **was not exercised for the submitted
  samples** (we did not have an API key cleared for this project during the event); its output
  goes through exactly the same gates.

Tools used: Harbor 0.25.0, Docker 29.6, Git, Python 3.12, pytest 8.4.2, Claude Code.

## 6. Assumptions

- The task container has network access only while building (to fetch the commit and pytest).
  The factory's own validation container runs with `--network none`, and no test needs the
  network or credentials.
- `pass_to_pass` is the full existing default suite, not a sample; it costs about 30 seconds per
  run and gives the strongest regression protection.
- The hidden feature tests use Click's own `runner` fixture from `tests/conftest.py`.

## 7. Failure cases and manual fixes

These are recorded honestly as validation evidence (copies in `evidence_rejections/`).

1. **Full suite ran 33k tests (pipeline fix).** The first container check forced
   `-o addopts=""` and so disabled Click's own `-m 'not stress'` filter: one run took over
   10 minutes. Fix: run pytest with the project's configuration (2,459 collected, 33 s).
2. **Mutation gate rejected `click-duration-type` v1 (pipeline fix).** Score 12/16 = 0.75.
   All four survivors were edits inside a docstring, so they were equivalent mutants, not weak
   tests. Fix: `mutate.string_lines()` excludes lines of multi-line string literals. The same
   record then scored 15/16. The rejection is kept in
   `evidence_rejections/click-duration-type-v1/`.
3. **Container checks cut short by memory (infrastructure).** `click-choice-suggestions` and
   `click-command-aliases` v1 were built while a Harbor job ran in parallel on a Docker VM with
   1.4 GB of memory. Both containers stopped after the base run, so there was no oracle run and
   the gate rejected them (0 fail_to_pass, 0 mutants). Fix: run container checks one at a time,
   and the pipeline now names this failure explicitly ("container check did not complete").
   Evidence: `evidence_rejections/*-v1/`.
4. **Non-discriminating feature test (record fix), `click-help-sections` v1.** The gate
   *"no feature test may pass on the base commit"* caught `test_ungrouped_help_is_unchanged`,
   which checks behaviour that already exists. That guarantee belongs to `pass_to_pass` (the
   existing help tests), so the test was removed from the record. v2 accepted.
5. **Non-discriminating feature test (record fix), `click-choice-suggestions` v2.** Same gate,
   same cause: `test_no_close_match_keeps_the_old_message` passes before the change. Removed;
   v3 accepted. Evidence: `evidence_rejections/click-choice-suggestions-v2/`.

All fixes were made to the generation record or to the factory code, then the factory was rerun.

No generated task output was edited by hand after packaging; every file under `tasks/` is
written by `python -m factory build`.
