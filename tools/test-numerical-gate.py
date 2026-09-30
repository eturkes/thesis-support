#!/usr/bin/env python3
"""Registry and mutation controls for supporting GF-04 invariants, not production refinement."""
import argparse
import importlib.util
from pathlib import Path
import sys
import unittest
import proof_backend as backend

spec = importlib.util.spec_from_file_location("proof_controls", Path(__file__).with_name("test-proof-gate.py"))
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
NAMES = ["GeneFunnel.Numerical.exact_mean_unchanged", "GeneFunnel.Numerical.bounded_below_count",
         "GeneFunnel.Numerical.maximum_below_count"]


class NumericalRegistry(unittest.TestCase):
    def test_support_does_not_close_production_obligation(self):
        self.assertEqual(list(backend.SUPPORTING_TYPES), NAMES)
        self.assertEqual(len(backend.THEOREM_TYPES), 24)
        self.assertNotIn("GF-04", backend.OBLIGATION_THEOREMS)

    def test_support_is_in_fresh_build_and_replay_closure(self):
        for name in ("Impl.Numerical", "Proof.Numerical", "Proof.NumericalExamples"):
            self.assertIn(name, backend.MODULES)
        for name in ("GeneFunnel.Numerical.boundary_checks", "GeneFunnel.Numerical.coverage_boundary_gap"):
            self.assertIn(name, backend.EXAMPLES)
        self.assertEqual(backend.REPLAY, ["leanchecker", "--fresh", "Examples"])

    def test_support_types_kinds_and_axioms_are_audited(self):
        audit = backend.audit_source()
        for name in NAMES:
            self.assertIn(f"#check ({name} : ", audit)
            self.assertIn(f"env.find? `{name}", audit)
            self.assertIn(f"#print axioms {name}", audit)


class NumericalControls(unittest.TestCase):
    # Reuse snapshot helpers without inheriting or rerunning the legacy test cases.
    setUp = base.RealProofControls.setUp
    replace = base.RealProofControls.replace
    check = base.RealProofControls.check

    def test_supporting_report(self):
        report = self.check()
        self.assertEqual(list(report["supporting_theorems"]), NAMES)
        self.assertIn("numerical_registry_sha256", report)
        self.assertNotIn("GF-04", report["obligations"])

    def test_missing_or_weakened_supporting_claims(self):
        path = self.root / "verification/Proof/Numerical.lean"
        original = path.read_text()
        for name in NAMES:
            short = name.rsplit(".", 1)[1]
            for replacement in (f"theorem renamed_{short} (", f"theorem {short} (_extra : False) ("):
                with self.subTest(name=name, replacement=replacement):
                    self.replace("Proof/Numerical.lean", f"theorem {short} (", replacement)
                    try:
                        with self.assertRaisesRegex(ValueError, "Numerical|Audit"):
                            self.check()
                    finally:
                        path.write_text(original)

    def test_supporting_kind(self):
        self.replace("Proof/Numerical.lean", "theorem exact_mean_unchanged", "opaque exact_mean_unchanged")
        with self.assertRaisesRegex(ValueError, "Missing theorem declaration"):
            self.check()

    def test_numerical_and_detailed_mutations(self):
        mutations = [
            ("Impl/Numerical.lean", "min estimate cap", "estimate + 0 * cap"),
            ("Proof/NumericalExamples.lean", "(2001 : Rat) / 1000", "(1999 : Rat) / 1000"),
            ("Proof/NumericalExamples.lean", "(7 : Rat) / 50 < 1261007895663739",
             "(7 : Rat) / 50 < 1261007895663738"),
            ("ObservationSpec.lean", "then .detailed cells sets", "then .detailed cells sets.reverse"),
        ]
        for filename, old, new in mutations:
            path = self.root / "verification" / filename
            original = path.read_text()
            with self.subTest(filename=filename):
                self.replace(filename, old, new)
                try:
                    with self.assertRaisesRegex(ValueError, "Numerical|Examples"):
                        self.check()
                finally:
                    path.write_text(original)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path)
    args, rest = parser.parse_known_args()
    base.PROJECT = args.project.resolve() if args.project else None
    unittest.main(argv=[sys.argv[0], *rest])
