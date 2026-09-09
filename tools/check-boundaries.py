#!/usr/bin/env python3
"""Check this workspace's package-only repository policy, not full Bioconductor eligibility."""
import argparse
from pathlib import Path
import re
import subprocess
import sys

ROOT_FILES = {".gitignore", ".Rbuildignore", ".Rinstignore", "DESCRIPTION", "NAMESPACE",
              "COPYING", "LICENSE", "LICENCE", "LICENCE.md", "LICENSE.md", "NEWS",
              "NEWS.md", "README", "README.md", "README.Rmd", "INSTALL", "configure",
              "configure.ac", "configure.win", "cleanup", "cleanup.win"}
ROOT_DIRS = {"R", "src", "man", "tests", "vignettes", "inst", "data", "data-raw", "po"}
FORBIDDEN_PARTS = {"publication", "manuscript", ".github", ".agent", ".agents", ".codex",
                   ".claude", ".checks", ".scratch", "AGENTS.md", "CLAUDE.md"}
EXTERNAL_REFERENCE = re.compile(
    r"(?:\bpublication[/\\]|(?:genefunnel|imputefinder)-publication\b|thesis-support\b|"
    r"(?:^|[\s/'\"`])(?:\.agent|\.agents|\.scratch|\.checks|AGENTS\.md|CLAUDE\.md)\b|"
    r"tools/(?:check-package|render-quickstart)\.R)", re.MULTILINE)
LOCAL_LINK = re.compile(r"!?\[[^\]\n]*\]\(([^\s)]+)(?:\s+[^)]*)?\)")


def inspect_files(root: Path, names: list[str]) -> list[str]:
    errors = []
    casefolded = {}
    for name in sorted(set(names)):
        relative = Path(name)
        if relative.is_absolute() or ".." in relative.parts or any(ord(c) < 32 for c in name):
            errors.append(f"{name!r}: unsafe package path")
            continue
        path = root / relative
        if not path.exists() and not path.is_symlink():
            continue  # A tracked deletion is absent from the next source snapshot.
        previous = casefolded.setdefault(name.casefold(), name)
        if previous != name:
            errors.append(f"{name}: case-only collision with {previous}")
        if any((root.joinpath(*relative.parts[:i])).is_symlink()
               for i in range(1, len(relative.parts) + 1)):
            errors.append(f"{name}: package files must not be symbolic links")
            continue
        top = relative.parts[0]
        if (len(relative.parts) == 1 and top not in ROOT_FILES) or (
                len(relative.parts) > 1 and top not in ROOT_DIRS):
            errors.append(f"{name}: non-package top-level content")
        if set(relative.parts) & FORBIDDEN_PARTS:
            errors.append(f"{name}: non-package workflow or publication content")
        if not path.is_file():
            errors.append(f"{name}: expected a regular package file")
            continue
        if path.stat().st_size > 5_000_000:
            errors.append(f"{name}: file exceeds the 5 MB software-package limit")
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeError:
            continue
        for number, line in enumerate(text.splitlines(), 1):
            if EXTERNAL_REFERENCE.search(line):
                errors.append(f"{name}:{number}: reference to external workspace material")
        if relative.suffix.lower() == ".md":
            for link in LOCAL_LINK.findall(text):
                if re.match(r"[A-Za-z][A-Za-z0-9+.-]*:", link) or link.startswith("#"):
                    continue
                target = (path.parent / link.split("#", 1)[0]).resolve()
                if not target.is_relative_to(root.resolve()):
                    errors.append(f"{name}: local link leaves the software repository: {link}")
                elif not target.exists():
                    errors.append(f"{name}: broken local link: {link}")
    return errors


def inspect_repository(root: Path) -> tuple[list[str], int]:
    top = subprocess.check_output(["git", "-C", str(root), "rev-parse", "--show-toplevel"], text=True).strip()
    if Path(top).resolve() != root.resolve():
        raise ValueError(f"Not a repository root: {root}")
    output = subprocess.check_output(["git", "-C", str(root), "ls-files", "-z",
                                      "--cached", "--others", "--exclude-standard"])
    names = [p.decode("utf-8") for p in output.split(b"\0") if p]
    errors = inspect_files(root, names)
    for entry in root.iterdir():
        if entry.name != ".git" and entry.name not in ROOT_FILES | ROOT_DIRS:
            errors.append(f"{entry.name}: non-package material remains in the checkout")
    return errors, sum((root / p).is_file() for p in set(names))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packages", nargs="+", type=Path)
    args = parser.parse_args()
    failed = False
    for package in args.packages:
        try:
            errors, count = inspect_repository(package.resolve())
        except (OSError, ValueError, subprocess.CalledProcessError) as error:
            errors, count = [str(error)], 0
        for error in errors:
            print(f"{package}: {error}", file=sys.stderr)
        failed |= bool(errors)
        print(f"{package.name}: {count} source files; {len(errors)} boundary violations")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
