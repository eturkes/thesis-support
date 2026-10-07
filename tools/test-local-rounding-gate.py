#!/usr/bin/env python3
"""Separate exact-type and mutation controls for operand-local rounding."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import importlib.util
from pathlib import Path
import re
import sys
import tempfile
import unittest

import proof_backend as backend

spec = importlib.util.spec_from_file_location("local_rounding_base", Path(__file__).with_name("test-proof-gate.py"))
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
NAMES = [
    "GeneFunnel.LocalRounding.nearest_on_exists",
    "GeneFunnel.LocalRounding.completion_exists",
    "GeneFunnel.LocalRounding.threshold_transfer",
    "GeneFunnel.LocalRounding.threshold_safe",
    "GeneFunnel.LocalRounding.threshold_refines",
    "GeneFunnel.LocalRounding.threshold_local",
]


def expect_mutation_failure(case, check, pattern):
    with case.assertRaisesRegex(ValueError, pattern) as rejection:
        check()
    case.assertNotIn("Cannot run ", str(rejection.exception))
    if str(rejection.exception).startswith("Proof command failed ("):
        case.assertRegex(str(rejection.exception), r"^Proof command failed \(1\):")


class LocalRoundingRegistry(unittest.TestCase):
    def test_runtime_errors_are_not_mutation_evidence(self):
        for message in (
            "Cannot run elan: Proof/LocalRounding.lean timed out",
            "Cannot run elan: Audit.lean timed out",
            "Proof command failed (-9): elan Proof/LocalRounding.lean",
            "Proof command failed (137): elan Audit.lean",
        ):
            def unavailable():
                raise ValueError(message)
            with self.subTest(message=message), self.assertRaises(AssertionError):
                expect_mutation_failure(self, unavailable, "LocalRounding|Audit")

    def test_separate_fixed_registry(self):
        self.assertEqual(list(backend.LOCAL_ROUNDING_TYPES), NAMES)
        self.assertEqual(len(backend.THEOREM_TYPES), 24)
        self.assertEqual(len(backend.SUPPORTING_TYPES), 3)
        self.assertEqual(len(backend.COVERAGE_TYPES), 3)
        self.assertEqual(len(backend.BINARY64_TYPES), 7)
        self.assertEqual(len(backend.ENCODING_TYPES), 6)
        self.assertEqual(len(backend.COUNT_TYPES), 6)
        self.assertNotIn("GF-04", backend.OBLIGATION_THEOREMS)

    def test_fresh_closure(self):
        for module in ("LocalRoundingSpec", "Impl.LocalRounding", "Proof.LocalRounding", "Proof.LocalRoundingExamples"):
            self.assertIn(module, backend.MODULES)
        for short in ("boundary_checks", "failure_checks"):
            self.assertIn(f"GeneFunnel.LocalRounding.{short}", backend.EXAMPLES)
        self.assertEqual(backend.REPLAY, ["leanchecker", "--fresh", "Examples"])

    def test_types_kinds_and_axioms(self):
        audit = backend.audit_source()
        for name in NAMES:
            self.assertIn(f"#check ({name} : ", audit)
            self.assertIn(f"env.find? `{name}", audit)
            self.assertIn(f"#print axioms {name}", audit)

    def test_independent_specification_imports(self):
        with tempfile.TemporaryDirectory(prefix="local-rounding-import-control-") as directory:
            root = Path(directory)
            for module in backend.MODULES:
                path = root / (module.replace(".", "/") + ".lean")
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("import Mathlib.Data.Rat.Defs\n")
            for filename in ("lean-toolchain", "lakefile.toml", "lake-manifest.json", "CONTRACT.md", "status.json"):
                (root / filename).write_text("placeholder\n")
            path = root / "LocalRoundingSpec.lean"
            path.write_text("import Binary64Spec\n")
            self.assertIn("LocalRoundingSpec.lean", backend.source_snapshot(root))
            for dependency in ("Impl.LocalRounding", "Proof.LocalRounding", "CoverageSpec",
                               "CountSpec", "LocalRoundingSpec"):
                with self.subTest(dependency=dependency):
                    path.write_text(f"import {dependency}\n")
                    with self.assertRaisesRegex(ValueError, "independent"):
                        backend.source_snapshot(root)


class LocalRoundingControls(unittest.TestCase):
    setUp = base.RealProofControls.setUp
    replace = base.RealProofControls.replace
    check = base.RealProofControls.check

    def test_report(self):
        report = self.check()
        self.assertEqual(list(report["local_rounding_theorems"]), NAMES)
        self.assertIn("local_rounding_registry_sha256", report)
        self.assertNotIn("GF-04", report["obligations"])
        self.assertEqual(len(report["theorems"]), 24)
        self.assertEqual(len(report["supporting_theorems"]), 3)
        self.assertEqual(len(report["coverage_theorems"]), 3)
        self.assertEqual(len(report["binary64_theorems"]), 7)
        self.assertEqual(len(report["encoding_theorems"]), 6)
        self.assertEqual(len(report["count_theorems"]), 6)

    def check_declaration(self, short: str):
        self.assertIn(f"GeneFunnel.LocalRounding.{short}", NAMES)
        path = self.root / "verification/Proof/LocalRounding.lean"
        original = path.read_text()
        anchor = f"theorem {short}"
        self.assertEqual(len(re.findall(rf"\b{re.escape(anchor)}\b", original)), 1)
        for replacement in (f"theorem renamed_{short}", f"theorem {short} (_extra : False)",
                            f"opaque {short}"):
            with self.subTest(name=short, replacement=replacement):
                self.replace("Proof/LocalRounding.lean", anchor, replacement)
                try:
                    expect_mutation_failure(self, self.check, "LocalRounding|Audit|Missing theorem")
                finally:
                    path.write_text(original)

    def test_declaration_nearest_on_exists(self):
        self.check_declaration("nearest_on_exists")

    def test_declaration_completion_exists(self):
        self.check_declaration("completion_exists")

    def test_declaration_threshold_transfer(self):
        self.check_declaration("threshold_transfer")

    def test_declaration_threshold_safe(self):
        self.check_declaration("threshold_safe")

    def test_declaration_threshold_refines(self):
        self.check_declaration("threshold_refines")

    def test_declaration_threshold_local(self):
        self.check_declaration("threshold_local")

    def test_operation_mutations(self):
        mutations = [
            ("LocalRoundingSpec.lean", "0 <= x", "0 < x"),
            ("LocalRoundingSpec.lean", "x <= 2147483647", "x <= 1"),
            ("LocalRoundingSpec.lean", "∧ GeneFunnel.Binary64.Representable y", "∧ True"),
            ("LocalRoundingSpec.lean", "cutoff <= quotient", "cutoff < quotient"),
            ("Impl/LocalRounding.lean", "round (Nat.floor product : Rat)", "round ((Nat.floor product : Rat) + 1)"),
            ("Impl/LocalRounding.lean", "max (minimum : Rat)", "min (minimum : Rat)"),
            ("Impl/LocalRounding.lean", "round (candidate / declared)", "round (cutoff / declared)"),
            ("Impl/LocalRounding.lean", "quotient < cutoff", "quotient <= cutoff"),
            ("Impl/LocalRounding.lean", "then 1 else 0", "then 2 else 0"),
            ("Impl/LocalRounding.lean", "let product <- round (cutoff * declared)",
             "let product := (round (cutoff * declared)).getD 0"),
            ("Impl/LocalRounding.lean", "let floored <- round (Nat.floor product : Rat)",
             "let floored := (round (Nat.floor product : Rat)).getD 0"),
            ("Impl/LocalRounding.lean", "let quotient <- round (candidate / declared)",
             "let quotient := (round (candidate / declared)).getD 0"),
            ("Impl/LocalRounding.lean", "let result <- round (candidate + if quotient < cutoff then 1 else 0)",
             "let result := (round (candidate + if quotient < cutoff then 1 else 0)).getD 0"),
            ("Proof/LocalRoundingExamples.lean", "round (-1) = none", "round (-1) = some 0"),
        ]
        # Each worker owns a separate source snapshot; dependency checkouts are read-only.
        with ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(self.reject_mutation, mutations))

    def reject_mutation(self, mutation):
        control = type(self)("test_operation_mutations")
        try:
            control.setUp()
            control.replace(*mutation)
            expect_mutation_failure(control, control.check, "LocalRounding|Audit")
        finally:
            control.doCleanups()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path)
    args, rest = parser.parse_known_args()
    base.PROJECT = args.project.resolve() if args.project else None
    unittest.main(argv=[sys.argv[0], *rest])
