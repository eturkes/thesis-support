#!/usr/bin/env python3
"""Separate exact-type and mutation controls for validated rounded output."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import importlib.util
from pathlib import Path
import re
import sys
import tempfile
import unittest

import proof_backend as backend

spec = importlib.util.spec_from_file_location("rounded_output_control_base", Path(__file__).with_name("test-local-rounding-gate.py"))
local = importlib.util.module_from_spec(spec)
spec.loader.exec_module(local)
base = local.base
expect_mutation_failure = local.expect_mutation_failure
NAMES = ['GeneFunnel.RoundedOutput.validate_iff',
 'GeneFunnel.RoundedOutput.reports_iff',
 'GeneFunnel.RoundedOutput.run_result_iff',
 'GeneFunnel.RoundedOutput.output_shape',
 'GeneFunnel.RoundedOutput.reported_score_bounds']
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
)


class RoundedOutputRegistry(unittest.TestCase):
    def test_runtime_errors_are_not_mutation_evidence(self):
        for message in (
            "Cannot run elan: Proof/RoundedOutput.lean timed out",
            "Cannot run elan: Audit.lean timed out",
            "Proof command failed (-9): elan Proof/RoundedOutput.lean",
            "Proof command failed (137): elan Audit.lean",
        ):
            def unavailable():
                raise ValueError(message)
            with self.subTest(message=message), self.assertRaises(AssertionError):
                expect_mutation_failure(self, unavailable, "RoundedOutput|Audit")

    def test_separate_fixed_registry(self):
        self.assertEqual(list(backend.ROUNDED_OUTPUT_TYPES), NAMES)
        for registry, _, count in PREVIOUS:
            self.assertEqual(len(getattr(backend, registry)), count)
        self.assertNotIn("GF-04", backend.OBLIGATION_THEOREMS)

    def test_fresh_closure(self):
        for module in ("RoundedOutputSpec", "Impl.RoundedOutput", "Proof.RoundedOutput", "Proof.RoundedOutputExamples"):
            self.assertIn(module, backend.MODULES)
        for short in ("validation_checks", "output_checks", "rounding_checks"):
            self.assertIn(f"GeneFunnel.RoundedOutput.{short}", backend.EXAMPLES)
        self.assertEqual(backend.REPLAY, ["leanchecker", "--fresh", "Examples"])

    def test_types_kinds_and_axioms(self):
        audit = backend.audit_source()
        for name in NAMES:
            self.assertIn(f"#check ({name} : ", audit)
            self.assertIn(f"env.find? `{name}", audit)
            self.assertIn(f"#print axioms {name}", audit)

    def test_independent_specification_imports(self):
        with tempfile.TemporaryDirectory(prefix="rounded-output-import-control-") as directory:
            root = Path(directory)
            for module in backend.MODULES:
                path = root / (module.replace(".", "/") + ".lean")
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("import Mathlib.Data.Rat.Defs\n")
            for filename in ("lean-toolchain", "lakefile.toml", "lake-manifest.json", "CONTRACT.md", "status.json"):
                (root / filename).write_text("placeholder\n")
            path = root / "RoundedOutputSpec.lean"
            path.write_text("import RoundedCellsSpec\n")
            self.assertIn("RoundedOutputSpec.lean", backend.source_snapshot(root))
            for dependency in ("Impl.RoundedOutput", "Proof.RoundedOutput", "Impl.Observation",
                               "Proof.Observation", "Impl.WordCoverage", "Proof.WordCoverage",
                               "Impl.Rounding", "Proof.Rounding", "Binary64Spec", "RoundedOutputSpec"):
                with self.subTest(dependency=dependency):
                    path.write_text(f"import {dependency}\n")
                    with self.assertRaisesRegex(ValueError, "independent"):
                        backend.source_snapshot(root)


class RoundedOutputControls(unittest.TestCase):
    setUp = base.RealProofControls.setUp
    replace = base.RealProofControls.replace
    check = base.RealProofControls.check

    def test_report(self):
        self.assertIn("Proof.RoundedOutput", backend.MODULES)
        report = self.check()
        self.assertEqual(list(report["rounded_output_theorems"]), NAMES)
        self.assertIn("rounded_output_registry_sha256", report)
        self.assertNotIn("GF-04", report["obligations"])
        for _, key, count in PREVIOUS:
            self.assertEqual(len(report[key]), count)

    def check_declaration(self, short: str):
        self.assertIn(f"GeneFunnel.RoundedOutput.{short}", NAMES)
        path = self.root / "verification/Proof/RoundedOutput.lean"
        original = path.read_text()
        anchor = f"theorem {short}"
        self.assertEqual(len(re.findall(rf"\b{re.escape(anchor)}\b", original)), 1)
        for replacement in (f"theorem renamed_{short}", f"theorem {short} (_extra : False)",
                            f"opaque {short}"):
            with self.subTest(name=short, replacement=replacement):
                self.replace("Proof/RoundedOutput.lean", anchor, replacement)
                try:
                    expect_mutation_failure(self, self.check, "RoundedOutput|Audit|Missing theorem")
                finally:
                    path.write_text(original)

    def test_declaration_validate_iff(self):
        self.check_declaration("validate_iff")

    def test_declaration_reports_iff(self):
        self.check_declaration("reports_iff")

    def test_declaration_run_result_iff(self):
        self.check_declaration("run_result_iff")

    def test_declaration_output_shape(self):
        self.check_declaration("output_shape")

    def test_declaration_reported_score_bounds(self):
        self.check_declaration("reported_score_bounds")

    def test_operation_mutations(self):
        mutations = [('Impl/RoundedOutput.lean', 'GeneFunnel.Impl.Observation.validate (shapeInput i)', 'true'),
 ('Impl/RoundedOutput.lean',
  '(GeneFunnel.WordCoverage.decodeParameters i.minimumWord i.cutoffWord).isSome',
  'true'),
 ('Impl/RoundedOutput.lean', '<= 2147483647', '<= 2147483648'),
 ('Impl/RoundedOutput.lean',
  'observations i.rows members sample',
  'observations i.rows members (sample + 1)'),
 ('Impl/RoundedOutput.lean',
  '((GeneFunnel.Observation.declared members).length : Rat)',
  '(xs.length : Rat)'),
 ('Impl/RoundedOutput.lean',
  'let coverage <- GeneFunnel.Rounding.round\n'
  '    ((xs.length : Rat) / ((GeneFunnel.Observation.declared members).length : Rat))',
  'let coverage := (xs.length : Rat) / ((GeneFunnel.Observation.declared members).length : Rat)'),
 ('Impl/RoundedOutput.lean',
  '(GeneFunnel.Impl.Observation.retained i.rows i.geneSets).mapM',
  '([] : List GeneFunnel.Observation.GeneSet).mapM'),
 ('Impl/RoundedOutput.lean',
  '(GeneFunnel.Impl.Observation.retained i.rows i.geneSets).mapM',
  '(GeneFunnel.Impl.Observation.retained i.rows i.geneSets).reverse.mapM'),
 ('Impl/RoundedOutput.lean', '(List.range i.sampleCount).mapM', '(List.range (i.sampleCount + 1)).mapM'),
 ('Impl/RoundedOutput.lean', '(cellReport i g.members)', '(fun _ => cellReport i g.members 0)'),
 ('Impl/RoundedOutput.lean', 'packageOutput i.details cells', 'packageOutput (some false) cells'),
 ('Impl/RoundedOutput.lean',
  'i.geneSets.map (GeneFunnel.Impl.Observation.setReport i.rows)',
  '(GeneFunnel.Impl.Observation.retained i.rows i.geneSets).map (GeneFunnel.Impl.Observation.setReport '
  'i.rows)'),
 ('Impl/RoundedOutput.lean', 'else .error ()', 'else .ok (.scores [])'),
 ('RoundedOutputSpec.lean', 'report.observed = xs.length', 'report.observed = xs.length + 1'),
 ('Proof/RoundedOutputExamples.lean',
  'run boundaryInput = .ok (.scores [(some "boundary", [some 7])])',
  'run boundaryInput = .ok (.scores [(some "boundary", [none])])')]
        # Each worker owns its source/build tree; pinned dependencies remain read-only.
        with ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(self.reject_mutation, mutations))

    def reject_mutation(self, mutation):
        control = type(self)("test_operation_mutations")
        try:
            control.setUp()
            control.replace(*mutation)
            expect_mutation_failure(control, control.check, "RoundedOutputSpec|RoundedOutput|Audit")
        finally:
            control.doCleanups()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path)
    args, rest = parser.parse_known_args()
    base.PROJECT = args.project.resolve() if args.project else None
    unittest.main(argv=[sys.argv[0], *rest])
