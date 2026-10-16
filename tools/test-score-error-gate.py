#!/usr/bin/env python3
"""Separate exact-type and real mutation controls for conditional score-error bounds."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import importlib.util
from pathlib import Path
import re
import sys
import tempfile
import unittest

import proof_backend as backend

spec = importlib.util.spec_from_file_location("score_error_control_base", Path(__file__).with_name("test-local-rounding-gate.py"))
local = importlib.util.module_from_spec(spec)
spec.loader.exec_module(local)
base = local.base
expect_mutation_failure = local.expect_mutation_failure
NAMES = [
    "GeneFunnel.ScoreError.classification_gap",
    "GeneFunnel.ScoreError.classification_bound",
    "GeneFunnel.ScoreError.classification_stable",
    "GeneFunnel.ScoreError.bounded_mean_error",
    "GeneFunnel.ScoreError.finalize_error",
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
    ("ROUNDING_TYPES", "rounding_theorems", 7),
    ("WORD_COVERAGE_TYPES", "word_coverage_theorems", 6),
    ("ROUNDED_CELLS_TYPES", "rounded_cells_theorems", 5),
    ("ROUNDED_OUTPUT_TYPES", "rounded_output_theorems", 5),
)
MUTATIONS = [
    ("Impl/ScoreError.lean", "decide (x < center)", "decide (x <= center)"),
    ("Impl/ScoreError.lean", "decide (x < center)", "decide (x < center * 0)"),
    ("Impl/ScoreError.lean", "(n : Rat) - 1 - (k : Rat)", "(n : Rat) - (k : Rat)"),
    ("Impl/ScoreError.lean", "(n : Rat) * belowSum", "((n : Rat) - 1) * belowSum"),
    ("Impl/ScoreError.lean", "/ ((n : Rat) - 1)", "/ (n : Rat)"),
    ("Impl/ScoreError.lean", "xs.sum selected.sum", "0 selected.sum"),
    ("Impl/ScoreError.lean", "xs.sum selected.sum", "xs.sum xs.sum"),
    ("Impl/ScoreError.lean", "below xs (GeneFunnel.Numerical.boundedMean estimate cap)", "below xs (estimate + 0 * cap)"),
    ("ScoreErrorSpec.lean", "min center reference <= x", "min center reference < x"),
    ("ScoreErrorSpec.lean", "x < max center reference", "x <= max center reference"),
    ("ScoreErrorSpec.lean", "|x - GeneFunnel.Spec.mean xs|", "0 * (x - GeneFunnel.Spec.mean xs)"),
    ("Proof/ScoreErrorExamples.lean", "scoreAt [1, 2, 3] 1 = 6", "scoreAt [1, 2, 3] 1 = 9 / 2"),
    ("Proof/ScoreErrorExamples.lean", "|(51 / 8 : Rat) - GeneFunnel.Spec.score [1, 2, 3]| = 15 / 8", "|(51 / 8 : Rat) - GeneFunnel.Spec.score [1, 2, 3]| = 17 / 8"),
]


class ScoreErrorRegistry(unittest.TestCase):
    def test_runtime_errors_are_not_mutation_evidence(self):
        for message in (
            "Cannot run elan: Proof/ScoreError.lean timed out",
            "Cannot run elan: Audit.lean timed out",
            "Proof command failed (-9): elan Proof/ScoreError.lean",
            "Proof command failed (137): elan Audit.lean",
            "Proof command failed (2): elan Proof/ScoreError.lean",
        ):
            def unavailable():
                raise ValueError(message)
            with self.subTest(message=message), self.assertRaises(AssertionError):
                expect_mutation_failure(self, unavailable, "ScoreError|Audit")

    def test_separate_fixed_registry(self):
        self.assertEqual(list(backend.SCORE_ERROR_TYPES), NAMES)
        for registry, _, count in PREVIOUS:
            self.assertEqual(len(getattr(backend, registry)), count)
        self.assertNotIn("GF-04", backend.OBLIGATION_THEOREMS)

    def test_fresh_closure(self):
        for module in ("ScoreErrorSpec", "Impl.ScoreError", "Proof.ScoreError", "Proof.ScoreErrorExamples"):
            self.assertIn(module, backend.MODULES)
        for short in ("classification_checks", "stability_checks", "budget_checks"):
            self.assertIn(f"GeneFunnel.ScoreError.{short}", backend.EXAMPLES)
        self.assertEqual(backend.REPLAY, ["leanchecker", "--fresh", "Examples"])

    def test_types_kinds_and_axioms(self):
        audit = backend.audit_source()
        for name in NAMES:
            self.assertIn(f"#check ({name} : ", audit)
            self.assertIn(f"env.find? `{name}", audit)
            self.assertIn(f"#print axioms {name}", audit)

    def test_independent_specification_imports(self):
        with tempfile.TemporaryDirectory(prefix="score-error-import-control-") as directory:
            root = Path(directory)
            for module in backend.MODULES:
                path = root / (module.replace(".", "/") + ".lean")
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("import Mathlib.Data.Rat.Defs\n")
            for filename in ("lean-toolchain", "lakefile.toml", "lake-manifest.json", "CONTRACT.md", "status.json"):
                (root / filename).write_text("placeholder\n")
            path = root / "ScoreErrorSpec.lean"
            path.write_text("import Spec\n")
            self.assertIn("ScoreErrorSpec.lean", backend.source_snapshot(root))
            for dependency in ("Impl.ScoreError", "Proof.ScoreError", "Impl.Kernel", "Proof.Equivalence",
                               "Impl.Numerical", "Proof.Numerical", "RoundedOutputSpec", "ScoreErrorSpec"):
                with self.subTest(dependency=dependency):
                    path.write_text(f"import {dependency}\n")
                    with self.assertRaisesRegex(ValueError, "independent"):
                        backend.source_snapshot(root)


class ScoreErrorControls(unittest.TestCase):
    setUp = base.RealProofControls.setUp
    replace = base.RealProofControls.replace
    check = base.RealProofControls.check

    def test_report(self):
        self.assertIn("Proof.ScoreError", backend.MODULES)
        report = self.check()
        self.assertEqual(list(report["score_error_theorems"]), NAMES)
        self.assertIn("score_error_registry_sha256", report)
        self.assertNotIn("GF-04", report["obligations"])
        for _, key, count in PREVIOUS:
            self.assertEqual(len(report[key]), count)

    def check_declaration(self, short: str):
        self.assertIn(f"GeneFunnel.ScoreError.{short}", NAMES)
        path = self.root / "verification/Proof/ScoreError.lean"
        original = path.read_text()
        anchor = f"theorem {short}"
        self.assertEqual(len(re.findall(rf"\b{re.escape(anchor)}\b", original)), 1)
        for replacement in (f"theorem renamed_{short}", f"theorem {short} (_extra : False)",
                            f"opaque {short}"):
            with self.subTest(name=short, replacement=replacement):
                self.replace("Proof/ScoreError.lean", anchor, replacement)
                try:
                    expect_mutation_failure(self, self.check, "ScoreError|Audit|Missing theorem")
                finally:
                    path.write_text(original)

    def test_declaration_classification_gap(self):
        self.check_declaration("classification_gap")

    def test_declaration_classification_bound(self):
        self.check_declaration("classification_bound")

    def test_declaration_classification_stable(self):
        self.check_declaration("classification_stable")

    def test_declaration_bounded_mean_error(self):
        self.check_declaration("bounded_mean_error")

    def test_declaration_finalize_error(self):
        self.check_declaration("finalize_error")

    def test_operation_mutations(self):
        # Each worker owns its source/build tree; pinned dependencies remain read-only.
        with ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(self.reject_mutation, MUTATIONS))

    def reject_mutation(self, mutation):
        control = type(self)("test_operation_mutations")
        try:
            control.setUp()
            control.replace(*mutation)
            expect_mutation_failure(control, control.check, "ScoreErrorSpec|ScoreError|Audit")
        finally:
            control.doCleanups()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path)
    args, rest = parser.parse_known_args()
    base.PROJECT = args.project.resolve() if args.project else None
    unittest.main(argv=[sys.argv[0], *rest])
