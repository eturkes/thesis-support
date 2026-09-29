#!/usr/bin/env python3
"""Positive and negative controls for verification planning, not mathematical proofs."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

spec = importlib.util.spec_from_file_location(
    "verification", Path(__file__).with_name("check-verification.py"))
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class VerificationPlan(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        (self.root / "verification").mkdir()
        (self.root / "verification/CONTRACT.md").write_text("# Draft contract\n")
        self.pin = {"package": "genefunnel", "commit": "a" * 40, "tree": "b" * 40}
        self.plan = {
            "schema_version": 1, "package": "genefunnel", "stage": "scaffold",
            "contract": "CONTRACT.md", "human_review": "pending",
            "proof_toolchain": None, "checked_theorems": [],
            "implementation_connection": "unproved", "next_obligation": "GF-01",
            "obligations": [{"id": "GF-01", "status": "planned",
                "claim": "The exact algorithm satisfies the independent specification.",
                "source_files": ["src/calculateScores.cpp"], "depends_on": []}]
        }
        self.save()

    def save(self):
        (self.root / "package-source.json").write_text(json.dumps(self.pin))
        (self.root / "verification/status.json").write_text(json.dumps(self.plan))

    def test_valid_scaffold(self):
        self.assertEqual(module.inspect_project(self.root), self.plan)

    def test_unsupported_proof_claims(self):
        for key, value in [("stage", "verified"), ("human_review", "approved"),
                ("proof_toolchain", "lean:unvalidated"),
                ("checked_theorems", ["claimed_correct"]),
                ("implementation_connection", "proved"), ("schema_version", True)]:
            with self.subTest(field=key):
                original = self.plan[key]
                self.plan[key] = value
                self.save()
                with self.assertRaises(ValueError):
                    module.inspect_project(self.root)
                self.plan[key] = original

    def test_empty_or_proved_obligations(self):
        for obligations in [[], [dict(self.plan["obligations"][0], status="proved")]]:
            with self.subTest(obligations=obligations):
                self.plan["obligations"] = obligations
                self.save()
                with self.assertRaises(ValueError):
                    module.inspect_project(self.root)

    def test_duplicate_ids_and_forward_dependencies(self):
        first = self.plan["obligations"][0]
        for obligations in [[first, first], [dict(first, depends_on=["GF-01"])],
                [dict(first, depends_on=["GF-02"])]]:
            with self.subTest(obligations=obligations):
                self.plan["obligations"] = obligations
                self.save()
                with self.assertRaises(ValueError):
                    module.inspect_project(self.root)

    def test_next_obligation_must_be_planned(self):
        for next_id in ["missing", "GF-02"]:
            self.plan["next_obligation"] = next_id
            self.save()
            with self.assertRaises(ValueError):
                module.inspect_project(self.root)
        self.plan["next_obligation"] = "GF-01"
        self.plan["obligations"][0]["status"] = "deferred"
        self.save()
        with self.assertRaises(ValueError):
            module.inspect_project(self.root)

    def test_pin_mismatch_or_missing_commit(self):
        for pin in [dict(self.pin, package="imputefinder"), dict(self.pin, commit="main")]:
            self.pin = pin
            self.save()
            with self.assertRaises(ValueError):
                module.inspect_project(self.root)

    def test_missing_contract(self):
        (self.root / "verification/CONTRACT.md").unlink()
        with self.assertRaises(ValueError):
            module.inspect_project(self.root)

    def test_unsafe_paths(self):
        for path in ["../outside.cpp", "/outside.cpp", "R/../../outside.cpp", "R\\outside.cpp", ""]:
            self.plan["obligations"][0]["source_files"] = [path]
            self.save()
            with self.assertRaises(ValueError):
                module.inspect_project(self.root)
        self.plan["obligations"][0]["source_files"] = ["R/reconcile.R"]
        self.plan["contract"] = "../package-source.json"
        self.save()
        with self.assertRaises(ValueError):
            module.inspect_project(self.root)

    def test_unknown_fields(self):
        self.plan["verified"] = True
        self.save()
        with self.assertRaises(ValueError):
            module.inspect_project(self.root)

    def test_malformed_or_duplicate_json(self):
        for raw in ['{', '{"stage":"scaffold","stage":"verified"}', '[]']:
            (self.root / "verification/status.json").write_text(raw)
            with self.assertRaises(ValueError):
                module.inspect_project(self.root)

    def test_cli_distinguishes_structure_from_proof(self):
        command = [sys.executable, str(Path(module.__file__)), str(self.root)]
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("not formally verified", result.stdout)
        result = subprocess.run(command + ["--require-proofs"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn("No proof checker", result.stderr)


if __name__ == "__main__":
    unittest.main()
