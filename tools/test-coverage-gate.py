#!/usr/bin/env python3
"""Separate controls for conditional GF-04 coverage refinement; no primary proof credit."""
import argparse
import importlib.util
from pathlib import Path
import sys
import unittest
import proof_backend as backend

spec = importlib.util.spec_from_file_location("coverage_base", Path(__file__).with_name("test-proof-gate.py"))
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
NAMES = ["GeneFunnel.Coverage.threshold_refines_rounded_policy",
         "GeneFunnel.Coverage.threshold_within_count_limit",
         "GeneFunnel.Coverage.rounding_disagreement_bound"]


class CoverageRegistry(unittest.TestCase):
    def test_separate_fixed_registry(self):
        self.assertEqual(list(backend.COVERAGE_TYPES), NAMES)
        self.assertEqual(len(backend.THEOREM_TYPES), 24)
        self.assertEqual(len(backend.SUPPORTING_TYPES), 3)
        self.assertNotIn("GF-04", backend.OBLIGATION_THEOREMS)

    def test_fresh_closure(self):
        for module in ("CoverageSpec", "Impl.Coverage", "Proof.Coverage", "Proof.CoverageExamples"):
            self.assertIn(module, backend.MODULES)
        self.assertIn("GeneFunnel.Coverage.rounding_witnesses", backend.EXAMPLES)
        self.assertEqual(backend.REPLAY, ["leanchecker", "--fresh", "Examples"])

    def test_types_kinds_and_axioms(self):
        audit = backend.audit_source()
        for name in NAMES:
            self.assertIn(f"#check ({name} : ", audit)
            self.assertIn(f"env.find? `{name}", audit)
            self.assertIn(f"#print axioms {name}", audit)


class CoverageControls(unittest.TestCase):
    setUp = base.RealProofControls.setUp
    replace = base.RealProofControls.replace
    check = base.RealProofControls.check

    def test_report(self):
        report = self.check()
        self.assertEqual(list(report["coverage_theorems"]), NAMES)
        self.assertIn("coverage_registry_sha256", report)
        self.assertNotIn("GF-04", report["obligations"])

    def test_missing_weakened_and_wrong_kind(self):
        path = self.root / "verification/Proof/Coverage.lean"
        original = path.read_text()
        for name in NAMES:
            short = name.rsplit(".", 1)[1]
            for replacement in (f"theorem renamed_{short} (", f"theorem {short} (_extra : False) (",
                                f"opaque {short} ("):
                with self.subTest(name=name, replacement=replacement):
                    self.replace("Proof/Coverage.lean", f"theorem {short} (", replacement)
                    try:
                        with self.assertRaisesRegex(ValueError, "Coverage|Audit|Missing theorem"):
                            self.check()
                    finally:
                        path.write_text(original)

    def test_algorithm_and_spec_mutations(self):
        mutations = [
            ("Impl/Coverage.lean", "round ((candidate : Rat) / declared) < cutoff",
             "round ((candidate : Rat) / declared) <= cutoff"),
            ("Impl/Coverage.lean", "then candidate + 1 else candidate", "then candidate else candidate"),
            ("Impl/Coverage.lean", "max minimum base", "min minimum base"),
            ("CoverageSpec.lean", "minimum <= observed ∧ cutoff <= round",
             "minimum < observed ∧ cutoff <= round"),
            ("CoverageSpec.lean", "productError + quotientError < 1",
             "productError + quotientError < 2"),
            ("Proof/CoverageExamples.lean", "¬ExactAccepted 3 2 (7 / 10) 2",
             "ExactAccepted 3 2 (7 / 10) 2"),
            ("CoverageSpec.lean", "import Mathlib.Data.Rat.Defs", "import Impl.Coverage"),
        ]
        for filename, old, new in mutations:
            path = self.root / "verification" / filename
            original = path.read_text()
            with self.subTest(filename=filename, replacement=new):
                self.replace(filename, old, new)
                try:
                    with self.assertRaisesRegex(ValueError, "Coverage|independent"):
                        self.check()
                finally:
                    path.write_text(original)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path)
    args, rest = parser.parse_known_args()
    base.PROJECT = args.project.resolve() if args.project else None
    unittest.main(argv=[sys.argv[0], *rest])
