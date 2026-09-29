#!/usr/bin/env python3
"""Validate stage-zero plans. This command does not check mathematical proofs."""
import argparse
import json
from pathlib import Path, PurePosixPath
import re
import sys

PLAN_FIELDS = {
    "schema_version", "package", "stage", "contract", "human_review",
    "proof_toolchain", "checked_theorems", "implementation_connection",
    "next_obligation", "obligations",
}
OBLIGATION_FIELDS = {"id", "status", "claim", "source_files", "depends_on"}


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def unique_object(pairs: list) -> dict:
    result = {}
    for key, value in pairs:
        require(key not in result, f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def read_object(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
    require(isinstance(value, dict), f"Expected a JSON object: {path}")
    return value


def relative_path(value: str) -> bool:
    return (isinstance(value, str) and bool(value)
            and not PurePosixPath(value).is_absolute()
            and ".." not in PurePosixPath(value).parts
            and "\\" not in value and PurePosixPath(value).as_posix() == value
            and value != ".")


def inspect_project(project: Path) -> dict:
    plan = read_object(project / "verification/status.json")
    pin = read_object(project / "package-source.json")
    require(set(plan) == PLAN_FIELDS, "Unexpected or missing plan fields")
    require(type(plan["schema_version"]) is int and plan["schema_version"] == 1,
            "Only scaffold schema version 1 is supported")
    require(plan["package"] in ("genefunnel", "imputefinder"), "Unknown package")
    require(pin.get("package") == plan["package"], "Package does not match source pin")
    for field in ("commit", "tree"):
        require(isinstance(pin.get(field), str)
                and re.fullmatch(r"[0-9a-f]{40}", pin[field]) is not None,
                f"Source pin requires a full Git {field}")
    # A metadata edit must never substitute for a future proof-checking backend.
    for field, expected in {
        "stage": "scaffold", "human_review": "pending", "proof_toolchain": None,
        "checked_theorems": [], "implementation_connection": "unproved",
    }.items():
        require(plan[field] == expected, f"Unsupported proof/review claim: {field}")
    require(plan["contract"] == "CONTRACT.md", "Contract must be CONTRACT.md")
    contract = project / "verification" / plan["contract"]
    require(contract.is_file() and not contract.is_symlink(), "Missing regular contract file")
    require(bool(contract.read_text(encoding="utf-8").strip()), "Contract is empty")
    obligations = plan["obligations"]
    require(isinstance(obligations, list) and bool(obligations), "No planned obligations")
    prefix = "GF" if plan["package"] == "genefunnel" else "IF"
    seen = set()
    for row in obligations:
        require(isinstance(row, dict) and set(row) == OBLIGATION_FIELDS,
                "Unexpected or missing obligation fields")
        identifier = row["id"]
        require(isinstance(identifier, str)
                and re.fullmatch(prefix + r"-\d{2}", identifier) is not None,
                "Invalid obligation ID")
        require(identifier not in seen, f"Duplicate obligation: {identifier}")
        require(row["status"] in ("planned", "deferred"), f"Unsupported status: {identifier}")
        require(isinstance(row["claim"], str) and bool(row["claim"].strip()), "Empty claim")
        sources = row["source_files"]
        require(isinstance(sources, list) and bool(sources)
                and all(relative_path(path) for path in sources), "Invalid source paths")
        require(len(sources) == len(set(sources)), "Duplicate source paths")
        dependencies = row["depends_on"]
        require(isinstance(dependencies, list)
                and all(isinstance(dep, str) and dep in seen for dep in dependencies),
                "Dependencies must refer to earlier obligations")
        require(len(dependencies) == len(set(dependencies)), "Duplicate dependencies")
        seen.add(identifier)
    next_rows = [row for row in obligations if row["id"] == plan["next_obligation"]]
    require(len(next_rows) == 1 and next_rows[0]["status"] == "planned"
            and not next_rows[0]["depends_on"], "Next obligation must be planned and unblocked")
    return plan


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("projects", type=Path, nargs="+", help="Publication repository paths")
    parser.add_argument("--require-proofs", action="store_true",
                        help="Fail until an actual proof-checking backend is implemented")
    args = parser.parse_args()
    try:
        plans = [inspect_project(project) for project in args.projects]
    except (OSError, ValueError) as error:
        print(f"Invalid verification plan: {error}", file=sys.stderr)
        return 1
    for plan in plans:
        print(f'{plan["package"]}: scaffold OK; 0 checked theorems; not formally verified; '
              f'next={plan["next_obligation"]}')
    if args.require_proofs:
        print("No proof checker is implemented. Scaffold checks cannot establish verification.",
              file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
