"""Slides that follow the official Innodata IDEA SUBMISSION template order (10 slides)."""


def slides(g):
    accepted, summary, f2p_total, killed, mutants, p2p, harbor_ok, harbor_runs, variation, rows_fn, REPO_URL = (
        g["accepted"], g["summary"], g["f2p_total"], g["killed"], g["mutants"], g["p2p"],
        g["harbor_ok"], g["harbor_runs"], g["variation"], g["rows"], g["REPO_URL"])
    rows = rows_fn()
    return f"""
<section class="title">
  <div class=kicker>Innodata AI Hackathon 2026 · Idea submission</div>
  <h1>innodata-task-factory</h1>
  <table class=meta>
    <tr><td>Team name</td><td>Code Rebels</td></tr>
    <tr><td>Problem statement</td><td>Track 1: Coding Task Factory. Build one reusable strategy that turns a supplied
      repository into realistic, testable feature-development tasks for evaluating AI coding systems.</td></tr>
    <tr><td>Team leader</td><td>Mohammed Amaan Khan · <a href="https://amaankhan.xyz/">amaankhan.xyz</a></td></tr>
    <tr><td>Members</td><td>Nadeem Ahmad · Priyanshu Singh · Arslan Alam</td></tr>
  </table>
  <div class=link><a href="{REPO_URL}">{REPO_URL}</a><br><a href="https://youtu.be/GAj8rNxpC6M">Demo video: youtu.be/GAj8rNxpC6M</a><br><a href="https://amaankhan.xyz/">amaankhan.xyz</a> · team leader portfolio</div>
</section>

<section>
  <h2>Brief about the idea</h2>
  <p class=big>A factory that takes <b>pallets/click at release 8.5.1</b> and produces Harbor 0.25 task packages:
  a requirement, a reference patch, hidden feature tests and a regression list, all proven valid.</p>
  <div class=cols>
    <div><h3>One rule</h3><p>The generator (a coding agent or any LLM) only proposes text. Deterministic code
    decides what is valid. The patch comes from <code>git diff</code>; test lists are measured from real runs.</p></div>
    <div><h3>Proven, not assumed</h3><p>Each task fails without the feature, passes with it, keeps all {p2p:,}
    existing tests green, survives mutation testing and scores 0.0 / 1.0 in Harbor.</p></div>
    <div><h3>Delivered</h3><p>{len(accepted)} accepted tasks on {len(accepted)} different axes, {harbor_ok}/{harbor_runs} Harbor runs as
    expected, {f2p_total} hidden tests, {killed}/{mutants} mutants killed.</p></div>
  </div>
</section>

<section>
  <h2>Opportunity and USP</h2>
  <div class=cols>
    <div><h3>How is it different?</h3><p>Most generators trust the model's own tests and solution. Ours never does:
    the model cannot write the patch, declare the test lists, or skip a gate.</p></div>
    <div><h3>How does it solve the problem?</h3><p>Eight automatic gates turn the usual failure modes
    (tests that pass anyway, broken regressions, duplicate ideas, existing features) into hard rejections.</p></div>
    <div><h3>USP</h3><p><b>Mutation-tested hidden tests</b>, an enforced variation guard, novelty checked against
    upstream <code>main</code>, a tamper-proof verifier, and every rejection kept as evidence.</p></div>
  </div>
</section>

<section>
  <h2>Features</h2>
  <div class=feat>
    <div><b>Variation guard</b><span>one axis per task, summary overlap ≤ 0.35 (measured max {variation['max_pair_jaccard']})</span></div>
    <div><b>Novelty gate</b><span>new names absent at the base commit and upstream main</span></div>
    <div><b>Spec coverage</b><span>every name the tests need appears in instruction.md</span></div>
    <div><b>Patch by git</b><span>SEARCH/REPLACE edits on a clean worktree, src/ only</span></div>
    <div><b>Offline container check</b><span>base must fail, oracle must pass, --network none</span></div>
    <div><b>Derived F2P / P2P</b><span>test lists measured from real runs, SWE-bench style</span></div>
    <div><b>Mutation testing</b><span>≥ 80% of mutants of the reference must be killed</span></div>
    <div><b>Harbor matrix</b><span>nop = 0.0 and oracle = 1.0 for every package</span></div>
    <div><b>Tamper-proof verifier</b><span>restores original tests, always rewrites reward.txt</span></div>
    <div><b>Evidence by default</b><span>logs, mutants, Harbor results, REPORT.md, rejections</span></div>
  </div>
</section>

<section>
  <h2>Process flow</h2>
  <div class=flow>
    <div class=box><b>1 · Record</b><br>instruction.md<br>edits.txt<br>test_feature.py<br>spec.toml</div>
    <div class=arrow>→</div>
    <div class=box><b>2 · Gates</b><br>variation<br>novelty<br>spec coverage<br>edits apply</div>
    <div class=arrow>→</div>
    <div class=box><b>3 · Container</b><br>base run: FAIL<br>oracle run: PASS<br>mutants: KILLED</div>
    <div class=arrow>→</div>
    <div class=box><b>4 · Package</b><br>derive F2P / P2P<br>write Harbor layout</div>
    <div class=arrow>→</div>
    <div class=box><b>5 · Harbor</b><br>nop = 0.0<br>oracle = 1.0<br>REPORT.md</div>
  </div>
  <p class=note>Any failed check rejects the record with a reason; the reason can be fed back to the generator for another attempt.</p>
</section>

<section>
  <h2>Interface (command line and report)</h2>
  <div class=cols2>
    <pre class=term><span class=pb>$</span> ./run.sh
<span class=pm>[factory]</span> repository pallets/click at cf19179e
<span class=pm>[factory]</span> click-option-conflicts: container check
          (base, oracle, 9 mutants)
<span class=pm>[factory]</span> click-option-conflicts: <span class=pg>ACCEPTED</span>
          f2p=12 p2p=2434 mutation=9/9
<span class=pm>[factory]</span> harbor nop    reward=0.0 <span class=pg>ok</span>
<span class=pm>[factory]</span> harbor oracle reward=1.0 <span class=pg>ok</span>
<span class=pm>[factory]</span> wrote evidence/REPORT.md</pre>
    <div><h3>Commands</h3><p><code>python -m factory build</code> records to packages<br>
    <code>python -m factory harbor</code> nop / oracle matrix<br>
    <code>python -m factory report</code> evidence/REPORT.md<br>
    <code>python -m factory all --only &lt;task&gt;</code><br><br>
    <h3>Outputs</h3>tasks/&lt;id&gt;/ Harbor packages · evidence/&lt;id&gt;/ logs, mutants, Harbor results ·
    evidence_rejections/ failure cases</p></div>
  </div>
</section>

<section>
  <h2>Architecture</h2>
  <div class=arch>
    <div class=lane><b>Generators</b><span>agent backend (Claude Code)</span><span>openrouter backend (any LLM)</span></div>
    <div class=arrow>→</div>
    <div class=lane><b>factory/ (Python)</b><span>records.py · variation.py</span><span>repo.py (worktrees, novelty)</span><span>mutate.py</span><span>pipeline.py · report.py</span></div>
    <div class=arrow>→</div>
    <div class=lane><b>Docker</b><span>tf-click image at cf19179e</span><span>check_in_container.sh</span><span>run_mutants.py</span></div>
    <div class=arrow>→</div>
    <div class=lane><b>Harbor 0.25</b><span>environment/Dockerfile</span><span>solution/solve.sh + patch</span><span>tests/test.sh + grade.py</span></div>
  </div>
  <p class=note>Grading rule (tests/grade.py): any pass_to_pass failure gives 0.0; otherwise reward = share of fail_to_pass tests passing.</p>
</section>

<section>
  <h2>Technologies</h2>
  <div class=cols>
    <div><h3>Pipeline</h3><p>Python 3.12 · Git worktrees and git diff · AST-based mutation and string-literal filtering · TOML records</p></div>
    <div><h3>Execution</h3><p>Docker (python:3.12-alpine) · <a href="https://www.harborframework.com/">Harbor 0.25.0</a> · pytest 8.4.2 with JUnit XML · network-less validation containers</p></div>
    <div><h3>Models</h3><p>Claude Code (Claude Opus 5.5) as the generator agent for the samples · OpenAI-compatible backend via OpenRouter for any model</p></div>
  </div>
  <p class=note>Starting repository: <a href="https://github.com/pallets/click/tree/8.5.1">pallets/click 8.5.1</a>, commit cf19179e8e2fd54c601378cec9e0d21bb12b6fb1 (BSD-3-Clause).</p>
</section>

<section>
  <h2>Estimated implementation cost</h2>
  <div class=cols>
    <div><h3>Validation: free</h3><p>Open-source stack only. One task: about 2 minutes of container checks and 2 Harbor runs of about 1 to 3 minutes on a 2-core laptop.</p></div>
    <div><h3>Generation: small</h3><p>One record is two model calls (propose, implement). Rejections cost one extra call with the factory's reasons.</p></div>
    <div><h3>Scales out</h3><p>Tasks are independent, so the factory parallelises per task on any Docker host or CI runner.</p></div>
  </div>
</section>

<section>
  <h2>Results and deliverables</h2>
  <div class=kpis>
    <div><span>{len(accepted)}/{len(summary)}</span>tasks accepted</div>
    <div><span>{harbor_ok}/{harbor_runs}</span>Harbor runs as expected</div>
    <div><span>{f2p_total}</span>hidden feature tests</div>
    <div><span>{p2p:,}</span>regression tests per task</div>
    <div><span>{killed}/{mutants}</span>mutants killed</div>
  </div>
  <table>
    <tr><th>task</th><th>axis</th><th>F2P</th><th>P2P</th><th>mutants killed</th><th>nop</th><th>oracle</th><th></th></tr>
    {rows}
  </table>
  <p class=note>Runnable source · sample task packages · validation evidence (logs, mutation, failure cases) · docs/TECHNICAL.md · walkthrough video<br>Code: <a href="{REPO_URL}">{REPO_URL}</a> · Demo video: <a href="https://youtu.be/GAj8rNxpC6M">youtu.be/GAj8rNxpC6M</a> · Leader portfolio: <a href="https://amaankhan.xyz/">amaankhan.xyz</a> · Report: <a href="{REPO_URL}/blob/main/evidence/REPORT.md">evidence/REPORT.md</a> · Docs: <a href="{REPO_URL}/blob/main/docs/TECHNICAL.md">docs/TECHNICAL.md</a></p>
</section>
"""
