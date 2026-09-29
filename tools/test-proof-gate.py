#!/usr/bin/env python3
"""Regression and mutation controls for the GF-01 proof gate (Python 3.11+)."""
import argparse
import importlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

spec = importlib.util.spec_from_file_location(
    "verification", Path(__file__).with_name("check-verification.py"))
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)
PROJECT = None


def backend():
    return importlib.import_module("proof_backend")


class AuditParser(unittest.TestCase):
    def test_allowlisted_axioms(self):
        b = backend()
        result = b.parse_axioms("'Claim' depends on axioms: [propext, Classical.choice, Quot.sound]", ["Claim"])
        self.assertEqual(result, {"Claim": ["Classical.choice", "Quot.sound", "propext"]})

    def test_axiom_free_theorem(self):
        self.assertEqual(backend().parse_axioms("'Claim' does not depend on any axioms", ["Claim"]), {"Claim": []})

    def test_missing_duplicate_or_unexpected_output(self):
        for output in ["", "'Other' depends on axioms: []",
                       "'Claim' depends on axioms: []\n'Claim' depends on axioms: []"]:
            with self.subTest(output=output), self.assertRaises(ValueError):
                backend().parse_axioms(output, ["Claim"])

    def test_transitive_untrusted_axioms(self):
        for axiom in ["sorryAx", "Lean.ofReduceBool", "Injected.assumption"]:
            with self.subTest(axiom=axiom), self.assertRaises(ValueError):
                backend().parse_axioms(f"'Claim' depends on axioms: [{axiom}]", ["Claim"])


class ModelLedger(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        (self.root / "verification").mkdir()
        (self.root / "verification/CONTRACT.md").write_text("# Proposed contract\n")
        (self.root / "package-source.json").write_text(json.dumps(
            {"package": "genefunnel", "commit": "a" * 40, "tree": "b" * 40}))
        self.plan = {
            "schema_version": 2, "package": "genefunnel", "stage": "model_checked",
            "contract": "CONTRACT.md", "human_review": "pending",
            "proof_toolchain": "leanprover/lean4:v4.34.1",
            "checked_theorems": ["GeneFunnel.Claims.exact_score_eq_spec",
                                 "GeneFunnel.Claims.below_mean_count_bound"],
            "implementation_connection": "unproved", "next_obligation": "GF-02",
            "obligations": [
                {"id": "GF-01", "status": "proved", "claim": "Exact kernel equivalence.",
                 "source_files": ["src/calculateScores.cpp"], "depends_on": [],
                 "theorems": ["GeneFunnel.Claims.exact_score_eq_spec",
                              "GeneFunnel.Claims.below_mean_count_bound"]},
                {"id": "GF-02", "status": "planned", "claim": "Further exact properties.",
                 "source_files": ["inst/SCIENTIFIC_SPEC.md"], "depends_on": ["GF-01"],
                 "theorems": []}]}

    def inspect(self):
        (self.root / "verification/status.json").write_text(json.dumps(self.plan))
        return checker.inspect_project(self.root)

    def test_model_ledger_and_unblocked_next_obligation(self):
        self.assertEqual(self.inspect(), self.plan)

    def test_no_empty_or_swapped_theorem_set(self):
        backend()  # These controls exercise the model backend, not the scaffold policy.
        for names in [[], ["True.intro"], self.plan["checked_theorems"] * 2]:
            with self.subTest(names=names):
                self.plan["checked_theorems"] = names
                with self.assertRaises(ValueError):
                    self.inspect()

    def test_no_approval_or_production_upgrade(self):
        backend()
        for key, value in [("human_review", "approved"), ("implementation_connection", "proved"),
                           ("proof_toolchain", "leanprover/lean4:stable")]:
            original = self.plan[key]
            self.plan[key] = value
            with self.subTest(field=key), self.assertRaises(ValueError):
                self.inspect()
            self.plan[key] = original

    def test_no_proof_credit_for_another_obligation(self):
        backend()
        self.plan["obligations"][0]["id"] = "GF-03"
        self.plan["obligations"][1]["depends_on"] = ["GF-03"]
        with self.assertRaises(ValueError):
            self.inspect()


class RealProofControls(unittest.TestCase):
    def setUp(self):
        if PROJECT is None:
            self.skipTest("Use --project to run real Lean mutation controls")
        self.b = backend()
        temporary = tempfile.TemporaryDirectory(prefix="gf01-mutation-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        shutil.copy2(PROJECT / "package-source.json", self.root)
        shutil.copytree(PROJECT / "verification", self.root / "verification",
                        ignore=shutil.ignore_patterns(".lake"))
        # Reuse immutable dependency checkouts, never the project's build products.
        (self.root / "verification/.lake").mkdir()
        (self.root / "verification/.lake/packages").symlink_to(
            (PROJECT / "verification/.lake/packages").resolve(), target_is_directory=True)

    def replace(self, path, old, new):
        target = self.root / "verification" / path
        source = target.read_text()
        self.assertEqual(source.count(old), 1, f"Mutation anchor drift: {path}")
        target.write_text(source.replace(old, new))

    def check(self):
        return self.b.check_proofs(self.root)

    def test_clean_proof(self):
        result = self.check()
        self.assertEqual(list(result["theorems"]), list(self.b.THEOREM_TYPES))
        self.assertIn("GeneFunnel.Examples.boundary_checks", result["examples"])
        self.assertEqual(result["kernel_replay"], ["leanchecker", "--fresh", "Examples"])

    def test_missing_declaration(self):
        self.replace("Claims.lean", "theorem exact_score_eq_spec", "theorem renamed_score_eq_spec")
        with self.assertRaisesRegex(ValueError, "Audit|declaration"):
            self.check()

    def test_admitted_proof(self):
        self.replace("Claims.lean", "GeneFunnel.Proof.computational_eq_spec xs hx.1", "by sorry")
        with self.assertRaisesRegex(ValueError, "sorry|axiom"):
            self.check()

    def test_vacuous_precondition(self):
        self.replace("Claims.lean",
                     "theorem exact_score_eq_spec (xs : List Rat) (hx : GeneFunnel.Spec.Admissible xs)",
                     "theorem exact_score_eq_spec (extra : False) (xs : List Rat) (_hx : GeneFunnel.Spec.Admissible xs)")
        self.replace("Claims.lean", "GeneFunnel.Proof.computational_eq_spec xs hx.1", "by cases extra")
        with self.assertRaisesRegex(ValueError, "Audit"):
            self.check()

    def test_transitive_custom_axiom(self):
        self.replace("Proof/Equivalence.lean", "namespace GeneFunnel.Proof",
                     "namespace GeneFunnel.Proof\n\naxiom injected : False\n\ntheorem hidden_bridge : False := injected")
        self.replace("Claims.lean", "GeneFunnel.Proof.computational_eq_spec xs hx.1",
                     "False.elim (And.left (And.intro GeneFunnel.Proof.hidden_bridge hx))")
        with self.assertRaisesRegex(ValueError, "Unexpected axioms"):
            self.check()

    def test_altered_implementation_ignores_stale_build(self):
        shutil.copytree(PROJECT / "verification/.lake/build",
                        self.root / "verification/.lake/build")
        self.assertTrue((self.root / "verification/.lake/build/lib/lean/Claims.olean").is_file())
        self.replace("Impl/Kernel.lean", "(xs.length : Rat) * below.sum",
                     "((xs.length : Rat) + 1) * below.sum")
        with self.assertRaisesRegex(ValueError, "Equivalence"):
            self.check()

    def test_mean_ties_cannot_enter_below_set(self):
        self.replace("Impl/Kernel.lean", "x < xs.sum", "x <= xs.sum")
        with self.assertRaisesRegex(ValueError, "Equivalence|Examples"):
            self.check()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, help="GeneFunnel publication with installed Lean dependencies")
    args, rest = parser.parse_known_args()
    PROJECT = args.project.resolve() if args.project else None
    unittest.main(argv=[sys.argv[0], *rest])
