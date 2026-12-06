# Walkthrough demo (about 3 minutes)

Record the screen with the terminal and the editor side by side. Docker must be running.

1. **Problem and idea (20 s).** Open `README.md` on GitHub. "A generator only proposes text;
   deterministic code decides what is valid."
2. **A generation record (30 s).** Open `generations/click-option-conflicts/`: `spec.toml`
   (axis, new names), `instruction.md`, `edits.txt` (SEARCH/REPLACE), `test_feature.py`.
3. **Run the factory end to end (60 s).**
   ```bash
   python -m factory all --only click-option-conflicts
   ```
   Point at the log: container check (base, oracle, mutants), `ACCEPTED f2p=12 p2p=2434
   mutation=9/9`, then `harbor nop reward=0.0` and `harbor oracle reward=1.0`.
4. **The package (30 s).** Open `tasks/click-option-conflicts/`: `task.toml` with the 40-char
   `base_commit`, `solution/solution.patch`, `tests/fail_to_pass.json`,
   `tests/pass_to_pass.json`, `tests/test.sh`.
5. **The gates catching problems (30 s).** Open `evidence_rejections/`: the mutation gate
   rejecting docstring-only mutants, and the "feature test passes without the feature" gate.
6. **Results (10 s).** Open `evidence/REPORT.md`: 5 tasks, 5 axes, nop 0.0 and oracle 1.0 for all.
