#!/usr/bin/env python3
"""Separate exact-type and mutation controls for rounded cell composition."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import importlib.util
from pathlib import Path
import re
import sys
import tempfile
import unittest

import proof_backend as backend

spec = importlib.util.spec_from_file_location("rounded_cells_control_base", Path(__file__).with_name("test-local-rounding-gate.py"))
local = importlib.util.module_from_spec(spec)
spec.loader.exec_module(local)
base = local.base
expect_mutation_failure = local.expect_mutation_failure
NAMES = ['GeneFunnel.RoundedCells.result_iff',
 'GeneFunnel.RoundedCells.accepted_admissible',
 'GeneFunnel.RoundedCells.score_bounds',
 'GeneFunnel.RoundedCells.stricter_masks_only',
 'GeneFunnel.RoundedCells.cell_locality']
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
)


class RoundedCellsRegistry(unittest.TestCase):
    def test_runtime_errors_are_not_mutation_evidence(self):
        for message in (
            "Cannot run elan: Proof/RoundedCells.lean timed out",
            "Cannot run elan: Audit.lean timed out",
            "Proof command failed (-9): elan Proof/RoundedCells.lean",
            "Proof command failed (137): elan Audit.lean",
        ):
            def unavailable():
                raise ValueError(message)
            with self.subTest(message=message), self.assertRaises(AssertionError):
                expect_mutation_failure(self, unavailable, "RoundedCells|Audit")

    def test_separate_fixed_registry(self):
        self.assertEqual(list(backend.ROUNDED_CELLS_TYPES), NAMES)
        for registry, _, count in PREVIOUS:
            self.assertEqual(len(getattr(backend, registry)), count)
        self.assertNotIn("GF-04", backend.OBLIGATION_THEOREMS)

    def test_fresh_closure(self):
        for module in ("RoundedCellsSpec", "Impl.RoundedCells", "Proof.RoundedCells", "Proof.RoundedCellsExamples"):
            self.assertIn(module, backend.MODULES)
        for short in ("selection_checks", "result_checks", "policy_checks"):
            self.assertIn(f"GeneFunnel.RoundedCells.{short}", backend.EXAMPLES)
        self.assertEqual(backend.REPLAY, ["leanchecker", "--fresh", "Examples"])

    def test_types_kinds_and_axioms(self):
        audit = backend.audit_source()
        for name in NAMES:
            self.assertIn(f"#check ({name} : ", audit)
            self.assertIn(f"env.find? `{name}", audit)
            self.assertIn(f"#print axioms {name}", audit)

    def test_independent_specification_imports(self):
        with tempfile.TemporaryDirectory(prefix="rounded-cells-import-control-") as directory:
            root = Path(directory)
            for module in backend.MODULES:
                path = root / (module.replace(".", "/") + ".lean")
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("import Mathlib.Data.Rat.Defs\n")
            for filename in ("lean-toolchain", "lakefile.toml", "lake-manifest.json", "CONTRACT.md", "status.json"):
                (root / filename).write_text("placeholder\n")
            path = root / "RoundedCellsSpec.lean"
            path.write_text("import ObservationSpec\nimport WordCoverageSpec\n")
            self.assertIn("RoundedCellsSpec.lean", backend.source_snapshot(root))
            for dependency in ("Impl.RoundedCells", "Proof.RoundedCells", "Impl.Observation",
                               "Proof.Observation", "Impl.WordCoverage", "Proof.WordCoverage",
                               "Impl.Rounding", "Proof.Rounding", "Binary64Spec", "RoundedCellsSpec"):
                with self.subTest(dependency=dependency):
                    path.write_text(f"import {dependency}\n")
                    with self.assertRaisesRegex(ValueError, "independent"):
                        backend.source_snapshot(root)


class RoundedCellsControls(unittest.TestCase):
    setUp = base.RealProofControls.setUp
    replace = base.RealProofControls.replace
    check = base.RealProofControls.check

    def test_report(self):
        self.assertIn("Proof.RoundedCells", backend.MODULES)
        report = self.check()
        self.assertEqual(list(report["rounded_cells_theorems"]), NAMES)
        self.assertIn("rounded_cells_registry_sha256", report)
        self.assertNotIn("GF-04", report["obligations"])
        for _, key, count in PREVIOUS:
            self.assertEqual(len(report[key]), count)

    def check_declaration(self, short: str):
        self.assertIn(f"GeneFunnel.RoundedCells.{short}", NAMES)
        path = self.root / "verification/Proof/RoundedCells.lean"
        original = path.read_text()
        anchor = f"theorem {short}"
        self.assertEqual(len(re.findall(rf"\b{re.escape(anchor)}\b", original)), 1)
        for replacement in (f"theorem renamed_{short}", f"theorem {short} (_extra : False)",
                            f"opaque {short}"):
            with self.subTest(name=short, replacement=replacement):
                self.replace("Proof/RoundedCells.lean", anchor, replacement)
                try:
                    expect_mutation_failure(self, self.check, "RoundedCells|Audit|Missing theorem")
                finally:
                    path.write_text(original)

    def test_declaration_result_iff(self):
        self.check_declaration("result_iff")

    def test_declaration_accepted_admissible(self):
        self.check_declaration("accepted_admissible")

    def test_declaration_score_bounds(self):
        self.check_declaration("score_bounds")

    def test_declaration_stricter_masks_only(self):
        self.check_declaration("stricter_masks_only")

    def test_declaration_cell_locality(self):
        self.check_declaration("cell_locality")

    def test_operation_mutations(self):
        mutations = [('Impl/RoundedCells.lean', 'observations rows members sample', 'observations rows [] sample'),
         ('Impl/RoundedCells.lean',
          'observations rows members sample',
          'observations rows members (sample + 1)'),
         ('Impl/RoundedCells.lean', '(GeneFunnel.Observation.declared members).length', 'members.length'),
         ('Impl/RoundedCells.lean',
          '(GeneFunnel.Observation.declared members).length',
          '(GeneFunnel.Impl.Observation.matched rows members).length'),
         ('Impl/RoundedCells.lean', '(GeneFunnel.Observation.declared members).length', 'xs.length'),
         ('Impl/RoundedCells.lean', 'minimumWord cutoffWord xs.length', 'cutoffWord minimumWord xs.length'),
         ('Impl/RoundedCells.lean',
          'cutoffWord xs.length',
          'cutoffWord (GeneFunnel.Observation.declared members).length'),
         ('Impl/RoundedCells.lean', 'if accepted then', 'if !accepted then'),
         ('Impl/RoundedCells.lean',
          'some (GeneFunnel.Impl.score xs) else none',
          'some (GeneFunnel.Impl.score xs) else some 0'),
         ('Impl/RoundedCells.lean',
          'let accepted <- GeneFunnel.WordCoverage.accepts\n'
          '    (GeneFunnel.Observation.declared members).length minimumWord cutoffWord xs.length',
          'let accepted := (GeneFunnel.WordCoverage.accepts\n'
          '    (GeneFunnel.Observation.declared members).length minimumWord cutoffWord xs.length).getD false'),
         ('Impl/RoundedCells.lean', 'GeneFunnel.Impl.score xs', 'xs.sum'),
         ('Impl/RoundedCells.lean', 'GeneFunnel.Impl.score xs', 'GeneFunnel.Impl.score xs / 2'),
         ('RoundedCellsSpec.lean',
          'value = GeneFunnel.Spec.score (GeneFunnel.Observation.observations rows members sample)',
          'value = 0'),
         ('RoundedCellsSpec.lean',
          'GeneFunnel.WordCoverage.Accepted round\n    (GeneFunnel.Observation.declared members).length',
          'GeneFunnel.WordCoverage.Accepted round\n    members.length'),
         ('Proof/RoundedCellsExamples.lean',
          'cellScore rows14 members50 0 twoWord cutoff14Word = some (some 7)',
          'cellScore rows14 members50 0 twoWord cutoff14Word = some none')]
        # Each worker owns its source/build tree; pinned dependencies remain read-only.
        with ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(self.reject_mutation, mutations))

    def reject_mutation(self, mutation):
        control = type(self)("test_operation_mutations")
        try:
            control.setUp()
            control.replace(*mutation)
            expect_mutation_failure(control, control.check, "RoundedCellsSpec|RoundedCells|Audit")
        finally:
            control.doCleanups()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path)
    args, rest = parser.parse_known_args()
    base.PROJECT = args.project.resolve() if args.project else None
    unittest.main(argv=[sys.argv[0], *rest])
