#!/usr/bin/env python3
"""Separate audit controls for finite binary64 arithmetic, not R production verification."""
import argparse
import importlib.util
from pathlib import Path
import re
import sys
import tempfile
import unittest
import proof_backend as backend

spec = importlib.util.spec_from_file_location("binary64_base", Path(__file__).with_name("test-proof-gate.py"))
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
NAMES = ["GeneFunnel.Binary64.integer_representable", "GeneFunnel.Binary64.nearest_exists", "GeneFunnel.Binary64.nearest_monotone",
         "GeneFunnel.Binary64.nearest_fixed", "GeneFunnel.Binary64.rounding_assumptions",
         "GeneFunnel.Binary64.threshold_refines", "GeneFunnel.Binary64.threshold_bounded"]


class Binary64Registry(unittest.TestCase):
    def test_separate_fixed_registry(self):
        self.assertEqual(list(backend.BINARY64_TYPES), NAMES)
        self.assertEqual(len(backend.THEOREM_TYPES), 24)
        self.assertEqual(len(backend.SUPPORTING_TYPES), 3)
        self.assertEqual(len(backend.COVERAGE_TYPES), 3)
        self.assertNotIn("GF-04", backend.OBLIGATION_THEOREMS)

    def test_fresh_closure(self):
        for module in ("Binary64Spec", "Proof.Binary64", "Proof.Binary64Examples"):
            self.assertIn(module, backend.MODULES)
        self.assertIn("GeneFunnel.Binary64.boundary_checks", backend.EXAMPLES)
        self.assertEqual(backend.REPLAY, ["leanchecker", "--fresh", "Examples"])

    def test_types_kinds_and_axioms(self):
        audit = backend.audit_source()
        for name in NAMES:
            self.assertIn(f"#check ({name} : ", audit)
            self.assertIn(f"env.find? `{name}", audit)
            self.assertIn(f"#print axioms {name}", audit)

    def test_independent_specification_imports(self):
        with tempfile.TemporaryDirectory(prefix="binary64-import-control-") as directory:
            root = Path(directory)
            for module in backend.MODULES:
                path = root / (module.replace(".", "/") + ".lean")
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("import Mathlib.Data.Rat.Defs\n")
            for filename in ("lean-toolchain", "lakefile.toml", "lake-manifest.json", "CONTRACT.md", "status.json"):
                (root / filename).write_text("placeholder\n")
            path = root / "Binary64Spec.lean"
            path.write_text("import Mathlib.Data.Rat.Defs\n")
            self.assertIn("Binary64Spec.lean", backend.source_snapshot(root))
            for dependency in ("Impl.Coverage", "Proof.Coverage", "CoverageSpec", "Binary64Spec"):
                with self.subTest(dependency=dependency):
                    path.write_text(f"import {dependency}\n")
                    with self.assertRaisesRegex(ValueError, "independent"):
                        backend.source_snapshot(root)


class Binary64Controls(unittest.TestCase):
    setUp = base.RealProofControls.setUp
    replace = base.RealProofControls.replace
    check = base.RealProofControls.check

    def test_report(self):
        report = self.check()
        self.assertEqual(list(report["binary64_theorems"]), NAMES)
        self.assertIn("binary64_registry_sha256", report)
        self.assertNotIn("GF-04", report["obligations"])
        self.assertEqual(len(report["theorems"]), 24)
        self.assertEqual(len(report["supporting_theorems"]), 3)
        self.assertEqual(len(report["coverage_theorems"]), 3)

    def test_missing_weakened_and_wrong_kind(self):
        path = self.root / "verification/Proof/Binary64.lean"
        original = path.read_text()
        for name in NAMES:
            short = name.rsplit(".", 1)[1]
            anchor = f"theorem {short}"
            self.assertEqual(len(re.findall(rf"\b{re.escape(anchor)}\b", original)), 1)
            for replacement in (f"theorem renamed_{short}", f"theorem {short} (_extra : False)",
                                f"opaque {short}"):
                with self.subTest(name=name, replacement=replacement):
                    self.replace("Proof/Binary64.lean", anchor, replacement)
                    try:
                        with self.assertRaisesRegex(ValueError, "Binary64|Audit|Missing theorem"):
                            self.check()
                    finally:
                        path.write_text(original)


    def test_format_nearest_and_coverage_mutations(self):
        mutations = [
            ("Binary64Spec.lean", "m < 2 ^ 53", "m < 2 ^ 52"),
            ("Binary64Spec.lean", "e < 2046", "e < 1074"),
            ("Binary64Spec.lean", "Representable (round x) ∧", "True ∧"),
            ("Binary64Spec.lean", "|round x - x| <= |y - x|", "|round x - x| <= 2 * |y - x|"),
            ("Proof/Binary64.lean", "      (1 / 4194304) ((declared : Rat) / 4503599627370496) := by",
             "      (1 / 8388608) ((declared : Rat) / 4503599627370496) := by"),
            ("Proof/Binary64.lean", "(h : Nearest round) (hd : 0 < declared) (hlimit : declared <= 2147483647)",
             "(h : Nearest round) (hd : 0 < declared) (hlimit : declared <= 9007199254740992)"),
            ("Proof/Binary64.lean", "minimum (Nat.floor (round (cutoff * declared)))\n      cutoff <= observed",
             "minimum (Nat.floor (round (cutoff * declared)) + 1)\n      cutoff <= observed"),
            ("Proof/Binary64Examples.lean", "Representable 1 ∧ Representable (1 / (2 : Rat) ^ 1074)",
             "Representable 1 ∧ Representable (1 / (2 : Rat) ^ 1075)"),
        ]
        for filename, old, new in mutations:
            path = self.root / "verification" / filename
            original = path.read_text()
            with self.subTest(filename=filename, replacement=new):
                self.replace(filename, old, new)
                try:
                    with self.assertRaisesRegex(ValueError, "Binary64|Audit"):
                        self.check()
                finally:
                    path.write_text(original)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path)
    args, rest = parser.parse_known_args()
    base.PROJECT = args.project.resolve() if args.project else None
    unittest.main(argv=[sys.argv[0], *rest])
