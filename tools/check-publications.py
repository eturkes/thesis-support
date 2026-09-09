#!/usr/bin/env python3
"""Regenerate publication evidence in disposable copies; leave original sources and artifacts untouched."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

SUPPORT = Path(__file__).resolve().parents[1]


def snapshot(repository: Path, destination: Path) -> None:
    names = subprocess.check_output(["git", "-C", str(repository), "ls-files", "-z",
                                     "--cached", "--others", "--exclude-standard"])
    destination.mkdir()
    for raw in sorted(set(names.split(b"\0")) - {b""}):
        name = raw.decode("utf-8")
        source = repository / name
        if not source.exists():
            continue
        if not source.is_file() or source.is_symlink():
            raise ValueError(f"Expected regular source file: {source}")
        target = destination / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)


def genefunnel_hashes(publication: Path) -> dict[str, str]:
    paths = [*publication.joinpath("results").glob("*.csv"),
             *publication.joinpath("figures").glob("*.png")]
    return {p.relative_to(publication).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in paths if p.name not in {"runtime.csv", "replay.csv"}}


def check(package: str, workspace: Path) -> dict:
    original = workspace / f"{package}-publication"
    source_commit = subprocess.check_output(
        ["git", "-C", str(workspace / package), "rev-parse", "HEAD"], text=True).strip()
    pin = json.loads((original / "package-source.json").read_text())
    if source_commit != pin["commit"]:
        raise ValueError(f"{package}: check out the recorded software revision {pin['commit']}")
    if subprocess.check_output(["git", "-C", str(workspace / package), "status", "--porcelain"]):
        raise ValueError(f"{package}: commit software changes and update its publication pin before verification")
    subprocess.run([sys.executable, str(SUPPORT / "tools/check-boundaries.py"),
                    str(workspace / package)], check=True)
    output = SUPPORT / ".checks"
    output.mkdir(exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix=f"{package}-evidence-", dir=output))
    source = work / package
    paper = work / f"{package}-publication"
    snapshot(workspace / package, source)
    snapshot(original, paper)
    environment = dict(os.environ, TZ="UTC", OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
    environment[f"{package.upper()}_SOURCE"] = str(source)
    if environment.get("R_LIBS_USER"):
        environment["R_LIBS_USER"] = os.pathsep.join(
            str(Path(p).expanduser().resolve()) for p in environment["R_LIBS_USER"].split(os.pathsep))
    if package == "genefunnel":
        expected = genefunnel_hashes(original / "publication")
        if not expected:
            raise ValueError("GeneFunnel evidence baseline is empty")
        # Empty only the task-owned snapshot; stale baseline files cannot satisfy regeneration.
        for folder in ("results", "figures"):
            shutil.rmtree(paper / "publication" / folder)
        command = ["Rscript", "publication/reproduce.R", "--no-replay", "--no-render"]
    else:
        expected = json.loads((original / "publication/artifact-manifest.json").read_text())
        command = [sys.executable, "publication/reproduce.py", "--verify"]
    print(f"{package}: regenerating in {work}", flush=True)
    logfile = work / "regeneration.log"
    with logfile.open("w") as log:
        subprocess.run(command, cwd=paper, env=environment, check=True,
                       stdout=log, stderr=subprocess.STDOUT, timeout=3600)
    if package == "genefunnel":
        observed = genefunnel_hashes(paper / "publication")
    else:
        observed = {name: hashlib.sha256((paper / name).read_bytes()).hexdigest() for name in expected}
    if set(observed) != set(expected):
        raise ValueError(f"{package}: evidence inventory changed")
    changed = sorted(name for name in expected if expected[name] != observed[name])
    if changed:
        raise ValueError(f"{package}: evidence mismatch: {changed}; log={logfile}")
    result = {"package": package, "artifacts": len(expected), "byte_identical": True,
              "source_commit": source_commit,
              "publication_commit": subprocess.check_output(
                  ["git", "-C", str(original), "rev-parse", "HEAD"], text=True).strip()}
    (work / "verification.json").write_text(json.dumps(result, indent=2) + "\n")
    print(f"{package}: PASS; {len(expected)} artifacts match the original evidence byte-for-byte", flush=True)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packages", nargs="+", choices=("genefunnel", "imputefinder"))
    parser.add_argument("--workspace", type=Path, default=SUPPORT.parent)
    args = parser.parse_args()
    for package in args.packages:
        check(package, args.workspace.resolve())


if __name__ == "__main__":
    main()
