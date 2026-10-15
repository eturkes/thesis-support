#!/usr/bin/env python3
"""Separate exact-type and mutation controls for executable nearest-even rounding."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import importlib.util
from pathlib import Path
import re
import sys
import tempfile
import unittest

import proof_backend as backend

spec = importlib.util.spec_from_file_location("rounding_control_base", Path(__file__).with_name("test-local-rounding-gate.py"))
local = importlib.util.module_from_spec(spec)
spec.loader.exec_module(local)
base = local.base
expect_mutation_failure = local.expect_mutation_failure
NAMES = [
    "GeneFunnel.Rounding.word_even_iff",
    "GeneFunnel.Rounding.roundWord_correct",
    "GeneFunnel.Rounding.round_none_iff",
    "GeneFunnel.Rounding.nearest_on",
    "GeneFunnel.Rounding.round_fixed",
    "GeneFunnel.Rounding.threshold_safe",
    "GeneFunnel.Rounding.threshold_refines",
]
PREVIOUS = (
    ("THEOREM_TYPES", "theorems", 24),
    ("SUPPORTING_TYPES", "supporting_theorems", 3),
    ("COVERAGE_TYPES", "coverage_theorems", 3),
    ("BINARY64_TYPES", "binary64_theorems", 7),
    ("ENCODING_TYPES", "encoding_theorems", 6),
    ("COUNT_TYPES", "count_theorems", 6),
    ("LOCAL_ROUNDING_TYPES", "local_rounding_theorems", 6),
    ("NEIGHBOR_TYPES", "neighbor_theorems", 6),
)


class RoundingRegistry(unittest.TestCase):
    def test_runtime_errors_are_not_mutation_evidence(self):
        for message in (
            "Cannot run elan: Proof/Rounding.lean timed out",
            "Cannot run elan: Audit.lean timed out",
            "Proof command failed (-9): elan Proof/Rounding.lean",
            "Proof command failed (137): elan Audit.lean",
        ):
            def unavailable():
                raise ValueError(message)
            with self.subTest(message=message), self.assertRaises(AssertionError):
                expect_mutation_failure(self, unavailable, "Rounding|Audit")

    def test_separate_fixed_registry(self):
        self.assertEqual(list(backend.ROUNDING_TYPES), NAMES)
        for registry, _, count in PREVIOUS:
            self.assertEqual(len(getattr(backend, registry)), count)
        self.assertNotIn("GF-04", backend.OBLIGATION_THEOREMS)

    def test_fresh_closure(self):
        for module in ("RoundingSpec", "Impl.Rounding", "Proof.Rounding", "Proof.RoundingExamples"):
            self.assertIn(module, backend.MODULES)
        for short in ("boundary_checks", "rejection_checks", "threshold_checks"):
            self.assertIn(f"GeneFunnel.Rounding.{short}", backend.EXAMPLES)
        self.assertEqual(backend.REPLAY, ["leanchecker", "--fresh", "Examples"])

    def test_types_kinds_and_axioms(self):
        audit = backend.audit_source()
        for name in NAMES:
            self.assertIn(f"#check ({name} : ", audit)
            self.assertIn(f"env.find? `{name}", audit)
            self.assertIn(f"#print axioms {name}", audit)

    def test_independent_specification_imports(self):
        with tempfile.TemporaryDirectory(prefix="rounding-import-control-") as directory:
            root = Path(directory)
            for module in backend.MODULES:
                path = root / (module.replace(".", "/") + ".lean")
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("import Mathlib.Data.Rat.Defs\n")
            for filename in ("lean-toolchain", "lakefile.toml", "lake-manifest.json", "CONTRACT.md", "status.json"):
                (root / filename).write_text("placeholder\n")
            path = root / "RoundingSpec.lean"
            path.write_text("import Binary64Spec\nimport Binary64EncodingSpec\n")
            self.assertIn("RoundingSpec.lean", backend.source_snapshot(root))
            for dependency in ("Impl.Rounding", "Proof.Rounding", "NeighborSpec",
                               "LocalRoundingSpec", "CountSpec", "RoundingSpec"):
                with self.subTest(dependency=dependency):
                    path.write_text(f"import {dependency}\n")
                    with self.assertRaisesRegex(ValueError, "independent"):
                        backend.source_snapshot(root)


class RoundingControls(unittest.TestCase):
    setUp = base.RealProofControls.setUp
    replace = base.RealProofControls.replace
    check = base.RealProofControls.check

    def test_report(self):
        report = self.check()
        self.assertEqual(list(report["rounding_theorems"]), NAMES)
        self.assertIn("rounding_registry_sha256", report)
        self.assertNotIn("GF-04", report["obligations"])
        for _, key, count in PREVIOUS:
            self.assertEqual(len(report[key]), count)

    def check_declaration(self, short: str):
        self.assertIn(f"GeneFunnel.Rounding.{short}", NAMES)
        path = self.root / "verification/Proof/Rounding.lean"
        original = path.read_text()
        anchor = f"theorem {short}"
        self.assertEqual(len(re.findall(rf"\b{re.escape(anchor)}\b", original)), 1)
        for replacement in (f"theorem renamed_{short}", f"theorem {short} (_extra : False)",
                            f"opaque {short}"):
            with self.subTest(name=short, replacement=replacement):
                self.replace("Proof/Rounding.lean", anchor, replacement)
                try:
                    expect_mutation_failure(self, self.check, "Rounding|Audit|Missing theorem")
                finally:
                    path.write_text(original)

    def test_declaration_word_even_iff(self):
        self.check_declaration("word_even_iff")

    def test_declaration_roundWord_correct(self):
        self.check_declaration("roundWord_correct")

    def test_declaration_round_none_iff(self):
        self.check_declaration("round_none_iff")

    def test_declaration_nearest_on(self):
        self.check_declaration("nearest_on")

    def test_declaration_round_fixed(self):
        self.check_declaration("round_fixed")

    def test_declaration_threshold_safe(self):
        self.check_declaration("threshold_safe")

    def test_declaration_threshold_refines(self):
        self.check_declaration("threshold_refines")

    def test_operation_mutations(self):
        mutations = [
            ("Impl/Rounding.lean", "if |lowerValue - x| < |upperValue - x| then lower",
             "if |upperValue - x| < |lowerValue - x| then lower"),
            ("Impl/Rounding.lean", "else if |upperValue - x| < |lowerValue - x| then upper",
             "else if |lowerValue - x| < |upperValue - x| then upper"),
            ("Impl/Rounding.lean", "else if lower.val % 2 = 0 then lower else upper",
             "else if lower.val % 2 = 1 then lower else upper"),
            ("Impl/Rounding.lean", "else if lower.val % 2 = 0 then lower else upper", "else lower"),
            ("Impl/Rounding.lean", "else if lower.val % 2 = 0 then lower else upper", "else upper"),
            ("Impl/Rounding.lean",
             "let lowerValue <- GeneFunnel.Binary64Encoding.decode lower\n  let upperValue <- GeneFunnel.Binary64Encoding.decode upper",
             "let lowerValue <- GeneFunnel.Binary64Encoding.decode upper\n  let upperValue <- GeneFunnel.Binary64Encoding.decode lower"),
            ("Impl/Rounding.lean", "GeneFunnel.Binary64Encoding.decode word\n", "some 0\n"),
            ("Impl/Rounding.lean", "GeneFunnel.Binary64Encoding.decode word\n", "none\n"),
            ("Impl/Neighbors.lean", "if 0 <= x ∧ x <= 2147483647 then", "if x <= 2147483647 then"),
            ("Impl/Neighbors.lean", "if 0 <= x ∧ x <= 2147483647 then", "if 0 <= x ∧ x < 2147483647 then"),
            ("RoundingSpec.lean", "word.val % 2 = 0", "word.val % 2 = 1"),
            ("Proof/RoundingExamples.lean", "roundWord (3 / (2 : Rat) ^ 1075) = some (rankWord 2)",
             "roundWord (3 / (2 : Rat) ^ 1075) = some (rankWord 1)"),
            ("Proof/RoundingExamples.lean",
             "GeneFunnel.LocalRounding.threshold round 10 0 (3602879701896397 / 36028797018963968) = some 1",
             "GeneFunnel.LocalRounding.threshold round 10 0 (3602879701896397 / 36028797018963968) = some 2"),
        ]
        # Each worker owns its source/build tree; pinned dependencies remain read-only.
        with ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(self.reject_mutation, mutations))

    def reject_mutation(self, mutation):
        control = type(self)("test_operation_mutations")
        try:
            control.setUp()
            control.replace(*mutation)
            expect_mutation_failure(control, control.check, "RoundingSpec|Rounding|Neighbors|Audit")
        finally:
            control.doCleanups()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path)
    args, rest = parser.parse_known_args()
    base.PROJECT = args.project.resolve() if args.project else None
    unittest.main(argv=[sys.argv[0], *rest])
