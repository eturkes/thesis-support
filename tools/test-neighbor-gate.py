#!/usr/bin/env python3
"""Separate exact-type and mutation controls for executable binary64 neighbor search."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import importlib.util
from pathlib import Path
import re
import sys
import tempfile
import unittest

import proof_backend as backend

spec = importlib.util.spec_from_file_location("neighbor_control_base", Path(__file__).with_name("test-local-rounding-gate.py"))
local = importlib.util.module_from_spec(spec)
spec.loader.exec_module(local)
base = local.base
expect_mutation_failure = local.expect_mutation_failure
NAMES = [
    "GeneFunnel.Neighbors.rank_strictMono",
    "GeneFunnel.Neighbors.decode_rank",
    "GeneFunnel.Neighbors.search_correct",
    "GeneFunnel.Neighbors.neighbors_correct",
    "GeneFunnel.Neighbors.neighbors_none_iff",
    "GeneFunnel.Neighbors.nearest_of_bracket",
]


class NeighborRegistry(unittest.TestCase):
    def test_runtime_errors_are_not_mutation_evidence(self):
        for message in (
            "Cannot run elan: Proof/Neighbors.lean timed out",
            "Cannot run elan: Audit.lean timed out",
            "Proof command failed (-9): elan Proof/Neighbors.lean",
            "Proof command failed (137): elan Audit.lean",
        ):
            def unavailable():
                raise ValueError(message)
            with self.subTest(message=message), self.assertRaises(AssertionError):
                expect_mutation_failure(self, unavailable, "Neighbors|Audit")

    def test_separate_fixed_registry(self):
        self.assertEqual(list(backend.NEIGHBOR_TYPES), NAMES)
        for registry, count in ((backend.THEOREM_TYPES, 24), (backend.SUPPORTING_TYPES, 3),
                                (backend.COVERAGE_TYPES, 3), (backend.BINARY64_TYPES, 7),
                                (backend.ENCODING_TYPES, 6), (backend.COUNT_TYPES, 6),
                                (backend.LOCAL_ROUNDING_TYPES, 6)):
            self.assertEqual(len(registry), count)
        self.assertNotIn("GF-04", backend.OBLIGATION_THEOREMS)

    def test_fresh_closure(self):
        for module in ("NeighborSpec", "Impl.Neighbors", "Proof.Neighbors", "Proof.NeighborExamples"):
            self.assertIn(module, backend.MODULES)
        for short in ("boundary_checks", "rejection_checks"):
            self.assertIn(f"GeneFunnel.Neighbors.{short}", backend.EXAMPLES)
        self.assertEqual(backend.REPLAY, ["leanchecker", "--fresh", "Examples"])

    def test_types_kinds_and_axioms(self):
        audit = backend.audit_source()
        for name in NAMES:
            self.assertIn(f"#check ({name} : ", audit)
            self.assertIn(f"env.find? `{name}", audit)
            self.assertIn(f"#print axioms {name}", audit)

    def test_independent_specification_imports(self):
        with tempfile.TemporaryDirectory(prefix="neighbor-import-control-") as directory:
            root = Path(directory)
            for module in backend.MODULES:
                path = root / (module.replace(".", "/") + ".lean")
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("import Mathlib.Data.Rat.Defs\n")
            for filename in ("lean-toolchain", "lakefile.toml", "lake-manifest.json", "CONTRACT.md", "status.json"):
                (root / filename).write_text("placeholder\n")
            path = root / "NeighborSpec.lean"
            path.write_text("import Binary64Spec\nimport Binary64EncodingSpec\n")
            self.assertIn("NeighborSpec.lean", backend.source_snapshot(root))
            for dependency in ("Impl.Neighbors", "Proof.Neighbors", "CoverageSpec",
                               "LocalRoundingSpec", "NeighborSpec"):
                with self.subTest(dependency=dependency):
                    path.write_text(f"import {dependency}\n")
                    with self.assertRaisesRegex(ValueError, "independent"):
                        backend.source_snapshot(root)


class NeighborControls(unittest.TestCase):
    setUp = base.RealProofControls.setUp
    replace = base.RealProofControls.replace
    check = base.RealProofControls.check

    def test_report(self):
        report = self.check()
        self.assertEqual(list(report["neighbor_theorems"]), NAMES)
        self.assertIn("neighbor_registry_sha256", report)
        self.assertNotIn("GF-04", report["obligations"])
        for key, count in (("theorems", 24), ("supporting_theorems", 3), ("coverage_theorems", 3),
                           ("binary64_theorems", 7), ("encoding_theorems", 6),
                           ("count_theorems", 6), ("local_rounding_theorems", 6)):
            self.assertEqual(len(report[key]), count)

    def check_declaration(self, short: str):
        self.assertIn(f"GeneFunnel.Neighbors.{short}", NAMES)
        path = self.root / "verification/Proof/Neighbors.lean"
        original = path.read_text()
        anchor = f"theorem {short}"
        self.assertEqual(len(re.findall(rf"\b{re.escape(anchor)}\b", original)), 1)
        for replacement in (f"theorem renamed_{short}", f"theorem {short} (_extra : False)",
                            f"opaque {short}"):
            with self.subTest(name=short, replacement=replacement):
                self.replace("Proof/Neighbors.lean", anchor, replacement)
                try:
                    expect_mutation_failure(self, self.check, "Neighbors|NeighborExamples|Audit|Missing theorem")
                finally:
                    path.write_text(original)

    def test_declaration_rank_strictMono(self):
        self.check_declaration("rank_strictMono")

    def test_declaration_decode_rank(self):
        self.check_declaration("decode_rank")

    def test_declaration_search_correct(self):
        self.check_declaration("search_correct")

    def test_declaration_neighbors_correct(self):
        self.check_declaration("neighbors_correct")

    def test_declaration_neighbors_none_iff(self):
        self.check_declaration("neighbors_none_iff")

    def test_declaration_nearest_of_bracket(self):
        self.check_declaration("nearest_of_bracket")

    def test_operation_mutations(self):
        mutations = [
            ("NeighborSpec.lean", "0 <= x", "0 < x"),
            ("NeighborSpec.lean", "x <= 2147483647", "x <= 1"),
            ("NeighborSpec.lean", "lower <= x", "lower < x"),
            ("NeighborSpec.lean", "z <= lower ∨ upper <= z", "lower <= z ∨ z <= upper"),
            ("Impl/Neighbors.lean", "then (fraction : Rat)", "then ((2 : Rat) ^ 52 + fraction)"),
            ("Impl/Neighbors.lean", "^ (exponent - 1)", "^ exponent"),
            ("Impl/Neighbors.lean", "(lo + hi) / 2", "(lo + hi) / 3"),
            ("Impl/Neighbors.lean", "rankValue mid <= x", "x <= rankValue mid"),
            ("Impl/Neighbors.lean", "then search x fuel mid hi", "then search x fuel lo mid"),
            ("Impl/Neighbors.lean", "search x 63 0 ceilingRank", "search x 0 0 ceilingRank"),
            ("Impl/Neighbors.lean", "rankWord (lower + 1)", "rankWord (lower + 2)"),
            ("Impl/Neighbors.lean", "some (rankWord lower, rankWord (lower + 1))",
             "some (rankWord (lower + 1), rankWord lower)"),
            ("Proof/NeighborExamples.lean", "neighbors 0 = some (rankWord 0, rankWord 1)",
             "neighbors 0 = some (rankWord 1, rankWord 2)"),
        ]
        # Each worker owns its source/build tree; pinned dependencies remain read-only.
        with ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(self.reject_mutation, mutations))

    def reject_mutation(self, mutation):
        control = type(self)("test_operation_mutations")
        try:
            control.setUp()
            control.replace(*mutation)
            expect_mutation_failure(control, control.check, "NeighborSpec|Neighbors|NeighborExamples|Audit")
        finally:
            control.doCleanups()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path)
    args, rest = parser.parse_known_args()
    base.PROJECT = args.project.resolve() if args.project else None
    unittest.main(argv=[sys.argv[0], *rest])
