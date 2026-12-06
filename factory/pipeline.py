"""The factory: generation record in, validated Harbor task package (plus evidence) out."""

from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
import time
import tomllib
from dataclasses import asdict, dataclass, field
from pathlib import Path

from . import mutate, repo, variation
from .records import Record

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = Path(__file__).resolve().parent / "templates"
FACTORY_VERSION = "1.0.0"

_spec = importlib.util.spec_from_file_location("tf_grade", TEMPLATES / "grade.py")
grade = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(grade)


def load_config(path: Path = ROOT / "factory.toml") -> dict:
    return tomllib.loads(path.read_text(encoding="utf-8"))


def log(msg: str) -> None:
    print(f"[factory {time.strftime('%H:%M:%S')}] {msg}", flush=True)


@dataclass
class TaskResult:
    id: str
    status: str = "pending"  # accepted | rejected
    reasons: list[str] = field(default_factory=list)
    patch_files: list[str] = field(default_factory=list)
    patch_added_lines: int = 0
    fail_to_pass: int = 0
    pass_to_pass: int = 0
    feature_passing_at_base: list[str] = field(default_factory=list)
    feature_failing_at_oracle: list[str] = field(default_factory=list)
    existing_broken_by_oracle: list[str] = field(default_factory=list)
    mutants_total: int = 0
    mutants_killed: int = 0
    mutation_score: float = 0.0
    novelty: dict = field(default_factory=dict)
    seconds: float = 0.0


def render_dockerfile(cfg: dict) -> str:
    r, rt = cfg["repo"], cfg["runtime"]
    return (TEMPLATES / "Dockerfile").read_text(encoding="utf-8").format(
        repo_name=r["name"], repo_url=r["url"], base_commit=r["base_commit"],
        pytest_version=rt["pytest_version"])


def image_tag(cfg: dict) -> str:
    return f"tf-{cfg['repo']['name'].split('/')[-1]}:{cfg['repo']['base_commit'][:7]}"


def ensure_image(cfg: dict) -> str:
    """Build the base environment once; it is the same Dockerfile every task package ships."""
    tag = image_tag(cfg)
    if subprocess.run(["docker", "image", "inspect", tag], capture_output=True).returncode == 0:
        return tag
    ctx = ROOT / "build" / "base"
    ctx.mkdir(parents=True, exist_ok=True)
    (ctx / "Dockerfile").write_text(render_dockerfile(cfg), encoding="utf-8", newline="\n")
    log(f"building base image {tag} (runs the existing test suite at the base commit)")
    subprocess.run(["docker", "build", "-q", "-t", tag, str(ctx)], check=True)
    return tag


def _write(path: Path, text: str, executable: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    if executable:
        path.chmod(0o755)


def _check_in_container(tag: str, stage: Path) -> str:
    proc = subprocess.run(
        ["docker", "run", "--rm", "--network", "none", "-v", f"{stage.resolve()}:/stage",
         tag, "bash", "/stage/check_in_container.sh"],
        capture_output=True, text=True, encoding="utf-8", timeout=1800)
    return proc.stdout + proc.stderr


def build_task(rec: Record, cfg: dict, tag: str) -> TaskResult:
    t0 = time.time()
    fc, rc = cfg["factory"], cfg["repo"]
    res = TaskResult(id=rec.id)
    work = ROOT / fc["work_dir"]
    clone = work / rc["name"].split("/")[-1]
    evidence = ROOT / "evidence" / rec.id
    shutil.rmtree(evidence, ignore_errors=True)
    evidence.mkdir(parents=True)

    # 1. Novelty: the feature's new identifiers must not exist at base or on upstream main.
    res.novelty = repo.novelty(clone, rc["base_commit"], rec.novel_identifiers)
    for ident, where in res.novelty.items():
        if any(where.values()):
            res.reasons.append(f"identifier {ident!r} already exists upstream: {where}")
    # 2. Spec coverage: everything new that tests rely on must be named in the instruction.
    for ident in rec.novel_identifiers:
        if ident.strip("=(.") not in rec.instruction:
            res.reasons.append(f"instruction.md never mentions {ident!r}")
    if res.reasons:
        return _finish(res, t0, evidence)

    # 3. Reference implementation: apply edits on a clean worktree and derive the patch with git.
    tree = repo.worktree(clone, rc["base_commit"], work / "trees" / rec.id)
    try:
        repo.apply_edits(tree, rec.edits, allowed_prefix="src/")
    except Exception as exc:  # noqa: BLE001 - any failure here rejects the record
        res.reasons.append(f"edits do not apply: {exc}")
        return _finish(res, t0, evidence)
    patch = repo.diff(tree)
    res.patch_files = repo.changed_files(tree)
    res.patch_added_lines = sum(len(v) for v in mutate.added_lines(patch).values())

    # 4. Mutants of the reference solution (only lines the patch adds).
    mutants = mutate.generate(tree, patch, fc["max_mutants"], rc["source_dir"])

    # 5. One container: base run, oracle run, mutant runs. No network.
    stage = ROOT / "build" / "stage" / rec.id
    shutil.rmtree(stage, ignore_errors=True)
    _write(stage / "feature" / Path(rec.test_file).name, rec.feature_test)
    _write(stage / "solution.patch", patch)
    shutil.copy(TEMPLATES / "check_in_container.sh", stage / "check_in_container.sh")
    shutil.copy(TEMPLATES / "run_mutants.py", stage / "run_mutants.py")
    mutate.stage(mutants, stage / "mutants", [rec.test_file])
    log(f"{rec.id}: container check (base, oracle, {len(mutants)} mutants)")
    out = _check_in_container(tag, stage)
    (evidence / "container.log").write_text(out, encoding="utf-8")
    if "APPLY_FAILED" in out:
        res.reasons.append("solution.patch does not apply inside the container")
        return _finish(res, t0, evidence)

    if not (stage / "out" / "oracle.xml").exists() or "oracle exit=" not in out:
        res.reasons.append("container check did not complete (no oracle run); see container.log")
        return _finish(res, t0, evidence)

    base = grade.outcomes(stage / "out" / "base.xml")
    oracle = grade.outcomes(stage / "out" / "oracle.xml")
    prefix = rec.test_file + "::"
    feature = sorted(t for t in oracle if t.startswith(prefix))
    f2p = [t for t in feature if oracle[t] == "passed" and base.get(t) != "passed"]
    res.feature_passing_at_base = [t for t in feature if base.get(t) == "passed"]
    res.feature_failing_at_oracle = [t for t in feature if oracle[t] != "passed"]
    existing = [t for t in base if not t.startswith(prefix) and not t.startswith(rec.test_file)]
    p2p = sorted(t for t in existing if base[t] == "passed" and oracle.get(t) == "passed")
    res.existing_broken_by_oracle = sorted(
        t for t in existing if base[t] == "passed" and oracle.get(t) != "passed")
    res.fail_to_pass, res.pass_to_pass = len(f2p), len(p2p)

    if len(f2p) < fc["min_feature_tests"]:
        res.reasons.append(f"only {len(f2p)} fail_to_pass tests (min {fc['min_feature_tests']})")
    if res.feature_passing_at_base:
        res.reasons.append(f"feature tests pass without the feature: {res.feature_passing_at_base}")
    if res.feature_failing_at_oracle:
        res.reasons.append(f"reference solution fails feature tests: {res.feature_failing_at_oracle}")
    if res.existing_broken_by_oracle and rec.kind != "behaviour-change":
        res.reasons.append(f"reference solution breaks existing tests: {res.existing_broken_by_oracle[:5]}")

    mut_path = stage / "out" / "mutation.json"
    mut = json.loads(mut_path.read_text()) if mut_path.exists() else []
    res.mutants_total = len(mut)
    res.mutants_killed = sum(m["killed"] for m in mut)
    res.mutation_score = round(res.mutants_killed / res.mutants_total, 3) if mut else 0.0
    if res.mutation_score < fc["min_mutation_score"]:
        res.reasons.append(f"mutation score {res.mutation_score} < {fc['min_mutation_score']}")

    for name in ("base.log", "oracle.log", "mutation.json"):
        if (stage / "out" / name).exists():
            shutil.copy(stage / "out" / name, evidence / name)

    if not res.reasons:
        package(rec, cfg, patch, f2p, p2p, res)
    return _finish(res, t0, evidence)


def _finish(res: TaskResult, t0: float, evidence: Path) -> TaskResult:
    res.status = "rejected" if res.reasons else "accepted"
    res.seconds = round(time.time() - t0, 1)
    (evidence / "factory_result.json").write_text(json.dumps(asdict(res), indent=2), encoding="utf-8")
    log(f"{res.id}: {res.status.upper()} f2p={res.fail_to_pass} p2p={res.pass_to_pass} "
        f"mutation={res.mutants_killed}/{res.mutants_total} {'; '.join(res.reasons)[:300]}")
    return res


def package(rec: Record, cfg: dict, patch: str, f2p: list[str], p2p: list[str], res: TaskResult) -> Path:
    rc = cfg["repo"]
    out = ROOT / cfg["factory"]["tasks_dir"] / rec.id
    shutil.rmtree(out, ignore_errors=True)
    _write(out / "instruction.md", rec.instruction)
    _write(out / "environment" / "Dockerfile", render_dockerfile(cfg))
    _write(out / "solution" / "solve.sh", (TEMPLATES / "solve.sh").read_text(encoding="utf-8"), True)
    _write(out / "solution" / "solution.patch", patch)
    _write(out / "tests" / "test.sh", (TEMPLATES / "test.sh").read_text(encoding="utf-8"), True)
    _write(out / "tests" / "grade.py", (TEMPLATES / "grade.py").read_text(encoding="utf-8"))
    _write(out / "tests" / "feature" / Path(rec.test_file).name, rec.feature_test)
    _write(out / "tests" / "fail_to_pass.json", json.dumps(f2p, indent=2) + "\n")
    _write(out / "tests" / "pass_to_pass.json", json.dumps(p2p, indent=2) + "\n")
    toml = f'''schema_version = "1.4"
artifacts = []

[metadata]
task_id = "{rec.id}"
title = "{rec.title}"
category = "feature-development"
kind = "{rec.kind}"
variation_axis = "{rec.axis}"
difficulty = "{rec.difficulty}"
repository = "{rc['name']}"
repository_url = "{rc['url']}"
base_commit = "{rc['base_commit']}"
base_ref = "{rc['base_ref']}"
license = "{rc['license']}"
language = "{rc['language']}"
test_runner = "pytest"
feature_test_file = "{rec.test_file}"
fail_to_pass_count = {len(f2p)}
pass_to_pass_count = {len(p2p)}
mutation_score = {res.mutation_score}
patch_files = {json.dumps(res.patch_files)}
generator = "{rec.generator}"
factory = "innodata-task-factory {FACTORY_VERSION}"

[verifier]
timeout_sec = 900.0
environment_mode = "shared"

[agent]
timeout_sec = 1800.0

[environment]
build_timeout_sec = 900.0
os = "linux"
'''
    _write(out / "task.toml", toml)
    _write(out / "README.md", f"# {rec.title}\n\n{rec.summary}\n\n"
           f"- Repository: {rc['name']} @ `{rc['base_commit']}` ({rc['base_ref']})\n"
           f"- Variation axis: `{rec.axis}` ({rec.kind})\n"
           f"- fail_to_pass: {len(f2p)} hidden feature tests, pass_to_pass: {len(p2p)} existing tests\n"
           f"- Mutation score of the feature tests: {res.mutants_killed}/{res.mutants_total}\n")
    return out


def run(cfg: dict, only: list[str] | None = None) -> list[TaskResult]:
    from .records import load_all

    fc, rc = cfg["factory"], cfg["repo"]
    clone = repo.ensure_clone(rc["url"], ROOT / fc["work_dir"] / rc["name"].split("/")[-1], rc["base_commit"])
    log(f"repository {rc['name']} at {rc['base_commit']} ({clone})")
    all_records = load_all(ROOT / fc["generations_dir"])
    records = [r for r in all_records if not only or r.id in only]
    # The variation guard always looks at the whole batch, even when building a subset.
    guard = variation.check(all_records, fc["max_summary_jaccard"])
    (ROOT / "evidence").mkdir(exist_ok=True)
    (ROOT / "evidence" / "variation.json").write_text(json.dumps(guard, indent=2), encoding="utf-8")
    if guard["violations"]:
        log(f"variation guard violations: {guard['violations']}")
    tag = ensure_image(cfg)
    results = [build_task(r, cfg, tag) for r in records]
    # Merge into the batch summary so building a subset keeps the other tasks' results.
    path = ROOT / "evidence" / "factory_summary.json"
    merged = {r["id"]: r for r in (json.loads(path.read_text()) if path.exists() else [])}
    merged.update({r.id: asdict(r) for r in results})
    ids = [r.id for r in all_records]
    summary = [merged[i] for i in ids if i in merged]
    path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return results
