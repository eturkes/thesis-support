#!/usr/bin/env python3
"""Separate fixed-type and real mutation controls for direct binary64 arithmetic errors."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import importlib.util
from pathlib import Path
import re
import sys
import tempfile
import unittest

import proof_backend as backend

spec = importlib.util.spec_from_file_location("direct_error_control_base", Path(__file__).with_name("test-local-rounding-gate.py"))
local = importlib.util.module_from_spec(spec)
spec.loader.exec_module(local)
base = local.base
expect_mutation_failure = local.expect_mutation_failure
EXPECTED_TYPES = {'GeneFunnel.DirectError.nearest_error': 'forall (e : Nat) (round : Rat -> Rat) (x : Rat), e < 2046 -> '
                                         'GeneFunnel.Binary64.Nearest round -> 0 <= x -> x <= '
                                         'GeneFunnel.DirectError.ceiling e -> |round x - x| <= '
                                         'GeneFunnel.DirectError.delta e',
 'GeneFunnel.DirectError.total_error': 'forall (e : Nat) (round : Rat -> Rat) (xs : List Rat), e < 2046 '
                                       '-> GeneFunnel.Binary64.Nearest round -> (forall x, List.Mem x '
                                       'xs -> 0 <= x) -> GeneFunnel.DirectError.SumBudget e xs -> 0 <= '
                                       'GeneFunnel.MeanUnderflow.total round xs /\\ '
                                       'GeneFunnel.MeanUnderflow.total round xs <= '
                                       'GeneFunnel.DirectError.ceiling e /\\ '
                                       '|GeneFunnel.MeanUnderflow.total round xs - xs.sum| <= '
                                       '(xs.length : Rat) * GeneFunnel.DirectError.delta e',
 'GeneFunnel.DirectError.mean_error': 'forall (e : Nat) (round : Rat -> Rat) (xs : List Rat), e < 2046 '
                                      '-> GeneFunnel.Binary64.Nearest round -> 2 <= xs.length -> '
                                      '(forall x, List.Mem x xs -> 0 <= x) -> '
                                      'GeneFunnel.DirectError.SumBudget e xs -> '
                                      '|GeneFunnel.DirectError.estimate round xs - GeneFunnel.Spec.mean '
                                      'xs| <= 2 * GeneFunnel.DirectError.delta e',
 'GeneFunnel.DirectError.direct_error': 'forall (e : Nat) (round : Rat -> Rat) (n k : Nat) (s b : Rat), '
                                        'e < 2046 -> GeneFunnel.Binary64.Nearest round -> 2 <= n -> k '
                                        '<= n - 1 -> 0 <= s -> 0 <= b -> '
                                        'GeneFunnel.DirectError.DirectBudget e n k s b -> 0 <= '
                                        'GeneFunnel.DirectError.direct round n k s b /\\ '
                                        'GeneFunnel.DirectError.direct round n k s b <= '
                                        'GeneFunnel.DirectError.ceiling e /\\ '
                                        '|GeneFunnel.DirectError.direct round n k s b - '
                                        'GeneFunnel.ScoreError.combine n k s b| <= 3 * '
                                        'GeneFunnel.DirectError.delta e + 2 * '
                                        'GeneFunnel.DirectError.delta e / ((n : Rat) - 1)',
 'GeneFunnel.DirectError.input_safety': 'forall (e : Nat) (round : Rat -> Rat) (xs : List Rat) (cap : '
                                        'Rat), e < 2046 -> GeneFunnel.Binary64.Nearest round -> 2 <= '
                                        'xs.length -> (forall x, List.Mem x xs -> 0 <= x) -> '
                                        'GeneFunnel.DirectError.StaticBudget e xs -> '
                                        'GeneFunnel.DirectError.SumBudget e xs /\\ '
                                        'GeneFunnel.DirectError.DirectBudget e xs.length '
                                        '(GeneFunnel.MeanUnderflow.selected round xs cap).length '
                                        '(GeneFunnel.MeanUnderflow.total round xs) '
                                        '(GeneFunnel.MeanUnderflow.total round '
                                        '(GeneFunnel.MeanUnderflow.selected round xs cap))',
 'GeneFunnel.DirectError.underflow_error': 'forall (e : Nat) (round : Rat -> Rat) (xs : List Rat) (cap '
                                           ': Rat), e < 2046 -> GeneFunnel.Binary64.Nearest round -> 2 '
                                           '<= xs.length -> xs.length <= 2147483647 -> '
                                           'GeneFunnel.MeanUnderflow.Values xs -> (forall x, List.Mem x '
                                           'xs -> x <= cap) -> 0 < GeneFunnel.MeanUnderflow.total round '
                                           'xs -> GeneFunnel.MeanUnderflow.mean round xs cap = 0 -> '
                                           'GeneFunnel.DirectError.SumBudget e xs -> '
                                           'GeneFunnel.DirectError.DirectBudget e xs.length '
                                           '(GeneFunnel.MeanUnderflow.selected round xs cap).length '
                                           '(GeneFunnel.MeanUnderflow.total round xs) '
                                           '(GeneFunnel.MeanUnderflow.total round '
                                           '(GeneFunnel.MeanUnderflow.selected round xs cap)) -> '
                                           '|GeneFunnel.DirectError.score round xs cap - '
                                           'GeneFunnel.Spec.score xs| <= 3 * '
                                           'GeneFunnel.DirectError.delta e + 2 * '
                                           'GeneFunnel.DirectError.delta e / ((xs.length : Rat) - 1)',
 'GeneFunnel.DirectError.score_error': 'forall (e : Nat) (round : Rat -> Rat) (xs : List Rat) (cap : '
                                       'Rat), e < 2046 -> GeneFunnel.Binary64.Nearest round -> 2 <= '
                                       'xs.length -> xs.length <= 2147483647 -> '
                                       'GeneFunnel.MeanUnderflow.Values xs -> List.Mem cap xs -> '
                                       '(forall x, List.Mem x xs -> x <= cap) -> '
                                       'GeneFunnel.DirectError.SumBudget e xs -> '
                                       'GeneFunnel.DirectError.DirectBudget e xs.length '
                                       '(GeneFunnel.MeanUnderflow.selected round xs cap).length '
                                       '(GeneFunnel.MeanUnderflow.total round xs) '
                                       '(GeneFunnel.MeanUnderflow.total round '
                                       '(GeneFunnel.MeanUnderflow.selected round xs cap)) -> '
                                       '|GeneFunnel.DirectError.score round xs cap - '
                                       'GeneFunnel.Spec.score xs| <= ((xs.length : Rat) + 3 + 2 / '
                                       '((xs.length : Rat) - 1) + 2 * (xs.length : Rat) * '
                                       '((GeneFunnel.ScoreError.crossings xs '
                                       '(GeneFunnel.MeanUnderflow.mean round xs cap) '
                                       '(GeneFunnel.Spec.mean xs)).length : Rat) / ((xs.length : Rat) - '
                                       '1)) * GeneFunnel.DirectError.delta e'}
WITNESS_TYPES = {'GeneFunnel.DirectError.envelope_checks': 'GeneFunnel.DirectError.step 0 = 1 / (2 : Rat) ^ 1074 /\\\n'
                                           '    GeneFunnel.DirectError.delta 0 = 1 / (2 : Rat) ^ 1074 / '
                                           '2 /\\\n'
                                           '    GeneFunnel.DirectError.ceiling 0 = (2 : Rat) ^ 52 / (2 '
                                           ': Rat) ^ 1074 /\\\n'
                                           '    GeneFunnel.DirectError.step 1074 = 1 /\\ '
                                           'GeneFunnel.DirectError.delta 1074 = 1 / 2 /\\ '
                                           'GeneFunnel.DirectError.ceiling 1074 = 4503599627370496 /\\\n'
                                           '    GeneFunnel.Binary64.Representable '
                                           '(GeneFunnel.DirectError.ceiling 2045) /\\\n'
                                           '    GeneFunnel.DirectError.SumBudget 1074 '
                                           '[GeneFunnel.DirectError.ceiling 1074 - '
                                           'GeneFunnel.DirectError.delta 1074] /\\\n'
                                           '    Not (GeneFunnel.DirectError.SumBudget 1074 '
                                           '[GeneFunnel.DirectError.ceiling 1074]) /\\\n'
                                           '    GeneFunnel.DirectError.DirectBudget 1074 2 1 0 '
                                           '((GeneFunnel.DirectError.ceiling 1074 - 4 * '
                                           'GeneFunnel.DirectError.delta 1074) / 2) /\\\n'
                                           '    Not (GeneFunnel.DirectError.DirectBudget 1074 2 1 0 '
                                           '((GeneFunnel.DirectError.ceiling 1074 - 3 * '
                                           'GeneFunnel.DirectError.delta 1074) / 2)) /\\\n'
                                           '    Not (GeneFunnel.DirectError.StaticBudget 1074 [0, '
                                           '(GeneFunnel.DirectError.ceiling 1074 - 11 * '
                                           'GeneFunnel.DirectError.delta 1074) / 4]) /\\\n'
                                           '    (exists low high : Rat -> Rat, '
                                           'GeneFunnel.Binary64.Nearest low /\\\n'
                                           '      GeneFunnel.Binary64.Nearest high /\\ low '
                                           '(GeneFunnel.DirectError.delta 0) = 0 /\\ high '
                                           '(GeneFunnel.DirectError.delta 0) = '
                                           'GeneFunnel.DirectError.step 0 /\\\n'
                                           '      |low (GeneFunnel.DirectError.delta 0) - '
                                           'GeneFunnel.DirectError.delta 0| = '
                                           'GeneFunnel.DirectError.delta 0 /\\ |high '
                                           '(GeneFunnel.DirectError.delta 0) - '
                                           'GeneFunnel.DirectError.delta 0| = '
                                           'GeneFunnel.DirectError.delta 0 /\\\n'
                                           '      low (GeneFunnel.DirectError.step 0 / 4) = 0 /\\\n'
                                           '      (1 / 9007199254740992) * (GeneFunnel.DirectError.step '
                                           '0 / 4) < |low (GeneFunnel.DirectError.step 0 / 4) - '
                                           'GeneFunnel.DirectError.step 0 / 4|)',
 'GeneFunnel.DirectError.arithmetic_checks': 'exists round : Rat -> Rat, GeneFunnel.Binary64.Nearest '
                                             'round /\\\n'
                                             '    GeneFunnel.LocalRounding.AgreesOn '
                                             'GeneFunnel.Rounding.round round /\\\n'
                                             '    GeneFunnel.MeanUnderflow.total round [] = 0 /\\\n'
                                             '    GeneFunnel.MeanUnderflow.total round [1, 1 / '
                                             '9007199254740992, 1 / 9007199254740992] = 1 /\\\n'
                                             '    GeneFunnel.MeanUnderflow.total round [1 / '
                                             '9007199254740992, 1 / 9007199254740992, 1] =\n'
                                             '      1 + 1 / 4503599627370496 /\\\n'
                                             '    |GeneFunnel.MeanUnderflow.total round [1, 1 / '
                                             '9007199254740992, 1 / 9007199254740992] -\n'
                                             '      ([1, 1 / 9007199254740992, 1 / 9007199254740992] : '
                                             'List Rat).sum| = 1 / 4503599627370496 /\\\n'
                                             '    GeneFunnel.DirectError.estimate round [1, 1 / '
                                             '9007199254740992, 1 / 9007199254740992] =\n'
                                             '      6004799503160661 / 18014398509481984 /\\\n'
                                             '    GeneFunnel.DirectError.direct round 2 0 1 0 = 1 /\\ '
                                             'GeneFunnel.DirectError.direct round 2 1 1 0 = 0 /\\\n'
                                             '    GeneFunnel.DirectError.direct round 3 1 3 0 = 3 / 2 '
                                             '/\\ GeneFunnel.DirectError.direct round 3 1 3 1 = 3 /\\\n'
                                             '    GeneFunnel.DirectError.direct round 4 0 1 1 = '
                                             '2627099782632789 / 1125899906842624 /\\\n'
                                             '    GeneFunnel.DirectError.direct round 6 0 '
                                             '(9007199254740991 / 9007199254740992) 0 = '
                                             '4503599627370495 / 4503599627370496 /\\\n'
                                             '    GeneFunnel.DirectError.direct round 6 0 0 '
                                             '(4503599627370497 / 4503599627370496) = 5404319552844597 '
                                             '/ 4503599627370496 /\\\n'
                                             '    GeneFunnel.DirectError.direct round 4 0 '
                                             '(4503599627370497 / 4503599627370496) (1 / 4) = '
                                             '3002399751580331 / 2251799813685248 /\\\n'
                                             '    Not (GeneFunnel.DirectError.direct round 4 0 1 1 = '
                                             'round (7 / 3))',
 'GeneFunnel.DirectError.cell_checks': 'exists round : Rat -> Rat, GeneFunnel.Binary64.Nearest round '
                                       '/\\\n'
                                       '    GeneFunnel.LocalRounding.AgreesOn GeneFunnel.Rounding.round '
                                       'round /\\\n'
                                       '    GeneFunnel.DirectError.score round [0, 0] 0 = 0 /\\ '
                                       'GeneFunnel.DirectError.score round [1, 1] 1 = 2 /\\\n'
                                       '    GeneFunnel.DirectError.score round [0, 1, 3] 3 = 3 / 2 /\\\n'
                                       '    GeneFunnel.MeanUnderflow.selected round [0, 1 / 4, 1 / 4, 1 '
                                       '/ 2] (1 / 2) = [0] /\\\n'
                                       '    GeneFunnel.DirectError.score round [0, 1 / 4, 1 / 4, 1 / 2] '
                                       '(1 / 2) = 6004799503160661 / 9007199254740992 /\\\n'
                                       '    GeneFunnel.Spec.score [0, 1 / 4, 1 / 4, 1 / 2] = 2 / 3 /\\\n'
                                       '    GeneFunnel.DirectError.score round [0, 1 / 4, 1 / 4, 1 / 2] '
                                       '(1 / 2) < GeneFunnel.Spec.score [0, 1 / 4, 1 / 4, 1 / 2] /\\\n'
                                       '    GeneFunnel.DirectError.score round [0, 3 / 16, 3 / 16, 3 / '
                                       '16, 3 / 16, 1 / 4] (1 / 4) = 3602879701896397 / '
                                       '4503599627370496 /\\\n'
                                       '    GeneFunnel.Spec.score [0, 3 / 16, 3 / 16, 3 / 16, 3 / 16, 1 '
                                       '/ 4] = 4 / 5 /\\\n'
                                       '    GeneFunnel.Spec.score [0, 3 / 16, 3 / 16, 3 / 16, 3 / 16, 1 '
                                       '/ 4] <\n'
                                       '      GeneFunnel.DirectError.score round [0, 3 / 16, 3 / 16, 3 '
                                       '/ 16, 3 / 16, 1 / 4] (1 / 4) /\\\n'
                                       '    GeneFunnel.DirectError.score round [0, 0, 0, '
                                       'GeneFunnel.DirectError.step 0, GeneFunnel.DirectError.step 0] '
                                       '(GeneFunnel.DirectError.step 0) = 0 /\\\n'
                                       '    GeneFunnel.Spec.score [0, 0, 0, GeneFunnel.DirectError.step '
                                       '0, GeneFunnel.DirectError.step 0] = GeneFunnel.DirectError.step '
                                       '0 / 2 /\\\n'
                                       '    0 < GeneFunnel.Spec.score [0, 0, 0, '
                                       'GeneFunnel.DirectError.step 0, GeneFunnel.DirectError.step 0] '
                                       '/\\\n'
                                       '    GeneFunnel.MeanUnderflow.mean round [0, 0, 0, '
                                       'GeneFunnel.DirectError.step 0, GeneFunnel.DirectError.step 0] '
                                       '(GeneFunnel.DirectError.step 0) = 0 /\\\n'
                                       '    GeneFunnel.MeanUnderflow.selected round [0, 0, 0, '
                                       'GeneFunnel.DirectError.step 0, GeneFunnel.DirectError.step 0] '
                                       '(GeneFunnel.DirectError.step 0) = [0, 0, 0] /\\\n'
                                       '    Not (GeneFunnel.DirectError.StaticBudget 0 (List.replicate '
                                       '67108864 0)) /\\\n'
                                       '    (forall n : Nat, 2 <= n -> n <= 2147483647 ->\n'
                                       '      GeneFunnel.DirectError.SumBudget 0 (List.replicate n 0) '
                                       '/\\ GeneFunnel.DirectError.DirectBudget 0 n 0 0 0 /\\\n'
                                       '      GeneFunnel.DirectError.score round (List.replicate n 0) 0 '
                                       '= 0)'}
NAMES = list(EXPECTED_TYPES)
WITNESSES = ['envelope_checks', 'arithmetic_checks', 'cell_checks']
PREVIOUS = (('THEOREM_TYPES', 'theorems', 24),
 ('SUPPORTING_TYPES', 'supporting_theorems', 3),
 ('COVERAGE_TYPES', 'coverage_theorems', 3),
 ('BINARY64_TYPES', 'binary64_theorems', 7),
 ('ENCODING_TYPES', 'encoding_theorems', 6),
 ('COUNT_TYPES', 'count_theorems', 6),
 ('LOCAL_ROUNDING_TYPES', 'local_rounding_theorems', 6),
 ('NEIGHBOR_TYPES', 'neighbor_theorems', 6),
 ('ROUNDING_TYPES', 'rounding_theorems', 7),
 ('WORD_COVERAGE_TYPES', 'word_coverage_theorems', 6),
 ('ROUNDED_CELLS_TYPES', 'rounded_cells_theorems', 5),
 ('ROUNDED_OUTPUT_TYPES', 'rounded_output_theorems', 5),
 ('SCORE_ERROR_TYPES', 'score_error_theorems', 5),
 ('MEAN_UNDERFLOW_TYPES', 'mean_underflow_theorems', 6))
MUTATIONS = [('DirectErrorSpec.lean', '(2 : Rat) ^ e / (2 : Rat) ^ 1074', '(2 : Rat) ^ e / (2 : Rat) ^ 1073'),
 ('DirectErrorSpec.lean', '(2 : Rat) ^ 52 * step e', '(2 : Rat) ^ 53 * step e'),
 ('DirectErrorSpec.lean',
  'def delta (e : Nat) : Rat := step e / 2',
  'def delta (e : Nat) : Rat := step e / 4'),
 ('DirectErrorSpec.lean',
  'xs.sum + (xs.length : Rat) * delta e <= ceiling e',
  'xs.sum + 0 * (xs.length : Rat) * delta e <= ceiling e'),
 ('DirectErrorSpec.lean',
  'xs.sum + (xs.length : Rat) * delta e <= ceiling e',
  'xs.sum + (xs.length : Rat) * delta e < ceiling e'),
 ('DirectErrorSpec.lean',
  '((n : Rat) - 1 - (k : Rat)) * s + (n : Rat) * b +\n    4 * delta e <= ceiling e',
  '((n : Rat) - 1 - (k : Rat)) * s + (n : Rat) * b +\n    3 * delta e <= ceiling e'),
 ('DirectErrorSpec.lean',
  '((n : Rat) - 1 - (k : Rat)) * s + (n : Rat) * b +\n    4 * delta e <= ceiling e',
  '((n : Rat) - 1 - (k : Rat)) * s + (n : Rat) * b +\n    4 * delta e < ceiling e'),
 ('DirectErrorSpec.lean',
  '2 * (xs.length : Rat) * (xs.sum + (xs.length : Rat) * delta e) +\n    4 * delta e <= ceiling e',
  '1 * (xs.length : Rat) * (xs.sum + (xs.length : Rat) * delta e) +\n    4 * delta e <= ceiling e'),
 ('DirectErrorSpec.lean',
  '2 * (xs.length : Rat) * (xs.sum + (xs.length : Rat) * delta e) +\n    4 * delta e <= ceiling e',
  '2 * (xs.length : Rat) * (xs.sum + (xs.length : Rat) * delta e) +\n    3 * delta e <= ceiling e'),
 ('Impl/DirectError.lean',
  'round (GeneFunnel.MeanUnderflow.total round xs / (xs.length : Rat))',
  'round (xs.sum / (xs.length : Rat))'),
 ('Impl/DirectError.lean',
  'round (GeneFunnel.MeanUnderflow.total round xs / (xs.length : Rat))',
  'GeneFunnel.MeanUnderflow.total round xs / (xs.length : Rat)'),
 ('Impl/DirectError.lean', 'let d := (n : Rat) - 1', 'let d := (n : Rat)'),
 ('Impl/DirectError.lean', 'let a := (n : Rat) - 1 - (k : Rat)', 'let a := (n : Rat) - (k : Rat)'),
 ('Impl/DirectError.lean', 'let p := round (a * s)', 'let p := round (a * 0)'),
 ('Impl/DirectError.lean', 'let q := round ((n : Rat) * b)', 'let q := round (((n : Rat) - 1) * b)'),
 ('Impl/DirectError.lean',
  'round (round (p / d) + round (q / d))',
  'round (GeneFunnel.ScoreError.combine n k s b)'),
 ('Impl/DirectError.lean',
  'round (round (p / d) + round (q / d))',
  'round (round (p / d) - round (q / d))'),
 ('Impl/DirectError.lean',
  '(GeneFunnel.MeanUnderflow.total round selected)',
  '(GeneFunnel.MeanUnderflow.total round xs)'),
 ('Impl/DirectError.lean', 'direct round xs.length selected.length', 'direct round xs.length xs.length'),
 ('Impl/DirectError.lean', 'let p := round (a * s)', 'let p := a * s'),
 ('Impl/DirectError.lean', 'let q := round ((n : Rat) * b)', 'let q := (n : Rat) * b'),
 ('Impl/DirectError.lean', 'round (round (p / d) + round (q / d))', 'round ((p / d) + round (q / d))'),
 ('Impl/DirectError.lean', 'round (round (p / d) + round (q / d))', 'round (round (p / d) + (q / d))'),
 ('Impl/DirectError.lean', 'round (round (p / d) + round (q / d))', 'round (p / d) + round (q / d)'),
 ('Proof/DirectErrorExamples.lean', 'step 1074 = 1', 'step 1074 = 2'),
 ('Proof/DirectErrorExamples.lean', 'direct round 2 0 1 0 = 1', 'direct round 2 0 1 0 = 2'),
 ('Proof/DirectErrorExamples.lean', 'score round [0, 0] 0 = 0', 'score round [0, 0] 0 = 1')]


class DirectErrorRegistry(unittest.TestCase):
    def test_runtime_errors_are_not_mutation_evidence(self):
        for message in (
            "Cannot run elan: Proof/DirectError.lean timed out",
            "Cannot run elan: Audit.lean timed out",
            "Proof command failed (-9): elan Proof/DirectError.lean",
            "Proof command failed (137): elan Audit.lean",
            "Proof command failed (2): elan Proof/DirectError.lean",
        ):
            def unavailable():
                raise ValueError(message)
            with self.subTest(message=message), self.assertRaises(AssertionError):
                expect_mutation_failure(self, unavailable, "DirectError|Audit")

    def test_separate_fixed_registry(self):
        self.assertEqual(backend.DIRECT_ERROR_TYPES, EXPECTED_TYPES)
        self.assertEqual(list(backend.DIRECT_ERROR_TYPES), NAMES)
        self.assertEqual(len(NAMES), 7)
        self.assertEqual(backend.DIRECT_ERROR_WITNESS_TYPES, WITNESS_TYPES)
        self.assertEqual(list(WITNESS_TYPES), [f"GeneFunnel.DirectError.{short}" for short in WITNESSES])
        for registry, _, count in PREVIOUS:
            self.assertEqual(len(getattr(backend, registry)), count)
        self.assertEqual(sum(len(getattr(backend, registry)) for registry, _, _ in PREVIOUS), 95)
        self.assertNotIn("GF-04", backend.OBLIGATION_THEOREMS)

    def test_fresh_closure(self):
        for module in ("DirectErrorSpec", "Impl.DirectError", "Proof.DirectError", "Proof.DirectErrorExamples"):
            self.assertIn(module, backend.MODULES)
        for short in WITNESSES:
            self.assertIn(f"GeneFunnel.DirectError.{short}", backend.EXAMPLES)
        self.assertEqual(backend.REPLAY, ["leanchecker", "--fresh", "Examples"])

    def test_types_kinds_and_axioms(self):
        audit = backend.audit_source()
        for name, type_ in (EXPECTED_TYPES | WITNESS_TYPES).items():
            self.assertIn(f"#check ({name} : {type_})", audit)
            self.assertIn(f"env.find? {chr(96)}{name}", audit)
            self.assertIn(f"#print axioms {name}", audit)

    def test_independent_specification_imports(self):
        with tempfile.TemporaryDirectory(prefix="direct-error-import-control-") as directory:
            root = Path(directory)
            for module in backend.MODULES:
                path = root / (module.replace(".", "/") + ".lean")
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("import Mathlib.Data.Rat.Defs\n")
            for filename in ("lean-toolchain", "lakefile.toml", "lake-manifest.json", "CONTRACT.md", "status.json"):
                (root / filename).write_text("placeholder\n")
            path = root / "DirectErrorSpec.lean"
            for imports in ("import Spec\n", "import Binary64Spec\n", "import Spec\nimport Binary64Spec\n",
                            "import Mathlib.Data.Rat.Defs\n", "import Spec\nimport Mathlib.Data.Rat.Defs\n"):
                with self.subTest(imports=imports):
                    path.write_text(imports)
                    self.assertIn("DirectErrorSpec.lean", backend.source_snapshot(root))
            for dependency in ("Impl.DirectError", "Proof.DirectError", "Impl.Kernel", "Proof.Equivalence",
                               "Impl.Numerical", "Proof.Numerical", "RoundedOutputSpec", "ScoreErrorSpec", "MeanUnderflowSpec",
                               "DirectErrorSpec", "Spec Impl.DirectError"):
                with self.subTest(dependency=dependency):
                    path.write_text(f"import {dependency}\n")
                    with self.assertRaisesRegex(ValueError, "independent"):
                        backend.source_snapshot(root)

    def test_fixed_mutation_matrix(self):
        self.assertEqual(len(MUTATIONS), 27)
        self.assertEqual(len(set(MUTATIONS)), 27)
        counts = {path: sum(mutation[0] == path for mutation in MUTATIONS) for path in {row[0] for row in MUTATIONS}}
        self.assertEqual(counts, {"DirectErrorSpec.lean": 9, "Impl/DirectError.lean": 15, "Proof/DirectErrorExamples.lean": 3})


class DirectErrorControls(unittest.TestCase):
    setUp = base.RealProofControls.setUp
    replace = base.RealProofControls.replace
    check = base.RealProofControls.check

    def test_report(self):
        self.assertIn("Proof.DirectError", backend.MODULES)
        report = self.check()
        self.assertEqual(list(report["direct_error_theorems"]), NAMES)
        self.assertIn("direct_error_registry_sha256", report)
        self.assertNotIn("GF-04", report["obligations"])
        for _, key, count in PREVIOUS:
            self.assertEqual(len(report[key]), count)
        for short in WITNESSES:
            self.assertIn(f"GeneFunnel.DirectError.{short}", report["examples"])

    def check_declaration(self, short: str):
        self.assertIn(f"GeneFunnel.DirectError.{short}", NAMES)
        path = self.root / "verification/Proof/DirectError.lean"
        original = path.read_text()
        anchor = f"theorem {short}"
        self.assertEqual(len(re.findall(rf"\b{re.escape(anchor)}\b", original)), 1)
        for replacement in (f"theorem renamed_{short}", f"theorem {short} (_extra : False)",
                            f"opaque {short}"):
            with self.subTest(name=short, replacement=replacement):
                self.replace("Proof/DirectError.lean", anchor, replacement)
                try:
                    expect_mutation_failure(self, self.check, "DirectError|Audit|Missing theorem")
                finally:
                    path.write_text(original)

    def test_declaration_nearest_error(self):
        self.check_declaration("nearest_error")

    def test_declaration_total_error(self):
        self.check_declaration("total_error")

    def test_declaration_mean_error(self):
        self.check_declaration("mean_error")

    def test_declaration_direct_error(self):
        self.check_declaration("direct_error")

    def test_declaration_input_safety(self):
        self.check_declaration("input_safety")

    def test_declaration_underflow_error(self):
        self.check_declaration("underflow_error")

    def test_declaration_score_error(self):
        self.check_declaration("score_error")

    def test_operation_mutations(self):
        # Each worker owns its source/build tree; pinned dependencies remain read-only.
        with ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(self.reject_mutation, MUTATIONS))

    def reject_mutation(self, mutation):
        control = type(self)("test_operation_mutations")
        try:
            control.setUp()
            control.replace(*mutation)
            expect_mutation_failure(control, control.check, "DirectErrorSpec|DirectError|Audit")
        finally:
            control.doCleanups()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path)
    args, rest = parser.parse_known_args()
    base.PROJECT = args.project.resolve() if args.project else None
    unittest.main(argv=[sys.argv[0], *rest])
