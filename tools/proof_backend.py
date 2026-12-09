"""GF-01/GF-02/GF-03: fresh Lean kernel checking and an exact exported-theorem audit."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import tomllib

from observation_registry import GF03_TYPES
from numerical_registry import SUPPORTING_TYPES
from coverage_registry import COVERAGE_TYPES
from binary64_registry import BINARY64_TYPES
from encoding_registry import ENCODING_TYPES
from count_registry import COUNT_TYPES
from local_rounding_registry import LOCAL_ROUNDING_TYPES
from neighbor_registry import NEIGHBOR_TYPES
from rounding_registry import ROUNDING_TYPES
from word_coverage_registry import WORD_COVERAGE_TYPES
from rounded_cells_registry import ROUNDED_CELLS_TYPES
from rounded_output_registry import ROUNDED_OUTPUT_TYPES
from score_error_registry import SCORE_ERROR_TYPES
from mean_underflow_registry import MEAN_UNDERFLOW_TYPES
from direct_error_registry import DIRECT_ERROR_TYPES, DIRECT_ERROR_WITNESS_TYPES

TOOLCHAIN = "leanprover/lean4:v4.35.0"
MATHLIB_REV = "56a005855ea17e0b0958f73ec801ae140b0a1679"
ALLOWLIST = {"propext", "Classical.choice", "Quot.sound"}
GF01_TYPES = {
    "GeneFunnel.Claims.exact_score_eq_spec":
        "forall (xs : List Rat), GeneFunnel.Spec.Admissible xs -> "
        "GeneFunnel.Impl.score xs = GeneFunnel.Spec.score xs",
    "GeneFunnel.Claims.below_mean_count_bound":
        "forall (xs : List Rat), GeneFunnel.Spec.Admissible xs -> "
        "(GeneFunnel.Impl.belowMean xs).length <= xs.length - 1",
}
GF02_TYPES = {
    "GeneFunnel.Claims.score_bounds":
        "forall (xs : List Rat), GeneFunnel.Spec.Admissible xs -> "
        "0 <= GeneFunnel.Spec.score xs /\\ GeneFunnel.Spec.score xs <= xs.sum",
    "GeneFunnel.Claims.permutation_invariant":
        "forall (xs ys : List Rat), GeneFunnel.Spec.Admissible xs -> List.Perm xs ys -> "
        "GeneFunnel.Spec.score xs = GeneFunnel.Spec.score ys",
    "GeneFunnel.Claims.nonnegative_scaling":
        "forall (xs : List Rat) (c : Rat), GeneFunnel.Spec.Admissible xs -> 0 <= c -> "
        "GeneFunnel.Spec.score (xs.map (fun x => c * x)) = c * GeneFunnel.Spec.score xs",
    "GeneFunnel.Claims.equal_values_total":
        "forall (n : Nat) (a : Rat), 2 <= n -> 0 <= a -> "
        "GeneFunnel.Spec.score (List.replicate n a) = (n : Rat) * a",
    "GeneFunnel.Claims.single_positive_zero":
        "forall (xs : List Rat), GeneFunnel.Spec.Admissible xs -> "
        "(xs.filter (fun x => decide (0 < x))).length <= 1 -> GeneFunnel.Spec.score xs = 0",
    "GeneFunnel.Claims.translation":
        "forall (xs : List Rat) (c : Rat), GeneFunnel.Spec.Admissible xs -> 0 <= c -> "
        "GeneFunnel.Spec.score (xs.map (fun x => x + c)) = "
        "GeneFunnel.Spec.score xs + (xs.length : Rat) * c",
    "GeneFunnel.Claims.coordinatewise_monotone":
        "forall (xs ys : List Rat), GeneFunnel.Spec.Admissible xs -> "
        "List.Forall₂ (fun x y => x <= y) xs ys -> "
        "GeneFunnel.Spec.score xs <= GeneFunnel.Spec.score ys",
    "GeneFunnel.Claims.concave":
        "forall (xs ys : List Rat) (t : Rat), GeneFunnel.Spec.Admissible xs -> "
        "GeneFunnel.Spec.Admissible ys -> xs.length = ys.length -> 0 <= t -> t <= 1 -> "
        "t * GeneFunnel.Spec.score xs + (1 - t) * GeneFunnel.Spec.score ys <= "
        "GeneFunnel.Spec.score (List.zipWith (fun x y => t * x + (1 - t) * y) xs ys)",
}
THEOREM_TYPES = GF01_TYPES | GF02_TYPES | GF03_TYPES
ALL_THEOREM_TYPES = THEOREM_TYPES | SUPPORTING_TYPES | COVERAGE_TYPES | BINARY64_TYPES | ENCODING_TYPES | COUNT_TYPES | LOCAL_ROUNDING_TYPES | NEIGHBOR_TYPES | ROUNDING_TYPES | WORD_COVERAGE_TYPES | ROUNDED_CELLS_TYPES | ROUNDED_OUTPUT_TYPES | SCORE_ERROR_TYPES | MEAN_UNDERFLOW_TYPES | DIRECT_ERROR_TYPES
OBLIGATION_THEOREMS = {"GF-01": list(GF01_TYPES), "GF-02": list(GF02_TYPES), "GF-03": list(GF03_TYPES)}
EXAMPLES = ["GeneFunnel.Examples.boundary_checks", "GeneFunnel.Examples.property_checks",
            "GeneFunnel.Examples.observation_checks", "GeneFunnel.Examples.validation_checks",
            "GeneFunnel.Numerical.boundary_checks", "GeneFunnel.Numerical.coverage_boundary_gap",
            "GeneFunnel.Coverage.rounding_witnesses", "GeneFunnel.Binary64.boundary_checks",
            "GeneFunnel.Binary64Encoding.boundary_checks", "GeneFunnel.CountConversion.boundary_checks",
            "GeneFunnel.LocalRounding.boundary_checks", "GeneFunnel.LocalRounding.failure_checks",
            "GeneFunnel.Neighbors.boundary_checks", "GeneFunnel.Neighbors.rejection_checks",
            "GeneFunnel.Rounding.boundary_checks", "GeneFunnel.Rounding.rejection_checks",
            "GeneFunnel.Rounding.threshold_checks", "GeneFunnel.WordCoverage.parameter_checks",
            "GeneFunnel.WordCoverage.rejection_checks", "GeneFunnel.WordCoverage.acceptance_checks",
            "GeneFunnel.RoundedCells.selection_checks", "GeneFunnel.RoundedCells.result_checks",
            "GeneFunnel.RoundedCells.policy_checks", "GeneFunnel.RoundedOutput.validation_checks",
            "GeneFunnel.RoundedOutput.output_checks", "GeneFunnel.RoundedOutput.rounding_checks",
            "GeneFunnel.ScoreError.classification_checks", "GeneFunnel.ScoreError.stability_checks",
            "GeneFunnel.ScoreError.budget_checks", "GeneFunnel.MeanUnderflow.lattice_checks",
            "GeneFunnel.MeanUnderflow.branch_checks", "GeneFunnel.MeanUnderflow.boundary_checks",
            "GeneFunnel.DirectError.envelope_checks", "GeneFunnel.DirectError.arithmetic_checks",
            "GeneFunnel.DirectError.cell_checks"]
MODULES = ["Spec", "ScoreErrorSpec", "ObservationSpec", "CoverageSpec", "Binary64Spec", "MeanUnderflowSpec", "DirectErrorSpec", "Binary64EncodingSpec", "CountSpec", "LocalRoundingSpec", "NeighborSpec", "RoundingSpec", "WordCoverageSpec", "RoundedCellsSpec", "RoundedOutputSpec",
           "Impl.Kernel", "Impl.Observation", "Impl.Numerical", "Impl.ScoreError", "Impl.MeanUnderflow", "Impl.DirectError", "Impl.Coverage", "Impl.Binary64Encoding", "Impl.CountConversion", "Impl.LocalRounding", "Impl.Neighbors", "Impl.Rounding", "Impl.WordCoverage", "Impl.RoundedCells", "Impl.RoundedOutput",
           "Proof.Equivalence", "Proof.Properties", "Proof.Observation", "Proof.Numerical",
           "Proof.ScoreError", "Proof.ScoreErrorExamples",
           "Proof.NumericalExamples", "Proof.Coverage", "Proof.CoverageExamples",
           "Proof.Binary64", "Proof.Binary64Examples", "Proof.Binary64Encoding",
           "Proof.Binary64EncodingExamples", "Proof.CountConversion", "Proof.CountExamples",
           "Proof.LocalRounding", "Proof.LocalRoundingExamples", "Proof.Neighbors",
           "Proof.NeighborExamples", "Proof.Rounding", "Proof.RoundingExamples", "Proof.WordCoverage",
           "Proof.WordCoverageExamples", "Claims", "Proof.RoundedCells", "Proof.RoundedCellsExamples", "Proof.RoundedOutput", "Proof.RoundedOutputExamples", "Proof.MeanUnderflow", "Proof.MeanUnderflowExamples", "Proof.DirectError", "Proof.DirectErrorExamples", "Examples"]
FLAGS = ["--trust=0", "-DautoImplicit=false", "-DwarningAsError=true"]
REPLAY = ["leanchecker", "--fresh", "Examples"]


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def run(command: list[str], cwd: Path, env: dict | None = None, timeout: int = 180) -> str:
    try:
        result = subprocess.run(command, cwd=cwd, env=env, capture_output=True,
                                text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise ValueError(f"Cannot run {command[0]}: {error}") from error
    if result.returncode:
        # Lean prints each error at its source position, ahead of later output such as the
        # audit's axiom listing, so the tail alone can drop the cause.
        errors = [line for line in result.stdout.splitlines() if ": error" in line][:40]
        raise ValueError(f"Proof command failed ({result.returncode}): {' '.join(command)}\n"
                         + "".join(f"{line}\n" for line in errors)
                         + f"{result.stdout[-8000:]}{result.stderr[-4000:]}")
    return result.stdout


def parse_axioms(output: str, expected: list[str]) -> dict[str, list[str]]:
    pattern = r"'([^']+)' (?:depends on axioms:\s*\[([^\]]*)\]|does not depend on any axioms)"
    result = {}
    for match in re.finditer(pattern, output):
        name, raw = match.groups()
        require(name in expected and name not in result,
                f"Unexpected or duplicate axiom-audit declaration: {name}")
        axioms = sorted(filter(None, (item.strip() for item in (raw or "").split(","))))
        require(set(axioms) <= ALLOWLIST,
                f"Unexpected axioms for {name}: {sorted(set(axioms) - ALLOWLIST)}")
        result[name] = axioms
    require(set(result) == set(expected), "Missing exported theorem in axiom audit")
    return result


def regular_file(path: Path) -> bytes:
    require(path.is_file() and not path.is_symlink(), f"Missing regular proof source: {path}")
    return path.read_bytes()


def source_snapshot(root: Path) -> dict[str, bytes]:
    names = [name.replace(".", "/") + ".lean" for name in MODULES]
    names += ["lean-toolchain", "lakefile.toml", "lake-manifest.json", "CONTRACT.md", "status.json"]
    sources = {name: regular_file(root / name) for name in names}
    for name in names:
        if not name.endswith(".lean"):
            continue
        text = sources[name].decode("utf-8")
        # Diagnostics supplement kernel/axiom checking; they are not a semantic proof.
        require(not re.search(r"(?m)^\s*(?:#|set_option\b|initialize\b|builtin_initialize\b|"
                              r"run_cmd\b|run_elab\b|syntax\b|macro\b|elab\b|attribute\b)|"
                              r"\b(?:unsafe|partial|native_decide|implemented_by|extern)\b", text),
                f"Unsupported trust/execution construct in {name}")
        if name in ("Spec.lean", "ScoreErrorSpec.lean", "ObservationSpec.lean", "CoverageSpec.lean", "Binary64Spec.lean",
                    "Binary64EncodingSpec.lean", "CountSpec.lean", "LocalRoundingSpec.lean", "NeighborSpec.lean", "RoundingSpec.lean", "WordCoverageSpec.lean", "RoundedCellsSpec.lean", "RoundedOutputSpec.lean"):
            imports = re.findall(r"(?m)^import\s+([^\n]+)", text)
            require(imports and all(len(item.split()) == 1 and (item.startswith("Mathlib.")
                                    or (name in ("ObservationSpec.lean", "ScoreErrorSpec.lean") and item == "Spec")
                                    or (name == "LocalRoundingSpec.lean" and item == "Binary64Spec")
                                    or (name in ("NeighborSpec.lean", "RoundingSpec.lean")
                                        and item in ("Binary64Spec", "Binary64EncodingSpec"))
                                    or (name == "WordCoverageSpec.lean"
                                        and item in ("Binary64EncodingSpec", "LocalRoundingSpec"))
                                    or (name == "RoundedCellsSpec.lean"
                                        and item in ("ObservationSpec", "WordCoverageSpec"))
                                    or (name == "RoundedOutputSpec.lean" and item == "RoundedCellsSpec"))
                                    for item in imports),
                    f"{name} must import only independent pinned specification dependencies")
        if name == "MeanUnderflowSpec.lean":
            imports = re.findall(r"(?m)^import\s+([^\n]+)", text)
            require(imports and all(len(item.split()) == 1 and
                                    (item in ("Spec", "Binary64Spec") or item.startswith("Mathlib."))
                                    for item in imports),
                    f"{name} must import only independent pinned specification dependencies")
        if name == "DirectErrorSpec.lean":
            imports = re.findall(r"(?m)^import\s+([^\n]+)", text)
            require(imports and all(len(item.split()) == 1 and
                                    (item in ("Spec", "Binary64Spec") or item.startswith("Mathlib."))
                                    for item in imports),
                    f"{name} must import only independent pinned specification dependencies")
    return sources


def dependency_paths(root: Path, sources: dict[str, bytes]) -> tuple[list[Path], dict[str, str]]:
    require(sources["lean-toolchain"].decode().strip() == TOOLCHAIN, "Toolchain pin mismatch")
    config = tomllib.loads(sources["lakefile.toml"].decode())
    require(config.get("defaultTargets") == ["Claims", "Examples"], "Explicit proof targets are missing")
    require(config.get("leanOptions") == {"autoImplicit": False, "warningAsError": True},
            "Unexpected Lean trust/build options")
    require(config.get("require") == [{"name": "mathlib",
            "git": "https://github.com/leanprover-community/mathlib4.git", "rev": MATHLIB_REV}],
            "Mathlib dependency pin mismatch")
    manifest = json.loads(sources["lake-manifest.json"])
    rows = manifest.get("packages", [])
    require(isinstance(rows, list) and rows, "No locked dependencies; run lake update")
    require(all(isinstance(row, dict) and isinstance(row.get("name"), str)
                and re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", row["name"])
                and row.get("type") == "git" and isinstance(row.get("rev"), str)
                and re.fullmatch(r"[0-9a-f]{40}", row["rev"]) for row in rows),
            "Dependencies require names and full Git revisions")
    pins = {row["name"]: row["rev"] for row in rows}
    require(len(pins) == len(rows) and pins.get("mathlib") == MATHLIB_REV,
            "Duplicate or mismatched dependency pins")
    packages = root / ".lake/packages"
    mathlib_manifest = json.loads(regular_file(packages / "mathlib/lake-manifest.json"))
    upstream_pins = {row["name"]: row["rev"] for row in mathlib_manifest["packages"]}
    require(pins == {"mathlib": MATHLIB_REV, **upstream_pins},
            "Transitive pins differ from the pinned Mathlib manifest")
    paths = []
    for name, rev in pins.items():
        package = (packages / name).resolve()
        require(run(["git", "rev-parse", "HEAD"], package).strip() == rev,
                f"Dependency checkout does not match lockfile: {name}")
        require(not run(["git", "status", "--porcelain", "--untracked-files=normal"], package).strip(),
                f"Dependency source is dirty: {name}")
        paths.append(package / ".lake/build/lib/lean")
    return paths, pins


def audit_source() -> str:
    lines = ["import Claims", "import Examples", "import Lean", "open Lean Elab Command", ""]
    for name, type_ in ALL_THEOREM_TYPES.items():
        lines.append(f"#check ({name} : {type_})")
    for name, type_ in DIRECT_ERROR_WITNESS_TYPES.items():
        lines.append(f"#check ({name} : {type_})")
    # Check declaration kind in the environment; a definition is not an exported theorem.
    lines += ["run_cmd do", "  let env <- getEnv"]
    for name in [*ALL_THEOREM_TYPES, *EXAMPLES]:
        lines += [f"  match env.find? `{name} with",
                  "  | some (.thmInfo _) => pure ()",
                  f'  | _ => throwError "Missing theorem declaration: {name}"']
    lines += [f"#print axioms {name}" for name in [*ALL_THEOREM_TYPES, *EXAMPLES]]
    return "\n".join(lines) + "\n"


def check_proofs(project: Path) -> dict:
    root = project.resolve() / "verification"
    sources = source_snapshot(root)
    paths, pins = dependency_paths(root, sources)
    command = ["elan", "run", TOOLCHAIN, "lean"]
    version = run(command + ["--version"], root).strip()
    require(run(command + ["--short-version"], root).strip() == "4.35.0", "Wrong Lean executable")
    env = dict(os.environ)
    for key in ("LEAN_PATH", "LEAN_SRC_PATH", "LEAN_SYSROOT"):
        env.pop(key, None)
    audit = audit_source()
    with tempfile.TemporaryDirectory(prefix="genefunnel-proof-") as temporary:
        build = Path(temporary)
        # No project .olean or Lake build directory enters this import path.
        env["LEAN_PATH"] = os.pathsep.join(str(path) for path in [build, *paths])
        for name, content in sources.items():
            if name.endswith(".lean"):
                target = build / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(content)
        for module in MODULES:
            stem = module.replace(".", "/")
            run(command + FLAGS + ["-o", stem + ".olean", stem + ".lean"], build, env)
        (build / "Audit.lean").write_text(audit, encoding="utf-8")
        output = run(command + FLAGS + ["Audit.lean"], build, env)
        axioms = parse_axioms(output, [*ALL_THEOREM_TYPES, *EXAMPLES])
        # Replay imported declarations too; --trust=0 alone is not this independent pass.
        run(["elan", "run", TOOLCHAIN, *REPLAY], build, env, timeout=600)
    require(source_snapshot(root) == sources, "Proof sources changed during checking")
    # A receipt records this invocation; the gate never accepts a previous receipt as proof.
    hashes = {name: hashlib.sha256(content).hexdigest() for name, content in sources.items()}
    report = {
        "scope": "GF-01/GF-02/GF-03 exact model plus supporting bounded-mean invariants, conditional coverage refinement, finite-binary64 nearest-rounding coverage, binary64 word decoding, scalar floor/count conversion, operand-local rounding, executable binary64 neighbor search, executable nearest-even rounding with local threshold composition, validated word-level coverage, rounded cell composition with exact rational scores, validated whole-call rounded output, conditional score-error budgets, conditional binary64 mean-underflow classification, and bounded direct binary64 arithmetic errors; human approval and GF-04 production refinement pending",
        "toolchain": TOOLCHAIN, "lean_version": version, "lean_flags": FLAGS,
        "kernel_replay": REPLAY, "obligations": OBLIGATION_THEOREMS,
        "dependencies": pins, "source_sha256": hashes,
        "software_pin": json.loads(regular_file(project / "package-source.json")),
        "backend_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "observation_registry_sha256": hashlib.sha256(
            Path(__file__).with_name("observation_registry.py").read_bytes()).hexdigest(),
        "numerical_registry_sha256": hashlib.sha256(
            Path(__file__).with_name("numerical_registry.py").read_bytes()).hexdigest(),
        "coverage_registry_sha256": hashlib.sha256(
            Path(__file__).with_name("coverage_registry.py").read_bytes()).hexdigest(),
        "binary64_registry_sha256": hashlib.sha256(
            Path(__file__).with_name("binary64_registry.py").read_bytes()).hexdigest(),
        "encoding_registry_sha256": hashlib.sha256(
            Path(__file__).with_name("encoding_registry.py").read_bytes()).hexdigest(),
        "count_registry_sha256": hashlib.sha256(
            Path(__file__).with_name("count_registry.py").read_bytes()).hexdigest(),
        "local_rounding_registry_sha256": hashlib.sha256(
            Path(__file__).with_name("local_rounding_registry.py").read_bytes()).hexdigest(),
        "neighbor_registry_sha256": hashlib.sha256(
            Path(__file__).with_name("neighbor_registry.py").read_bytes()).hexdigest(),
        "rounding_registry_sha256": hashlib.sha256(
            Path(__file__).with_name("rounding_registry.py").read_bytes()).hexdigest(),
        "word_coverage_registry_sha256": hashlib.sha256(
            Path(__file__).with_name("word_coverage_registry.py").read_bytes()).hexdigest(),
        "rounded_cells_registry_sha256": hashlib.sha256(
            Path(__file__).with_name("rounded_cells_registry.py").read_bytes()).hexdigest(),
        "rounded_output_registry_sha256": hashlib.sha256(
            Path(__file__).with_name("rounded_output_registry.py").read_bytes()).hexdigest(),
        "score_error_registry_sha256": hashlib.sha256(
            Path(__file__).with_name("score_error_registry.py").read_bytes()).hexdigest(),
        "mean_underflow_registry_sha256": hashlib.sha256(
            Path(__file__).with_name("mean_underflow_registry.py").read_bytes()).hexdigest(),
        "direct_error_registry_sha256": hashlib.sha256(
            Path(__file__).with_name("direct_error_registry.py").read_bytes()).hexdigest(),
        "audit_sha256": hashlib.sha256(audit.encode()).hexdigest(),
        "theorems": {name: axioms[name] for name in THEOREM_TYPES},
        "supporting_theorems": {name: axioms[name] for name in SUPPORTING_TYPES},
        "coverage_theorems": {name: axioms[name] for name in COVERAGE_TYPES},
        "binary64_theorems": {name: axioms[name] for name in BINARY64_TYPES},
        "encoding_theorems": {name: axioms[name] for name in ENCODING_TYPES},
        "count_theorems": {name: axioms[name] for name in COUNT_TYPES},
        "local_rounding_theorems": {name: axioms[name] for name in LOCAL_ROUNDING_TYPES},
        "neighbor_theorems": {name: axioms[name] for name in NEIGHBOR_TYPES},
        "rounding_theorems": {name: axioms[name] for name in ROUNDING_TYPES},
        "word_coverage_theorems": {name: axioms[name] for name in WORD_COVERAGE_TYPES},
        "rounded_cells_theorems": {name: axioms[name] for name in ROUNDED_CELLS_TYPES},
        "rounded_output_theorems": {name: axioms[name] for name in ROUNDED_OUTPUT_TYPES},
        "score_error_theorems": {name: axioms[name] for name in SCORE_ERROR_TYPES},
        "mean_underflow_theorems": {name: axioms[name] for name in MEAN_UNDERFLOW_TYPES},
        "direct_error_theorems": {name: axioms[name] for name in DIRECT_ERROR_TYPES},
        "examples": {name: axioms[name] for name in EXAMPLES},
    }
    output_dir = project / ".checks"
    output_dir.mkdir(exist_ok=True)
    (output_dir / "proof-report.json").write_text(json.dumps(report, indent=2) + "\n")
    return report
