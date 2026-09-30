#!/usr/bin/env python3
"""Validate verification ledgers; --require-proofs runs the pinned proof backend."""
import argparse
import json
from pathlib import Path, PurePosixPath
import re
import sys

from proof_backend import TOOLCHAIN, THEOREM_TYPES, OBLIGATION_THEOREMS, check_proofs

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
    require(type(plan["schema_version"]) is int and plan["schema_version"] in (1, 2),
            "Only scaffold (1) and GF-01/GF-02/GF-03 model (2) schemas are supported")
    model = plan["schema_version"] == 2
    require(plan["package"] in ("genefunnel", "imputefinder"), "Unknown package")
    require(pin.get("package") == plan["package"], "Package does not match source pin")
    for field in ("commit", "tree"):
        require(isinstance(pin.get(field), str)
                and re.fullmatch(r"[0-9a-f]{40}", pin[field]) is not None,
                f"Source pin requires a full Git {field}")
    # Ledger validation never substitutes for running the proof backend.
    for field, expected in {
        "stage": "model_checked" if model else "scaffold", "human_review": "pending",
        "proof_toolchain": TOOLCHAIN if model else None,
        "checked_theorems": list(THEOREM_TYPES) if model else [],
        "implementation_connection": "unproved",
    }.items():
        require(plan[field] == expected, f"Unsupported proof/review claim: {field}")
    require(not model or plan["package"] == "genefunnel", "No model backend for this package")
    require(plan["contract"] == "CONTRACT.md", "Contract must be CONTRACT.md")
    contract = project / "verification" / plan["contract"]
    require(contract.is_file() and not contract.is_symlink(), "Missing regular contract file")
    require(bool(contract.read_text(encoding="utf-8").strip()), "Contract is empty")
    obligations = plan["obligations"]
    require(isinstance(obligations, list) and bool(obligations), "No planned obligations")
    prefix = "GF" if plan["package"] == "genefunnel" else "IF"
    seen = set()
    proved = set()
    for row in obligations:
        require(isinstance(row, dict) and set(row) == OBLIGATION_FIELDS | ({"theorems"} if model else set()),
                "Unexpected or missing obligation fields")
        identifier = row["id"]
        require(isinstance(identifier, str)
                and re.fullmatch(prefix + r"-\d{2}", identifier) is not None,
                "Invalid obligation ID")
        require(identifier not in seen, f"Duplicate obligation: {identifier}")
        require(row["status"] in (("planned", "deferred", "proved") if model else ("planned", "deferred")),
                f"Unsupported status: {identifier}")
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
        if model:
            expected = OBLIGATION_THEOREMS.get(identifier, [])
            require(row["theorems"] == expected, f"Unsupported theorem mapping: {identifier}")
            require((row["status"] == "proved") == bool(expected),
                    f"Unsupported proof credit: {identifier}")
            if row["status"] == "proved":
                require(set(dependencies) <= proved, "Proved obligation has unproved dependencies")
                proved.add(identifier)
        seen.add(identifier)
    require(not model or proved == set(OBLIGATION_THEOREMS),
            "The model backend requires its exact proved obligations")
    next_rows = [row for row in obligations if row["id"] == plan["next_obligation"]]
    require(len(next_rows) == 1 and next_rows[0]["status"] == "planned"
            and set(next_rows[0]["depends_on"]) <= proved, "Next obligation must be planned and unblocked")
    return plan


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("projects", type=Path, nargs="+", help="Publication repository paths")
    parser.add_argument("--require-proofs", action="store_true",
                        help="Rebuild and audit named model theorems; fail for scaffold-only projects")
    args = parser.parse_args()
    try:
        plans = [inspect_project(project) for project in args.projects]
    except (OSError, ValueError) as error:
        print(f"Invalid verification plan: {error}", file=sys.stderr)
        return 1
    for project, plan in zip(args.projects, plans):
        if plan["schema_version"] == 1:
            print(f'{plan["package"]}: scaffold OK; 0 checked theorems; not formally verified; '
                  f'next={plan["next_obligation"]}')
        else:
            print(f'{plan["package"]}: ledger OK; {len(plan["checked_theorems"])} declared model theorems (not checked by ledger validation); '
                  f'human review pending; production unproved; next={plan["next_obligation"]}')
        if args.require_proofs:
            if plan["schema_version"] == 1:
                print(f'No proof checker is implemented for {plan["package"]} at its scaffold stage.',
                      file=sys.stderr)
                return 1
            try:
                report = check_proofs(project)
            except (OSError, ValueError) as error:
                print(f"Proof check failed: {error}", file=sys.stderr)
                return 1
            print(f'{plan["package"]}: kernel check + axiom audit + fresh replay passed; '
                  f'{len(report["theorems"])} model theorems; boundary examples checked; '
                  'human review pending; production unproved')
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
