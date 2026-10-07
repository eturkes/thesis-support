#!/usr/bin/env python3
"""Separate exact-type and mutation controls for scalar floor/count conversion."""
import argparse
import importlib.util
from pathlib import Path
import re
import sys
import tempfile
import unittest

import proof_backend as backend

spec = importlib.util.spec_from_file_location("count_base", Path(__file__).with_name("test-proof-gate.py"))
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
NAMES = [
    "GeneFunnel.CountConversion.coerce_iff",
    "GeneFunnel.CountConversion.coerce_integer",
    "GeneFunnel.CountConversion.floor_exact",
    "GeneFunnel.CountConversion.threshold_value",
    "GeneFunnel.CountConversion.threshold_safe",
    "GeneFunnel.CountConversion.threshold_refines",
]


class CountRegistry(unittest.TestCase):
    def test_separate_fixed_registry(self):
        self.assertEqual(list(backend.COUNT_TYPES), NAMES)
        self.assertEqual(len(backend.THEOREM_TYPES), 24)
        self.assertEqual(len(backend.SUPPORTING_TYPES), 3)
        self.assertEqual(len(backend.COVERAGE_TYPES), 3)
        self.assertEqual(len(backend.BINARY64_TYPES), 7)
        self.assertEqual(len(backend.ENCODING_TYPES), 6)
        self.assertNotIn("GF-04", backend.OBLIGATION_THEOREMS)

    def test_fresh_closure(self):
        for module in ("CountSpec", "Impl.CountConversion", "Proof.CountConversion", "Proof.CountExamples"):
            self.assertIn(module, backend.MODULES)
        self.assertIn("GeneFunnel.CountConversion.boundary_checks", backend.EXAMPLES)
        self.assertEqual(backend.REPLAY, ["leanchecker", "--fresh", "Examples"])

    def test_types_kinds_and_axioms(self):
        audit = backend.audit_source()
        for name in NAMES:
            self.assertIn(f"#check ({name} : ", audit)
            self.assertIn(f"env.find? `{name}", audit)
            self.assertIn(f"#print axioms {name}", audit)

    def test_independent_specification_imports(self):
        with tempfile.TemporaryDirectory(prefix="count-import-control-") as directory:
            root = Path(directory)
            for module in backend.MODULES:
                path = root / (module.replace(".", "/") + ".lean")
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("import Mathlib.Data.Rat.Defs\n")
            for filename in ("lean-toolchain", "lakefile.toml", "lake-manifest.json", "CONTRACT.md", "status.json"):
                (root / filename).write_text("placeholder\n")
            path = root / "CountSpec.lean"
            path.write_text("import Mathlib.Data.Rat.Defs\n")
            self.assertIn("CountSpec.lean", backend.source_snapshot(root))
            for dependency in ("Impl.CountConversion", "Proof.CountConversion", "Binary64Spec",
                               "CoverageSpec", "CountSpec"):
                with self.subTest(dependency=dependency):
                    path.write_text(f"import {dependency}\n")
                    with self.assertRaisesRegex(ValueError, "independent"):
                        backend.source_snapshot(root)


class CountControls(unittest.TestCase):
    setUp = base.RealProofControls.setUp
    replace = base.RealProofControls.replace
    check = base.RealProofControls.check

    def test_report(self):
        report = self.check()
        self.assertEqual(list(report["count_theorems"]), NAMES)
        self.assertIn("count_registry_sha256", report)
        self.assertNotIn("GF-04", report["obligations"])
        self.assertEqual(len(report["theorems"]), 24)
        self.assertEqual(len(report["supporting_theorems"]), 3)
        self.assertEqual(len(report["coverage_theorems"]), 3)
        self.assertEqual(len(report["binary64_theorems"]), 7)
        self.assertEqual(len(report["encoding_theorems"]), 6)

    def check_declaration(self, short: str):
        self.assertIn(f"GeneFunnel.CountConversion.{short}", NAMES)
        path = self.root / "verification/Proof/CountConversion.lean"
        original = path.read_text()
        anchor = f"theorem {short}"
        self.assertEqual(len(re.findall(rf"\b{re.escape(anchor)}\b", original)), 1)
        for replacement in (f"theorem renamed_{short}", f"theorem {short} (_extra : False)",
                            f"opaque {short}"):
            with self.subTest(name=short, replacement=replacement):
                self.replace("Proof/CountConversion.lean", anchor, replacement)
                try:
                    with self.assertRaisesRegex(ValueError, "CountConversion|CountExamples|Audit|Missing theorem"):
                        self.check()
                finally:
                    path.write_text(original)

    def test_declaration_coerce_iff(self):
        self.check_declaration("coerce_iff")

    def test_declaration_coerce_integer(self):
        self.check_declaration("coerce_integer")

    def test_declaration_floor_exact(self):
        self.check_declaration("floor_exact")

    def test_declaration_threshold_value(self):
        self.check_declaration("threshold_value")

    def test_declaration_threshold_safe(self):
        self.check_declaration("threshold_safe")

    def test_declaration_threshold_refines(self):
        self.check_declaration("threshold_refines")

    def test_conversion_and_threshold_mutations(self):
        mutations = [
            ("CountSpec.lean", "x < (n : Rat) + 1", "x <= (n : Rat) + 1"),
            ("Impl/CountConversion.lean", "x <= 2147483647", "x <= 2147483648"),
            ("Impl/CountConversion.lean", "some (Nat.floor x)", "some (Nat.ceil x)"),
            ("Impl/CountConversion.lean", "round (Nat.floor x : Rat)", "round ((Nat.floor x : Rat) + 1)"),
            ("Impl/CountConversion.lean", "max (minimum : Rat)", "min (minimum : Rat)"),
            ("Impl/CountConversion.lean", "round (candidate / declared) < cutoff",
             "round (candidate / declared) <= cutoff"),
            ("Impl/CountConversion.lean", "then 1 else 0", "then 2 else 0"),
            ("Proof/CountExamples.lean", "coerceCount (7 / 2) = some 3", "coerceCount (7 / 2) = some 4"),
        ]
        for filename, old, new in mutations:
            path = self.root / "verification" / filename
            original = path.read_text()
            with self.subTest(filename=filename, replacement=new):
                self.replace(filename, old, new)
                try:
                    with self.assertRaisesRegex(ValueError, "CountConversion|CountExamples|Audit"):
                        self.check()
                finally:
                    path.write_text(original)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path)
    args, rest = parser.parse_known_args()
    base.PROJECT = args.project.resolve() if args.project else None
    unittest.main(argv=[sys.argv[0], *rest])
