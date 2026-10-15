#!/usr/bin/env python3
"""Separate exact-type and mutation controls for validated word-level coverage."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import importlib.util
from pathlib import Path
import re
import sys
import tempfile
import unittest

import proof_backend as backend

spec = importlib.util.spec_from_file_location("word_coverage_control_base", Path(__file__).with_name("test-local-rounding-gate.py"))
local = importlib.util.module_from_spec(spec)
spec.loader.exec_module(local)
base = local.base
expect_mutation_failure = local.expect_mutation_failure
NAMES = [
    "GeneFunnel.WordCoverage.decodeParameters_iff",
    "GeneFunnel.WordCoverage.threshold_safe",
    "GeneFunnel.WordCoverage.threshold_none_iff",
    "GeneFunnel.WordCoverage.accepts_true_iff",
    "GeneFunnel.WordCoverage.accepts_false_iff",
    "GeneFunnel.WordCoverage.accepts_none_iff",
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
)


class WordCoverageRegistry(unittest.TestCase):
    def test_runtime_errors_are_not_mutation_evidence(self):
        for message in (
            "Cannot run elan: Proof/WordCoverage.lean timed out",
            "Cannot run elan: Audit.lean timed out",
            "Proof command failed (-9): elan Proof/WordCoverage.lean",
            "Proof command failed (137): elan Audit.lean",
        ):
            def unavailable():
                raise ValueError(message)
            with self.subTest(message=message), self.assertRaises(AssertionError):
                expect_mutation_failure(self, unavailable, "WordCoverage|Audit")

    def test_separate_fixed_registry(self):
        self.assertEqual(list(backend.WORD_COVERAGE_TYPES), NAMES)
        for registry, _, count in PREVIOUS:
            self.assertEqual(len(getattr(backend, registry)), count)
        self.assertNotIn("GF-04", backend.OBLIGATION_THEOREMS)

    def test_fresh_closure(self):
        for module in ("WordCoverageSpec", "Impl.WordCoverage", "Proof.WordCoverage", "Proof.WordCoverageExamples"):
            self.assertIn(module, backend.MODULES)
        for short in ("parameter_checks", "rejection_checks", "acceptance_checks"):
            self.assertIn(f"GeneFunnel.WordCoverage.{short}", backend.EXAMPLES)
        self.assertEqual(backend.REPLAY, ["leanchecker", "--fresh", "Examples"])

    def test_types_kinds_and_axioms(self):
        audit = backend.audit_source()
        for name in NAMES:
            self.assertIn(f"#check ({name} : ", audit)
            self.assertIn(f"env.find? `{name}", audit)
            self.assertIn(f"#print axioms {name}", audit)

    def test_independent_specification_imports(self):
        with tempfile.TemporaryDirectory(prefix="word-coverage-import-control-") as directory:
            root = Path(directory)
            for module in backend.MODULES:
                path = root / (module.replace(".", "/") + ".lean")
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("import Mathlib.Data.Rat.Defs\n")
            for filename in ("lean-toolchain", "lakefile.toml", "lake-manifest.json", "CONTRACT.md", "status.json"):
                (root / filename).write_text("placeholder\n")
            path = root / "WordCoverageSpec.lean"
            path.write_text("import Binary64EncodingSpec\nimport LocalRoundingSpec\n")
            self.assertIn("WordCoverageSpec.lean", backend.source_snapshot(root))
            for dependency in ("Impl.WordCoverage", "Proof.WordCoverage", "Impl.Rounding",
                               "Proof.Rounding", "ObservationSpec", "WordCoverageSpec"):
                with self.subTest(dependency=dependency):
                    path.write_text(f"import {dependency}\n")
                    with self.assertRaisesRegex(ValueError, "independent"):
                        backend.source_snapshot(root)


class WordCoverageControls(unittest.TestCase):
    setUp = base.RealProofControls.setUp
    replace = base.RealProofControls.replace
    check = base.RealProofControls.check

    def test_report(self):
        self.assertIn("Proof.WordCoverage", backend.MODULES)
        report = self.check()
        self.assertEqual(list(report["word_coverage_theorems"]), NAMES)
        self.assertIn("word_coverage_registry_sha256", report)
        self.assertNotIn("GF-04", report["obligations"])
        for _, key, count in PREVIOUS:
            self.assertEqual(len(report[key]), count)

    def check_declaration(self, short: str):
        self.assertIn(f"GeneFunnel.WordCoverage.{short}", NAMES)
        path = self.root / "verification/Proof/WordCoverage.lean"
        original = path.read_text()
        anchor = f"theorem {short}"
        self.assertEqual(len(re.findall(rf"\b{re.escape(anchor)}\b", original)), 1)
        for replacement in (f"theorem renamed_{short}", f"theorem {short} (_extra : False)",
                            f"opaque {short}"):
            with self.subTest(name=short, replacement=replacement):
                self.replace("Proof/WordCoverage.lean", anchor, replacement)
                try:
                    expect_mutation_failure(self, self.check, "WordCoverage|Audit|Missing theorem")
                finally:
                    path.write_text(original)

    def test_declaration_decodeParameters_iff(self):
        self.check_declaration("decodeParameters_iff")

    def test_declaration_threshold_safe(self):
        self.check_declaration("threshold_safe")

    def test_declaration_threshold_none_iff(self):
        self.check_declaration("threshold_none_iff")

    def test_declaration_accepts_true_iff(self):
        self.check_declaration("accepts_true_iff")

    def test_declaration_accepts_false_iff(self):
        self.check_declaration("accepts_false_iff")

    def test_declaration_accepts_none_iff(self):
        self.check_declaration("accepts_none_iff")

    def test_operation_mutations(self):
        mutations = [
            ("Impl/WordCoverage.lean", "if 2 <= minimum", "if 1 <= minimum"),
            ("Impl/WordCoverage.lean", "minimum <= 2147483647", "minimum < 2147483647"),
            ("Impl/WordCoverage.lean", "minimumValue = (minimum : Rat)", "True"),
            ("Impl/WordCoverage.lean", "decode minimumWord", "decode cutoffWord"),
            ("Impl/WordCoverage.lean", "0 <= cutoff", "0 < cutoff"),
            ("Impl/WordCoverage.lean", "cutoff <= 1", "cutoff < 1"),
            ("Impl/WordCoverage.lean", "0 <= cutoff", "True"),
            ("Impl/WordCoverage.lean", "cutoff <= 1", "True"),
            ("Impl/WordCoverage.lean", "if 0 < declared", "if 0 <= declared"),
            ("Impl/WordCoverage.lean", "declared <= 2147483647", "declared < 2147483647"),
            ("Impl/WordCoverage.lean", "GeneFunnel.Rounding.round declared minimum cutoff",
             "GeneFunnel.Rounding.round minimum declared cutoff"),
            ("Impl/WordCoverage.lean", "GeneFunnel.LocalRounding.threshold GeneFunnel.Rounding.round declared minimum cutoff",
             "some 0"),
            ("Impl/WordCoverage.lean", "decide (required <= observed)", "decide (required < observed)"),
            ("Impl/WordCoverage.lean", "if observed <= declared", "if True"),
            ("Impl/WordCoverage.lean", "some (decide (required <= observed)) else none",
             "some (decide (required <= observed)) else some false"),
            ("WordCoverageSpec.lean", "2 <= minimum", "3 <= minimum"),
            ("Proof/WordCoverageExamples.lean", "accepts 50 twoWord cutoff14Word 7 = some true",
             "accepts 50 twoWord cutoff14Word 7 = some false"),
        ]
        # Each worker owns its source/build tree; pinned dependencies remain read-only.
        with ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(self.reject_mutation, mutations))

    def reject_mutation(self, mutation):
        control = type(self)("test_operation_mutations")
        try:
            control.setUp()
            control.replace(*mutation)
            expect_mutation_failure(control, control.check, "WordCoverageSpec|WordCoverage|Audit")
        finally:
            control.doCleanups()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path)
    args, rest = parser.parse_known_args()
    base.PROJECT = args.project.resolve() if args.project else None
    unittest.main(argv=[sys.argv[0], *rest])
