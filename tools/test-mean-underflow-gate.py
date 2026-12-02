#!/usr/bin/env python3
"""Separate fixed-type and real mutation controls for binary64 mean underflow."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import importlib.util
from pathlib import Path
import re
import sys
import tempfile
import unittest

import proof_backend as backend

spec = importlib.util.spec_from_file_location("mean_underflow_control_base", Path(__file__).with_name("test-local-rounding-gate.py"))
local = importlib.util.module_from_spec(spec)
spec.loader.exec_module(local)
base = local.base
expect_mutation_failure = local.expect_mutation_failure
EXPECTED_TYPES = {'GeneFunnel.MeanUnderflow.positive_lower_bound': 'forall (x : Rat), GeneFunnel.Binary64.Representable '
                                                  'x -> 0 < x -> GeneFunnel.MeanUnderflow.quantum <= x',
 'GeneFunnel.MeanUnderflow.nearest_zero_bound': 'forall (round : Rat -> Rat) (x : Rat), '
                                                'GeneFunnel.Binary64.Nearest round -> 0 <= x -> round x '
                                                '= 0 -> x <= GeneFunnel.MeanUnderflow.quantum / 2',
 'GeneFunnel.MeanUnderflow.accumulate_exact': 'forall (round : Rat -> Rat) (xs : List Rat), '
                                              'GeneFunnel.Binary64.Nearest round -> '
                                              'GeneFunnel.MeanUnderflow.Values xs -> '
                                              'GeneFunnel.MeanUnderflow.total round xs < '
                                              'GeneFunnel.MeanUnderflow.normal -> '
                                              'GeneFunnel.MeanUnderflow.total round xs = xs.sum',
 'GeneFunnel.MeanUnderflow.underflow_exact': 'forall (round : Rat -> Rat) (xs : List Rat) (cap : Rat), '
                                             'GeneFunnel.Binary64.Nearest round -> 2 <= xs.length -> '
                                             'xs.length <= 2147483647 -> '
                                             'GeneFunnel.MeanUnderflow.Values xs -> (forall x, List.Mem '
                                             'x xs -> x <= cap) -> 0 < GeneFunnel.MeanUnderflow.total '
                                             'round xs -> GeneFunnel.MeanUnderflow.mean round xs cap = '
                                             '0 -> GeneFunnel.MeanUnderflow.total round xs = xs.sum /\\ '
                                             '0 < GeneFunnel.Spec.mean xs /\\ GeneFunnel.Spec.mean xs '
                                             '<= GeneFunnel.MeanUnderflow.quantum / 2',
 'GeneFunnel.MeanUnderflow.underflow_selected': 'forall (round : Rat -> Rat) (xs : List Rat) (cap : '
                                                'Rat), GeneFunnel.Binary64.Nearest round -> 2 <= '
                                                'xs.length -> xs.length <= 2147483647 -> '
                                                'GeneFunnel.MeanUnderflow.Values xs -> (forall x, '
                                                'List.Mem x xs -> x <= cap) -> 0 < '
                                                'GeneFunnel.MeanUnderflow.total round xs -> '
                                                'GeneFunnel.MeanUnderflow.mean round xs cap = 0 -> '
                                                'GeneFunnel.MeanUnderflow.selected round xs cap = '
                                                'GeneFunnel.MeanUnderflow.exactBelow xs',
 'GeneFunnel.MeanUnderflow.underflow_statistics': 'forall (round : Rat -> Rat) (xs : List Rat) (cap : '
                                                  'Rat), GeneFunnel.Binary64.Nearest round -> 2 <= '
                                                  'xs.length -> xs.length <= 2147483647 -> '
                                                  'GeneFunnel.MeanUnderflow.Values xs -> (forall x, '
                                                  'List.Mem x xs -> x <= cap) -> 0 < '
                                                  'GeneFunnel.MeanUnderflow.total round xs -> '
                                                  'GeneFunnel.MeanUnderflow.mean round xs cap = 0 -> '
                                                  'GeneFunnel.MeanUnderflow.total round '
                                                  '(GeneFunnel.MeanUnderflow.selected round xs cap) = 0 '
                                                  '/\\ (GeneFunnel.MeanUnderflow.selected round xs '
                                                  'cap).length <= xs.length - 1 /\\ '
                                                  'GeneFunnel.ScoreError.combine xs.length '
                                                  '(GeneFunnel.MeanUnderflow.selected round xs '
                                                  'cap).length (GeneFunnel.MeanUnderflow.total round '
                                                  'xs) (GeneFunnel.MeanUnderflow.total round '
                                                  '(GeneFunnel.MeanUnderflow.selected round xs cap)) = '
                                                  'GeneFunnel.Spec.score xs'}
NAMES = list(EXPECTED_TYPES)
WITNESSES = ["lattice_checks", "branch_checks", "boundary_checks"]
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
    ("SCORE_ERROR_TYPES", "score_error_theorems", 5),
)
MUTATIONS = [
    ("MeanUnderflowSpec.lean", "def quantum : Rat := 1 / (2 : Rat) ^ 1074", "def quantum : Rat := 1 / (2 : Rat) ^ 1073"),
    ("MeanUnderflowSpec.lean", "def normal : Rat := (2 : Rat) ^ 52 /", "def normal : Rat := (2 : Rat) ^ 53 /"),
    ("MeanUnderflowSpec.lean", "List.Mem x xs -> 0 <= x /\\", "List.Mem x xs -> 0 < x /\\"),
    ("MeanUnderflowSpec.lean", "decide (x < GeneFunnel.Spec.mean xs)", "decide (x <= GeneFunnel.Spec.mean xs)"),
    ("Impl/MeanUnderflow.lean", "round (acc + x)", "round (acc + 0 * x)"),
    ("Impl/MeanUnderflow.lean", "accumulate round 0 xs", "accumulate round quantum xs"),
    ("Impl/MeanUnderflow.lean", "total round xs / (xs.length : Rat)", "total round xs / ((xs.length : Rat) + 1)"),
    ("Impl/MeanUnderflow.lean", "min (round", "max (round"),
    ("Impl/MeanUnderflow.lean", "if 0 < total round xs /\\ mean round xs cap = 0 then", "if 0 <= total round xs /\\ mean round xs cap = 0 then"),
    ("Impl/MeanUnderflow.lean", "decide (x = 0)", "decide (0 < x)"),
    ("Impl/MeanUnderflow.lean", "xs.filter (fun x => decide (x = 0))", "xs.filter (fun x => decide (x < mean round xs cap))"),
    ("Proof/MeanUnderflowExamples.lean", "selected round [0, quantum] quantum = [0]", "selected round [0, quantum] quantum = []"),
    ("Proof/MeanUnderflowExamples.lean", "GeneFunnel.Spec.score [0, 0, 0, quantum, quantum] = quantum / 2", "GeneFunnel.Spec.score [0, 0, 0, quantum, quantum] = 0"),
    ("Proof/MeanUnderflowExamples.lean", "total round [quantum, quantum] = 2 * quantum", "total round [quantum, quantum] = 3 * quantum"),
]


class MeanUnderflowRegistry(unittest.TestCase):
    def test_runtime_errors_are_not_mutation_evidence(self):
        for message in (
            "Cannot run elan: Proof/MeanUnderflow.lean timed out",
            "Cannot run elan: Audit.lean timed out",
            "Proof command failed (-9): elan Proof/MeanUnderflow.lean",
            "Proof command failed (137): elan Audit.lean",
            "Proof command failed (2): elan Proof/MeanUnderflow.lean",
        ):
            def unavailable():
                raise ValueError(message)
            with self.subTest(message=message), self.assertRaises(AssertionError):
                expect_mutation_failure(self, unavailable, "MeanUnderflow|Audit")

    def test_separate_fixed_registry(self):
        self.assertEqual(backend.MEAN_UNDERFLOW_TYPES, EXPECTED_TYPES)
        self.assertEqual(list(backend.MEAN_UNDERFLOW_TYPES), NAMES)
        self.assertEqual(len(NAMES), 6)
        for registry, _, count in PREVIOUS:
            self.assertEqual(len(getattr(backend, registry)), count)
        self.assertEqual(sum(len(getattr(backend, registry)) for registry, _, _ in PREVIOUS), 89)
        self.assertNotIn("GF-04", backend.OBLIGATION_THEOREMS)

    def test_fresh_closure(self):
        for module in ("MeanUnderflowSpec", "Impl.MeanUnderflow", "Proof.MeanUnderflow", "Proof.MeanUnderflowExamples"):
            self.assertIn(module, backend.MODULES)
        for short in WITNESSES:
            self.assertIn(f"GeneFunnel.MeanUnderflow.{short}", backend.EXAMPLES)
        self.assertEqual(backend.REPLAY, ["leanchecker", "--fresh", "Examples"])

    def test_types_kinds_and_axioms(self):
        audit = backend.audit_source()
        for name, type_ in EXPECTED_TYPES.items():
            self.assertIn(f"#check ({name} : {type_})", audit)
            self.assertIn(f"env.find? {chr(96)}{name}", audit)
            self.assertIn(f"#print axioms {name}", audit)

    def test_independent_specification_imports(self):
        with tempfile.TemporaryDirectory(prefix="mean-underflow-import-control-") as directory:
            root = Path(directory)
            for module in backend.MODULES:
                path = root / (module.replace(".", "/") + ".lean")
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("import Mathlib.Data.Rat.Defs\n")
            for filename in ("lean-toolchain", "lakefile.toml", "lake-manifest.json", "CONTRACT.md", "status.json"):
                (root / filename).write_text("placeholder\n")
            path = root / "MeanUnderflowSpec.lean"
            for imports in ("import Spec\n", "import Binary64Spec\n", "import Spec\nimport Binary64Spec\n",
                            "import Mathlib.Data.Rat.Defs\n", "import Spec\nimport Mathlib.Data.Rat.Defs\n"):
                with self.subTest(imports=imports):
                    path.write_text(imports)
                    self.assertIn("MeanUnderflowSpec.lean", backend.source_snapshot(root))
            for dependency in ("Impl.MeanUnderflow", "Proof.MeanUnderflow", "Impl.Kernel", "Proof.Equivalence",
                               "Impl.Numerical", "Proof.Numerical", "RoundedOutputSpec", "ScoreErrorSpec",
                               "MeanUnderflowSpec", "Spec Impl.MeanUnderflow"):
                with self.subTest(dependency=dependency):
                    path.write_text(f"import {dependency}\n")
                    with self.assertRaisesRegex(ValueError, "independent"):
                        backend.source_snapshot(root)

    def test_fixed_mutation_matrix(self):
        self.assertEqual(len(MUTATIONS), 14)
        self.assertEqual(len(set(MUTATIONS)), 14)
        counts = {path: sum(mutation[0] == path for mutation in MUTATIONS) for path in {row[0] for row in MUTATIONS}}
        self.assertEqual(counts, {"MeanUnderflowSpec.lean": 4, "Impl/MeanUnderflow.lean": 7, "Proof/MeanUnderflowExamples.lean": 3})


class MeanUnderflowControls(unittest.TestCase):
    setUp = base.RealProofControls.setUp
    replace = base.RealProofControls.replace
    check = base.RealProofControls.check

    def test_report(self):
        self.assertIn("Proof.MeanUnderflow", backend.MODULES)
        report = self.check()
        self.assertEqual(list(report["mean_underflow_theorems"]), NAMES)
        self.assertIn("mean_underflow_registry_sha256", report)
        self.assertNotIn("GF-04", report["obligations"])
        for _, key, count in PREVIOUS:
            self.assertEqual(len(report[key]), count)
        for short in WITNESSES:
            self.assertIn(f"GeneFunnel.MeanUnderflow.{short}", report["examples"])

    def check_declaration(self, short: str):
        self.assertIn(f"GeneFunnel.MeanUnderflow.{short}", NAMES)
        path = self.root / "verification/Proof/MeanUnderflow.lean"
        original = path.read_text()
        anchor = f"theorem {short}"
        self.assertEqual(len(re.findall(rf"\b{re.escape(anchor)}\b", original)), 1)
        for replacement in (f"theorem renamed_{short}", f"theorem {short} (_extra : False)",
                            f"opaque {short}"):
            with self.subTest(name=short, replacement=replacement):
                self.replace("Proof/MeanUnderflow.lean", anchor, replacement)
                try:
                    expect_mutation_failure(self, self.check, "MeanUnderflow|Audit|Missing theorem")
                finally:
                    path.write_text(original)

    def test_declaration_positive_lower_bound(self):
        self.check_declaration("positive_lower_bound")

    def test_declaration_nearest_zero_bound(self):
        self.check_declaration("nearest_zero_bound")

    def test_declaration_accumulate_exact(self):
        self.check_declaration("accumulate_exact")

    def test_declaration_underflow_exact(self):
        self.check_declaration("underflow_exact")

    def test_declaration_underflow_selected(self):
        self.check_declaration("underflow_selected")

    def test_declaration_underflow_statistics(self):
        self.check_declaration("underflow_statistics")

    def test_operation_mutations(self):
        # Each worker owns its source/build tree; pinned dependencies remain read-only.
        with ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(self.reject_mutation, MUTATIONS))

    def reject_mutation(self, mutation):
        control = type(self)("test_operation_mutations")
        try:
            control.setUp()
            control.replace(*mutation)
            expect_mutation_failure(control, control.check, "MeanUnderflowSpec|MeanUnderflow|Audit")
        finally:
            control.doCleanups()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path)
    args, rest = parser.parse_known_args()
    base.PROJECT = args.project.resolve() if args.project else None
    unittest.main(argv=[sys.argv[0], *rest])
