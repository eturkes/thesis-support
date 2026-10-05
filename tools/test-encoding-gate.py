#!/usr/bin/env python3
"""Separate exact-type and mutation controls for binary64 word decoding."""
import argparse
import importlib.util
from pathlib import Path
import re
import sys
import tempfile
import unittest

import proof_backend as backend

spec = importlib.util.spec_from_file_location("encoding_base", Path(__file__).with_name("test-proof-gate.py"))
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
NAMES = [
    "GeneFunnel.Binary64Encoding.unpack_pack",
    "GeneFunnel.Binary64Encoding.pack_unpack",
    "GeneFunnel.Binary64Encoding.decode_iff",
    "GeneFunnel.Binary64Encoding.decode_none_iff",
    "GeneFunnel.Binary64Encoding.representable_iff",
    "GeneFunnel.Binary64Encoding.decoded_threshold_refines",
]


class EncodingRegistry(unittest.TestCase):
    def test_separate_fixed_registry(self):
        self.assertEqual(list(backend.ENCODING_TYPES), NAMES)
        self.assertEqual(len(backend.THEOREM_TYPES), 24)
        self.assertEqual(len(backend.SUPPORTING_TYPES), 3)
        self.assertEqual(len(backend.COVERAGE_TYPES), 3)
        self.assertEqual(len(backend.BINARY64_TYPES), 7)
        self.assertNotIn("GF-04", backend.OBLIGATION_THEOREMS)

    def test_fresh_closure(self):
        for module in ("Binary64EncodingSpec", "Impl.Binary64Encoding",
                       "Proof.Binary64Encoding", "Proof.Binary64EncodingExamples"):
            self.assertIn(module, backend.MODULES)
        self.assertIn("GeneFunnel.Binary64Encoding.boundary_checks", backend.EXAMPLES)
        self.assertEqual(backend.REPLAY, ["leanchecker", "--fresh", "Examples"])

    def test_types_kinds_and_axioms(self):
        audit = backend.audit_source()
        for name in NAMES:
            self.assertIn(f"#check ({name} : ", audit)
            self.assertIn(f"env.find? `{name}", audit)
            self.assertIn(f"#print axioms {name}", audit)

    def test_independent_specification_imports(self):
        with tempfile.TemporaryDirectory(prefix="encoding-import-control-") as directory:
            root = Path(directory)
            for module in backend.MODULES:
                path = root / (module.replace(".", "/") + ".lean")
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("import Mathlib.Data.Rat.Defs\n")
            for filename in ("lean-toolchain", "lakefile.toml", "lake-manifest.json", "CONTRACT.md", "status.json"):
                (root / filename).write_text("placeholder\n")
            path = root / "Binary64EncodingSpec.lean"
            path.write_text("import Mathlib.Data.Rat.Defs\n")
            self.assertIn("Binary64EncodingSpec.lean", backend.source_snapshot(root))
            for dependency in ("Impl.Binary64Encoding", "Proof.Binary64Encoding", "Binary64Spec",
                               "CoverageSpec", "Binary64EncodingSpec"):
                with self.subTest(dependency=dependency):
                    path.write_text(f"import {dependency}\n")
                    with self.assertRaisesRegex(ValueError, "independent"):
                        backend.source_snapshot(root)


class EncodingControls(unittest.TestCase):
    setUp = base.RealProofControls.setUp
    replace = base.RealProofControls.replace
    check = base.RealProofControls.check

    def test_report(self):
        report = self.check()
        self.assertEqual(list(report["encoding_theorems"]), NAMES)
        self.assertIn("encoding_registry_sha256", report)
        self.assertNotIn("GF-04", report["obligations"])
        self.assertEqual(len(report["theorems"]), 24)
        self.assertEqual(len(report["supporting_theorems"]), 3)
        self.assertEqual(len(report["coverage_theorems"]), 3)
        self.assertEqual(len(report["binary64_theorems"]), 7)

    def check_declaration(self, short: str):
        self.assertIn(f"GeneFunnel.Binary64Encoding.{short}", NAMES)
        path = self.root / "verification/Proof/Binary64Encoding.lean"
        original = path.read_text()
        anchor = f"theorem {short}"
        self.assertEqual(len(re.findall(rf"\b{re.escape(anchor)}\b", original)), 1)
        for replacement in (f"theorem renamed_{short}", f"theorem {short} (_extra : False)",
                            f"opaque {short}"):
            with self.subTest(name=short, replacement=replacement):
                self.replace("Proof/Binary64Encoding.lean", anchor, replacement)
                try:
                    with self.assertRaisesRegex(ValueError, "Binary64Encoding|Audit|Missing theorem"):
                        self.check()
                finally:
                    path.write_text(original)

    def test_declaration_unpack_pack(self):
        self.check_declaration("unpack_pack")

    def test_declaration_pack_unpack(self):
        self.check_declaration("pack_unpack")

    def test_declaration_decode_iff(self):
        self.check_declaration("decode_iff")

    def test_declaration_decode_none_iff(self):
        self.check_declaration("decode_none_iff")

    def test_declaration_representable_iff(self):
        self.check_declaration("representable_iff")

    def test_declaration_decoded_threshold_refines(self):
        self.check_declaration("decoded_threshold_refines")

    def test_layout_value_and_classification_mutations(self):
        mutations = [
            ("Binary64EncodingSpec.lean", "fields.sign.val * 2 ^ 63", "fields.sign.val * 2 ^ 62"),
            ("Impl/Binary64Encoding.lean", "word.val / 2 ^ 63", "word.val / 2 ^ 64"),
            ("Impl/Binary64Encoding.lean", "word.val / 2 ^ 52 % 2048", "word.val / 2 ^ 52 % 1024"),
            ("Impl/Binary64Encoding.lean", "word.val % 2 ^ 52", "word.val % 2 ^ 51"),
            ("Binary64EncodingSpec.lean", "then (fields.fraction.val : Rat) / (2 : Rat) ^ 1074",
             "then (fields.fraction.val : Rat) / (2 : Rat) ^ 1073"),
            ("Binary64EncodingSpec.lean", "else ((2 : Rat) ^ 52 + fields.fraction.val)",
             "else ((2 : Rat) ^ 51 + fields.fraction.val)"),
            ("Binary64EncodingSpec.lean", "if fields.sign.val = 0 then magnitude fields else -(magnitude fields)",
             "if fields.sign.val = 0 then -(magnitude fields) else magnitude fields"),
            ("Impl/Binary64Encoding.lean", "if fields.exponent.val < 2047 then",
             "if fields.exponent.val < 2046 then"),
            ("Proof/Binary64EncodingExamples.lean",
             "decode 0x0000000000000001 = some (1 / (2 : Rat) ^ 1074)",
             "decode 0x0000000000000001 = some (1 / (2 : Rat) ^ 1075)"),
        ]
        for filename, old, new in mutations:
            path = self.root / "verification" / filename
            original = path.read_text()
            with self.subTest(filename=filename, replacement=new):
                self.replace(filename, old, new)
                try:
                    with self.assertRaisesRegex(ValueError, "Binary64Encoding|Audit"):
                        self.check()
                finally:
                    path.write_text(original)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path)
    args, rest = parser.parse_known_args()
    base.PROJECT = args.project.resolve() if args.project else None
    unittest.main(argv=[sys.argv[0], *rest])
